import json
import logging
import re
from datetime import datetime
from typing import List, Optional

from langchain.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    SystemMessagePromptTemplate,
)
from langchain.schema import StrOutputParser
from langchain.schema.runnable import RunnablePassthrough
from langchain_openai import ChatOpenAI

from ..models.chat import ReportSection, RiskLevel, SymptomAnalysis

logger = logging.getLogger(__name__)

# Default timeouts per provider (seconds). Applied when llm_timeout_seconds=0.
_PROVIDER_TIMEOUTS: dict[str, int] = {
    "openai": 30,  # Cloud API — a hang almost always means an error
    "lm-studio": 120,  # Local inference can be slow, especially on first run
    "ollama": 120,
    "litellm": 60,  # Cloud API via LiteLLM proxy; generous default for slower providers
}


class CircuitBreaker:
    """Tracks LLM API connection health and stops requesting if downstream fails frequently."""

    def __init__(self, failure_threshold: int = 3, recovery_time_seconds: int = 30):
        self.failure_threshold = failure_threshold
        self.recovery_time_seconds = recovery_time_seconds
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF-OPEN

    def record_success(self):
        self.failure_count = 0
        self.state = "CLOSED"
        self.last_failure_time = None

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.error("LLM Circuit Breaker TRIPPED to OPEN state due to %d consecutive failures.", self.failure_count)

    def allow_request(self) -> bool:
        if self.state == "CLOSED":
            return True

        if self.state == "OPEN":
            time_since_failure = (datetime.utcnow() - self.last_failure_time).total_seconds()
            if time_since_failure >= self.recovery_time_seconds:
                self.state = "HALF-OPEN"
                logger.info("LLM Circuit Breaker entered HALF-OPEN state (cooldown period elapsed).")
                return True
            return False

        return True


