"""Emergency detection for life-threatening medical conditions."""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
import re


class EmergencyIndicator(str, Enum):
    """Standardized emergency indicators."""
    CHEST_PAIN = "chest_pain"
    DIFFICULTY_BREATHING = "difficulty_breathing"
    UNCONSCIOUSNESS = "unconsciousness"
    STROKE_SYMPTOMS = "stroke_symptoms"
    SEVERE_BLEEDING = "severe_bleeding"
    SEIZURE = "seizure"
    SUICIDAL_INTENT = "suicidal_intent"
    SEVERE_ALLERGIC_REACTION = "severe_allergic_reaction"
    POISONING = "poisoning"
    SEVERE_TRAUMA = "severe_trauma"
    PREGNANCY_EMERGENCY = "pregnancy_emergency"
    SEVERE_NEUROLOGICAL = "severe_neurological"
    LIFE_THREATENING = "life_threatening"


@dataclass
class EmergencyDetectionResult:
    """Result of emergency detection analysis."""
    is_emergency: bool
    indicators: List[EmergencyIndicator]
    matched_patterns: List[str]
    urgency_message: str
    confidence: float


# Emergency patterns - organized by indicator type
EMERGENCY_PATTERNS: dict[EmergencyIndicator, List[str]] = {
    EmergencyIndicator.CHEST_PAIN: [
        r"\b(chest\s+pain|chest\s+discomfort|chest\s+tightness|chest\s+pressure)\b",
        r"\b(angina|heart\s+attack|myocardial\s+infarction)\b",
        r"\b(crushing\s+chest|squeezing\s+chest)\b",
    ],
    EmergencyIndicator.DIFFICULTY_BREATHING: [
        r"\b(can'?t\s+breathe|cannot\s+breathe|difficulty\s+breathing)\b",
        r"\b(shortness\s+of\s+breath|short\s+of\s+breath|sob\b)",
        r"\b(gasping\s+for\s+air|air\s+hunger|dyspnea)\b",
        r"\b(not\s+getting\s+enough\s+air)\b",
    ],
    EmergencyIndicator.UNCONSCIOUSNESS: [
        r"\b(unconscious|passed\s+out|fainted|blacked\s+out)\b",
        r"\b(not\s+responding|unresponsive|won'?t\s+wake)\b",
        r"\b(loss\s+of\s+consciousness)\b",
    ],
    EmergencyIndicator.STROKE_SYMPTOMS: [
        r"\b(facial\s+droop|face\s+drooping|one\s+side\s+(?:of\s+)?face)\b",
        r"\b(arm\s+weakness|can'?t\s+(?:raise|move|feel)\s+(?:my|the)\s+arm)\b",
        r"\b(speech\s+difficulty|slurred\s+speech|can'?t\s+speak|garbled\s+speech)\b",
        r"\b(sudden\s+(?:numbness|weakness|confusion|vision\s+loss))\b",
        r"\b(stroke|tia|transient\s+ischemic)\b",
    ],
    EmergencyIndicator.SEVERE_BLEEDING: [
        r"\b(severe\s+bleeding|heavy\s+bleeding|profuse\s+bleeding)\b",
        r"\b(blood\s+(?:spurting|gushing|pouring)|won'?t\s+stop\s+bleeding)\b",
        r"\b(arterial\s+bleeding|hemorrhage)\b",
    ],
    EmergencyIndicator.SEIZURE: [
        r"\b(seizure|convulsion|fit|shaking\s+uncontrollably)\b",
        r"\b(tonic[-\s]?clonic|grand\s+mal)\b",
        r"\b(staring\s+spell|absence\s+seizure)\b",
    ],
    EmergencyIndicator.SUICIDAL_INTENT: [
        r"\b(want\s+to\s+(?:die|kill\s+myself|end\s+(?:it|my\s+life)|hurt\s+myself|harm\s+myself))\b",
        r"\b(suicidal|suicide|self[-\s]?harm)\b",
        r"\b(better\s+off\s+dead|don'?t\s+want\s+to\s+live)\b",
    ],
    EmergencyIndicator.SEVERE_ALLERGIC_REACTION: [
        r"\b(anaphylaxis|anaphylactic)\b",
        r"\b(throat\s+(?:closing|swelling|tightening))\b",
        r"\b(swollen\s+(?:lips|tongue|throat|face)|angioedema)\b",
        r"\b(severe\s+allergic\s+reaction)\b",
        r"\b(allergic\s+reaction.*(?:throat|breathing|swelling))\b",
        r"\b(throat\s+(?:is\s+)?(?:closing|swelling|tightening))\b",
    ],
    EmergencyIndicator.POISONING: [
        r"\b(poison(?:ed|ing)?|overdose|od\s+on)\b",
        r"\b(swallowed\s+(?:something|pills?|chemicals?))\b",
        r"\b(toxic\s+exposure|ingested\s+poison)\b",
    ],
    EmergencyIndicator.SEVERE_TRAUMA: [
        r"\b(severe\s+(?:injury|trauma|wound)|major\s+trauma)\b",
        r"\b(crush\s+injury|amputation|degloving)\b",
        r"\b(penetrating\s+(?:wound|injury)|impaled)\b",
    ],
    EmergencyIndicator.PREGNANCY_EMERGENCY: [
        r"\b(pregnant\s+and\s+(?:bleeding|cramping|pain))\b",
        r"\b(ectopic\s+pregnancy|miscarriage|placental\s+abruption)\b",
        r"\b(water\s+broke|contractions\s+(?:before|early)\s+\d+\s+weeks)\b",
    ],
    EmergencyIndicator.SEVERE_NEUROLOGICAL: [
        r"\b(sudden\s+(?:severe\s+)?headache|worst\s+headache\s+of\s+my\s+life)\b",
        r"\b(sudden\s+(?:vision\s+loss|double\s+vision|blindness))\b",
        r"\b(sudden\s+(?:weakness|paralysis|numbness)\s+(?:on\s+one\s+side)?)\b",
    ],
    EmergencyIndicator.LIFE_THREATENING: [
        r"\b(life[-\s]?threatening|dying|critical\s+condition)\b",
        r"\b(emergency|urgent|immediate\s+(?:care|attention))\b",
    ],
}