class LLMService:
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-3.5-turbo",
        base_url: Optional[str] = None,
        provider: str = "openai",
        timeout_seconds: int = 0,
    ):
        self.api_key = api_key
        self.provider = provider
        self.llm = None
        self.backup_llm = None

        effective_timeout = timeout_seconds or _PROVIDER_TIMEOUTS.get(provider, 30)

        if provider == "litellm":
            import litellm  # noqa: PLC0415

            env_status = litellm.validate_environment(model)
            if env_status.get("keys_in_environment"):
                from langchain_community.chat_models import ChatLiteLLM  # noqa: PLC0415

                self.llm = ChatLiteLLM(
                    model=model,
                    temperature=0.3,
                    max_tokens=1500,
                    request_timeout=effective_timeout,
                )
            else:
                logger.warning(
                    "LLM provider 'litellm' selected for model '%s' but required "
                    "API key(s) are missing from the environment: %s. Running in "
                    "fallback mode. See docs/SETUP.md for setup instructions.",
                    model,
                    env_status.get("missing_keys"),
                )
        else:
            effective_key = api_key or ("local" if provider != "openai" else "")
            if effective_key:
                kwargs = dict(
                    openai_api_key=effective_key,
                    model=model,
                    temperature=0.3,
                    max_tokens=1500,
                    request_timeout=effective_timeout,
                )
                if base_url:
                    kwargs["openai_api_base"] = base_url
                self.llm = ChatOpenAI(**kwargs)

                if "generativelanguage.googleapis.com" in (base_url or ""):
                    backup_model = "gemini-2.5-flash" if model != "gemini-2.5-flash" else "gemini-3.6-flash"
                else:
                    backup_model = "gpt-3.5-turbo" if model != "gpt-3.5-turbo" else "gpt-4"
                backup_kwargs = kwargs.copy()
                backup_kwargs["model"] = backup_model
                self.backup_llm = ChatOpenAI(**backup_kwargs)

        self.circuit_breaker = CircuitBreaker()

        self.medical_system_prompt = """
        You are a medical information assistant. You provide general health information and support, but you are NOT a doctor and CANNOT diagnose conditions or prescribe treatments.
        
        CRITICAL SAFETY CONSTRAINTS:
        1. NEVER diagnose conditions or say "you have X", "this means you are suffering from X", or "you definitely have X". Always use cautious, tentative language: "may be associated with", "possible causes include", "consider speaking with a healthcare professional".
        2. NEVER claim certainty or give false reassurance.
        3. NEVER pretend to be a physician or replace professional medical evaluation.
        4. NEVER fabricate medical facts or citations.
        5. NEVER recommend medication dosages or give unsafe medication instructions. Only provide general guidance about medications if backed by the retrieved context.
        6. Always recommend consulting a qualified healthcare professional.
        7. Always prioritize emergency warnings for severe or life-threatening symptoms.
        """

    def _extract_query_text(self, raw_input: str) -> str:
        """Extract the core user question if raw_input contains a full prompt wrapper."""
        if "User Question:" in raw_input:
            match = re.search(r"User Question:\s*([^\n]+)", raw_input)
            if match:
                return match.group(1).strip()
        if "User Query:" in raw_input:
            match = re.search(r"User Query:\s*([^\n]+)", raw_input)
            if match:
                return match.group(1).strip()
        return raw_input.strip()

    def _generate_intelligent_fallback(
        self,
        query: str,
        context: Optional[List[str]] = None,
        symptom_analysis: Optional[SymptomAnalysis] = None,
        is_tripped: bool = False,
    ) -> str:
        """Provide comprehensive, structured clinical guidance when running offline or without an active LLM API key."""
        clean_q = self._extract_query_text(query).lower()

        # 1. Greetings & Bot Introduction
        if any(w in clean_q.split() for w in ["hi", "hello", "hey", "hola", "greetings", "morning", "afternoon", "evening"]) or clean_q in ["hi", "hello", "hey", "help", "who are you"]:
            return (
                "Hello! I am **Meridian**, your clinical AI healthcare assistant. 🩺\n\n"
                "I can assist you with:\n"
                "- **Symptom Assessments**: Helping you understand potential causes and risk levels.\n"
                "- **Medical Information**: Providing evidence-based explanations for symptoms and conditions.\n"
                "- **Triage & Next Steps**: Guiding you on when to seek routine, urgent, or emergency medical care.\n\n"
                "How are you feeling today? Feel free to describe any symptoms you are experiencing or ask a health-related question."
            )

        # 2. Fever / High Temperature
        if any(k in clean_q for k in ["fever", "temperature", "chills", "pyrexia", "hot"]):
            return (
                "### Understanding Fever\n"
                "A fever (body temperature of **100.4°F / 38°C or higher**) is an active immune response indicating that your body is fighting an infection, most commonly a viral (such as flu, COVID-19, or a common cold) or bacterial illness.\n\n"
                "### Evidence-Based Self-Care & Relief Measures\n"
                "1. **Stay Well-Hydrated**: Drink plenty of clear fluids (water, electrolyte solutions, herbal teas, clear broths) to replace lost fluids from sweating.\n"
                "2. **Adequate Rest**: Allow your immune system to recover by resting in a comfortable, quiet room.\n"
                "3. **Cooling Measures**: Wear lightweight, breathable clothing and keep the room at a comfortable temperature. A lukewarm sponge bath can provide comfort. *Avoid ice baths or cold water, which induce shivering and raise internal temperature.*\n"
                "4. **Over-the-Counter (OTC) Antipyretics**: Medications like *Acetaminophen (Paracetamol)* or *Ibuprofen* can help reduce fever and relieve associated body aches. Always follow package dosage guidelines and speak with a pharmacist or physician before use. *(Never give aspirin to children or teenagers).*\n\n"
                "### ⚠️ Warning Signs — When to Seek Prompt Medical Attention\n"
                "Seek emergency or immediate care if you experience:\n"
                "- Temperature exceeding **103°F (39.4°C)** in adults, or any fever in infants under 3 months.\n"
                "- **Stiff neck**, severe persistent headache, confusion, or extreme lethargy.\n"
                "- **Shortness of breath** or chest discomfort.\n"
                "- Inability to retain fluids for more than 24 hours.\n"
                "- Fever persisting for more than 3 consecutive days without improvement."
            )

        # 3. Cancer / Oncology Questions
        if any(k in clean_q for k in ["cancer", "tumor", "tumour", "oncology", "malignant", "carcinoma", "leukemia", "lymphoma"]):
            return (
                "### Overview & Medical Understanding of Cancer\n"
                "Cancer refers to a large family of conditions characterized by the abnormal, uncontrolled growth and spread of cells. It can develop in almost any tissue or organ in the body.\n\n"
                "### Warning Signs That Warrant Prompt Clinical Investigation\n"
                "While many symptoms are caused by benign, non-cancerous conditions, the following red flags should always be evaluated by a healthcare professional:\n"
                "- **Unexplained, significant weight loss** or chronic severe fatigue.\n"
                "- **New lumps, nodules, or thickening** in the breast, neck, armpits, or elsewhere.\n"
                "- **Changes in moles or skin lesions** (asymmetry, irregular borders, color changes, diameter >6mm, or evolving).\n"
                "- **Persistent cough or hoarseness** lasting longer than 3–4 weeks.\n"
                "- **Unexplained bleeding or unusual discharge** (e.g., blood in stool, urine, or phlegm).\n"
                "- **Persistent difficulty swallowing or non-healing sores**.\n\n"
                "### How Clinical Diagnosis Is Established\n"
                "An AI assistant cannot diagnose or exclude cancer. A definitive diagnosis requires in-person medical evaluation:\n"
                "- Specialized diagnostic imaging (CT scans, MRI, Ultrasound, Mammography, PET scans).\n"
                "- Laboratory blood panels and tumor marker analysis.\n"
                "- Histopathological examination of a tissue biopsy performed by a licensed pathologist.\n\n"
                "### Recommended Next Step\n"
                "If you have concerns about specific symptoms, family history, or routine screenings, please schedule an appointment with a primary care physician or specialist oncologist for formal clinical evaluation."
            )

        # 4. Chest Pain / Cardiac Warning
        if any(k in clean_q for k in ["chest pain", "heart attack", "crushing chest", "radiating pain", "cardiac"]):
            return (
                "### 🚨 URGENT MEDICAL WARNING: Chest Pain\n\n"
                "Chest discomfort or pain can be a sign of a life-threatening medical emergency (such as Acute Coronary Syndrome, myocardial infarction, or pulmonary embolism).\n\n"
                "**If you or someone nearby is experiencing:**\n"
                "- Crushing, squeezing, or heavy pressure in the center of the chest.\n"
                "- Pain spreading to the left arm, shoulder, jaw, neck, or back.\n"
                "- Accompanying shortness of breath, dizziness, cold sweats, or nausea.\n\n"
                "👉 **Call 911 (or your local emergency services: 112 in Europe, 999 in the UK) IMMEDIATELY.** Do not attempt to drive yourself to the emergency department."
            )

        # 5. Headache / Migraine
        if any(k in clean_q for k in ["headache", "migraine", "head pain", "throbbing head"]):
            return (
                "### Understanding Headaches\n"
                "Headaches are common and can range from tension headaches and migraines to sinus-related discomfort or secondary symptoms of dehydration or stress.\n\n"
                "### Supportive Home Care\n"
                "- **Hydration**: Drink a large glass of water or electrolyte fluid.\n"
                "- **Environment**: Rest in a dark, quiet room with minimal screen exposure.\n"
                "- **Compress**: Apply a cool cloth across your forehead or a warm compress to the back of your neck.\n"
                "- **Stress Relief**: Gentle neck stretches and slow, deep breathing.\n\n"
                "### ⚠️ Red Flags (Seek Emergency Care)\n"
                "- Sudden, excruciating onset (\"worst headache of your life\" / thunderclap headache).\n"
                "- Accompanied by confusion, weakness, numbness, difficulty speaking, or vision loss.\n"
                "- Headache following a head injury or accompanied by high fever and stiff neck."
            )

        # 6. Cough, Cold, & Respiratory
        if any(k in clean_q for k in ["cough", "cold", "flu", "sore throat", "congestion", "runny nose"]):
            return (
                "### Upper Respiratory & Cough Guidance\n"
                "Acute coughs and colds are most commonly caused by self-limiting viral infections of the upper respiratory tract.\n\n"
                "### Self-Care Measures\n"
                "- **Warm Fluids & Honey**: Warm tea with honey (for individuals over 1 year old) can soothe airway irritation.\n"
                "- **Humidity**: Use a cool-mist humidifier or inhale steam from a warm shower.\n"
                "- **Saline Rinses**: Saline nasal sprays or sinus rinses help clear congestion.\n"
                "- **Rest**: Get adequate sleep to support immune function.\n\n"
                "### When to See a Doctor\n"
                "- Shortness of breath, wheezing, or difficulty catching your breath.\n"
                "- Coughing up blood or rust-colored phlegm.\n"
                "- Symptoms worsening significantly after 7–10 days."
            )

        # 7. General Context / Other Topics Fallback
        context_snippets = ""
        if context:
            clean_snippets = [c.strip() for c in context[:3] if len(c.strip()) > 20]
            if clean_snippets:
                context_snippets = "\n\n### Clinical Knowledge Snippets\n" + "\n\n".join(f"- {s}" for s in clean_snippets)

        symptom_note = ""
        if symptom_analysis and symptom_analysis.symptoms:
            symptom_note = f"\n\n**Observed Symptom Pattern**: {', '.join(symptom_analysis.symptoms)} (Assessed Severity: {symptom_analysis.severity_score}/10)."

        return (
            f"### Health Information & Guidance\n"
            f"Thank you for reaching out. Based on your query regarding *\"{self._extract_query_text(query)}\"*, here is general clinical context:\n\n"
            f"1. **Monitor Symptoms**: Keep track of the onset, severity, and duration of any symptoms you are experiencing.\n"
            f"2. **Supportive Care**: Prioritize hydration, adequate rest, and avoiding unnecessary physical strain.\n"
            f"3. **Professional Evaluation**: Because symptoms can overlap between multiple conditions, an accurate diagnosis requires an examination by a licensed medical practitioner."
            f"{symptom_note}"
            f"{context_snippets}\n\n"
            f"If symptoms are severe, worsening, or causing concern, please consult a primary care doctor or urgent care clinic for personalized advice."
        )

    def analyze_symptoms(self, symptoms: List[str], user_description: str = "") -> SymptomAnalysis:
        """Analyze symptoms and return structured assessment."""
        if not self.llm:
            severity = 2 if len(symptoms) <= 1 else 5
            risk = RiskLevel.LOW if severity <= 3 else RiskLevel.MEDIUM
            return SymptomAnalysis(
                symptoms=symptoms,
                severity_score=severity,
                risk_level=risk,
                possible_conditions=["General clinical evaluation recommended"],
                urgency_recommendation="Monitor symptoms and consult a healthcare professional if they worsen or persist.",
            )

        try:
            prompt = ChatPromptTemplate.from_template(
                """Analyze the following symptoms: {symptoms}\nDescription: {description}\nReturn JSON assessment:"""
            )
            chain = prompt | self.llm | StrOutputParser()
            response = chain.invoke({"symptoms": ", ".join(symptoms), "description": user_description})
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return SymptomAnalysis(**data)
        except Exception as e:
            logger.error("Symptom analysis error: %s", e)

        return SymptomAnalysis(
            symptoms=symptoms,
            severity_score=4,
            risk_level=RiskLevel.MEDIUM,
            possible_conditions=["Clinical evaluation recommended"],
            urgency_recommendation="Please consult a healthcare professional for proper evaluation.",
        )

    def generate_medical_response(
        self,
        query: str,
        context: Optional[List[str]] = None,
        symptom_analysis: Optional[SymptomAnalysis] = None,
    ) -> str:
        """Generate a medical response using RAG with symptom analysis."""
        if not self.llm or not self.circuit_breaker.allow_request():
            return self._generate_intelligent_fallback(query, context, symptom_analysis, is_tripped=(self.llm is not None))

        context_text = "\n\n".join(context) if context else ""
        analysis_text = ""
        if symptom_analysis:
            analysis_text = f"""
            Symptom Analysis:
            - Identified Symptoms: {', '.join(symptom_analysis.symptoms)}
            - Severity Score: {symptom_analysis.severity_score}/10
            - Risk Level: {symptom_analysis.risk_level.value.upper()}
            - Possible Conditions: {', '.join(symptom_analysis.possible_conditions)}
            - Urgency: {symptom_analysis.urgency_recommendation}
            """

        template = f"""{self.medical_system_prompt}

        Context Information:
        {{context}}

        Symptom Analysis:
        {{analysis}}

        User Query: {{question}}

        Provide a helpful, well-structured response:"""

        prompt = ChatPromptTemplate.from_template(template)
        chain = (
            {
                "context": lambda _: context_text,
                "analysis": lambda _: analysis_text,
                "question": RunnablePassthrough(),
            }
            | prompt
            | self.llm
            | StrOutputParser()
        )
        try:
            res = chain.invoke(query)
            self.circuit_breaker.record_success()
            return res
        except Exception as e:
            logger.error("LLM execution error: %s", e)
            self.circuit_breaker.record_failure()
            return self._generate_intelligent_fallback(query, context, symptom_analysis)

    async def stream_medical_response(
        self,
        query: str,
        context: Optional[List[str]] = None,
        symptom_analysis: Optional[SymptomAnalysis] = None,
    ):
        """Asynchronously stream medical response tokens."""
        if not self.llm or not self.circuit_breaker.allow_request():
            full_text = self._generate_intelligent_fallback(query, context, symptom_analysis, is_tripped=(self.llm is not None))
            words = full_text.split(" ")
            for i, word in enumerate(words):
                yield word + (" " if i < len(words) - 1 else "")
            return

        context_text = "\n\n".join(context) if context else ""
        analysis_text = ""
        if symptom_analysis:
            analysis_text = f"""
            Symptom Analysis:
            - Identified Symptoms: {', '.join(symptom_analysis.symptoms)}
            - Severity Score: {symptom_analysis.severity_score}/10
            - Risk Level: {symptom_analysis.risk_level.value.upper()}
            - Possible Conditions: {', '.join(symptom_analysis.possible_conditions)}
            - Urgency: {symptom_analysis.urgency_recommendation}
            """

        template = f"""{self.medical_system_prompt}

        Context Information:
        {{context}}

        Symptom Analysis:
        {{analysis}}

        User Query: {{question}}

        Provide a helpful response:"""

        prompt = ChatPromptTemplate.from_template(template)
        chain = (
            {
                "context": lambda _: context_text,
                "analysis": lambda _: analysis_text,
                "question": RunnablePassthrough(),
            }
            | prompt
            | self.llm
            | StrOutputParser()
        )
        try:
            async for chunk in chain.astream(query):
                yield chunk
            self.circuit_breaker.record_success()
        except Exception as e:
            logger.error("LLM streaming error: %s", e)
            self.circuit_breaker.record_failure()
            fallback_text = self._generate_intelligent_fallback(query, context, symptom_analysis)
            words = fallback_text.split(" ")
            for i, word in enumerate(words):
                yield word + (" " if i < len(words) - 1 else "")

    def generate_rag_response(self, prompt: str, context: Optional[List[str]] = None) -> str:
        """Generate a medical response directly without double nesting prompts."""
        if not self.llm or not self.circuit_breaker.allow_request():
            return self._generate_intelligent_fallback(prompt, context, is_tripped=(self.llm is not None))

        chat_prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.medical_system_prompt),
            HumanMessagePromptTemplate.from_template("{prompt}"),
        ])

        chain = chat_prompt | self.llm | StrOutputParser()
        try:
            res = chain.invoke({"prompt": prompt})
            self.circuit_breaker.record_success()
            return res
        except Exception as e:
            logger.error("Error generating LLM response: %s", e, exc_info=True)
            self.circuit_breaker.record_failure()

            if self.backup_llm:
                try:
                    backup_chain = chat_prompt | self.backup_llm | StrOutputParser()
                    return backup_chain.invoke({"prompt": prompt})
                except Exception as backup_err:
                    logger.error("Backup LLM failed: %s", backup_err)

            return self._generate_intelligent_fallback(prompt, context)

    def generate_report_data(self, chat_history: List[dict]) -> ReportSection:
        """Generate a structured health report from conversation history."""
        if not chat_history:
            return ReportSection(
                symptoms_detected=[],
                possible_conditions=[],
                suggested_precautions=["Maintain a healthy lifestyle", "Stay hydrated", "Get adequate rest"],
                when_to_consult_doctor="Consult a healthcare professional if you experience any concerning symptoms.",
                summary="No conversation history available to generate a health report.",
            )

        conversation_text = "\n".join(
            f"{msg['role'].capitalize()}: {msg['content']}" for msg in chat_history
        )

        if not self.llm:
            user_messages = [m["content"] for m in chat_history if m["role"] == "user"]
            combined = " ".join(user_messages).lower()
            keywords = [
                "fever", "headache", "nausea", "dizziness", "cough", "pain",
                "fatigue", "vomiting", "rash", "shortness of breath", "chest pain",
                "sore throat", "runny nose", "abdominal pain", "back pain",
            ]
            found = [kw for kw in keywords if kw in combined]
            return ReportSection(
                symptoms_detected=found if found else ["No specific symptoms identified"],
                possible_conditions=["Clinical evaluation recommended"],
                suggested_precautions=[
                    "Rest and stay hydrated",
                    "Monitor your symptoms",
                    "Avoid self-medication without professional guidance",
                ],
                when_to_consult_doctor="Please consult a healthcare professional for a proper evaluation.",
                summary="Health summary compiled from conversation session.",
            )

        report_prompt = """Analyze the following patient-chatbot conversation and extract health information.
Return ONLY a JSON object with this exact structure:

{{
    "symptoms_detected": ["list of symptoms mentioned by the patient"],
    "possible_conditions": ["list of possible general conditions — do not diagnose, only suggest possibilities"],
    "suggested_precautions": ["list of self-care measures and precautions"],
    "when_to_consult_doctor": "clear guidance on urgency and when to seek professional help",
    "summary": "2-3 sentence summary of the patient health concern and key findings",
    "severity_score": <integer 1-10 representing overall severity, where 1 is mild and 10 is life-threatening>,
    "risk_level": "<low|medium|high>"
}}

Conversation:
"""
        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(report_prompt + "{conversation}"),
            HumanMessagePromptTemplate.from_template("Generate the health report JSON."),
        ])

        chain = prompt | self.llm | StrOutputParser()
        try:
            response = chain.invoke({"conversation": conversation_text})
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return ReportSection(**data)
        except Exception as e:
            logger.error("Error generating report data: %s", e)

        return ReportSection(
            symptoms_detected=["Unable to extract symptoms"],
            possible_conditions=["Clinical evaluation recommended"],
            suggested_precautions=["Rest and stay hydrated", "Monitor symptoms", "Seek medical advice if symptoms worsen"],
            when_to_consult_doctor="Please consult a healthcare professional for a proper evaluation.",
            summary="Health report could not be fully generated. Please consult a healthcare professional.",
        )