# Compile patterns for performance
_COMPILED_PATTERNS: dict[EmergencyIndicator, List[re.Pattern]] = {
    indicator: [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
    for indicator, patterns in EMERGENCY_PATTERNS.items()
}


class EmergencyDetector:
    """Detects emergency medical conditions from text input."""

    def __init__(self, confidence_threshold: float = 0.3):  # Lowered threshold
        self.confidence_threshold = confidence_threshold

    def detect(self, text: str, region: Optional[str] = None) -> EmergencyDetectionResult:
        """Detect emergency indicators in text."""
        text_lower = text.lower()
        matched_indicators: List[EmergencyIndicator] = []
        matched_patterns: List[str] = []
        
        # Simple negation pattern for context checks
        negation_re = re.compile(r"\b(no|not|don'?t|doesn'?t|didn'?t|haven'?t|hasn'?t|hadn'?t|won'?t|wouldn'?t|can'?t|couldn'?t|shouldn'?t|without|absence of|lack of|free from|clear of|denie[sd]|negates?|rules? out)\b", re.IGNORECASE)

        for indicator, patterns in _COMPILED_PATTERNS.items():
            for pattern in patterns:
                for match in pattern.finditer(text_lower):
                    # Check if there is a negation keyword preceding the match within 50 characters
                    window_start = max(0, match.start() - 50)
                    window_text = text_lower[window_start:match.start()]
                    if negation_re.search(window_text):
                        continue
                    
                    if indicator not in matched_indicators:
                        matched_indicators.append(indicator)
                    if pattern.pattern not in matched_patterns:
                        matched_patterns.append(pattern.pattern)

        is_emergency = len(matched_indicators) > 0
        confidence = min(len(matched_indicators) * 0.4, 1.0) if is_emergency else 0.0

        urgency_message = self._build_urgency_message(matched_indicators, region=region)

        return EmergencyDetectionResult(
            is_emergency=is_emergency,
            indicators=matched_indicators,
            matched_patterns=matched_patterns,
            urgency_message=urgency_message,
            confidence=confidence,
        )

    def _build_urgency_message(self, indicators: List[EmergencyIndicator], region: Optional[str] = None) -> str:
        if not indicators:
            return ""

        # Retrieve region contacts
        from ..core.settings import settings
        contacts = settings.emergency_contacts.get(
            (region or "").upper(),
            settings.emergency_contacts.get("GLOBAL", {
                "emergency": "local emergency services",
                "crisis": "your local crisis line",
                "info": "consult your local health authority"
            })
        )

        emergency_num = contacts.get("emergency", "local emergency services")
        crisis_num = contacts.get("crisis", "your local crisis line")

        base_message = (
            "🚨 URGENT MEDICAL ATTENTION REQUIRED\n\n"
            "Your symptoms may indicate a serious medical emergency. "
            f"Please seek immediate professional medical care or contact your local emergency services (dial {emergency_num}).\n\n"
            "**Do not rely on this chatbot for emergency treatment.**"
        )

        specific_guidance = {
            EmergencyIndicator.CHEST_PAIN: "Chest pain can indicate a heart attack. Call emergency services immediately.",
            EmergencyIndicator.DIFFICULTY_BREATHING: "Difficulty breathing is a medical emergency. Call emergency services now.",
            EmergencyIndicator.UNCONSCIOUSNESS: "Unconsciousness requires immediate emergency response.",
            EmergencyIndicator.STROKE_SYMPTOMS: "Stroke symptoms require immediate emergency care. Remember FAST: Face, Arms, Speech, Time.",
            EmergencyIndicator.SEVERE_BLEEDING: "Severe bleeding can be life-threatening. Apply pressure and call emergency services.",
            EmergencyIndicator.SEIZURE: "Seizures require medical evaluation. Ensure safety and call emergency services if prolonged.",
            EmergencyIndicator.SUICIDAL_INTENT: f"If you are having thoughts of harming yourself, please contact a crisis helpline immediately: dial {crisis_num}.",
            EmergencyIndicator.SEVERE_ALLERGIC_REACTION: "Severe allergic reaction (anaphylaxis) is a medical emergency. Use epinephrine if available and call emergency services.",
            EmergencyIndicator.POISONING: "Suspected poisoning requires immediate poison control and emergency care.",
            EmergencyIndicator.SEVERE_TRAUMA: "Severe trauma requires immediate emergency medical attention.",
            EmergencyIndicator.PREGNANCY_EMERGENCY: "Pregnancy-related emergencies require immediate obstetric care.",
            EmergencyIndicator.SEVERE_NEUROLOGICAL: "Sudden severe neurological symptoms may indicate stroke or other emergency.",
        }

        details = []
        for indicator in indicators:
            if indicator in specific_guidance:
                details.append(specific_guidance[indicator])

        if details:
            return base_message + "\n\n" + "\n".join(details)
        return base_message


# Module-level detector instance
_detector = EmergencyDetector()


def detect_emergency(text: str) -> EmergencyDetectionResult:
    """Convenience function to detect emergencies."""
    return _detector.detect(text)


def get_emergency_message(indicators: List[EmergencyIndicator]) -> str:
    """Get formatted emergency message for indicators."""
    return _detector._build_urgency_message(indicators)