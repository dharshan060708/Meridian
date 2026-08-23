"""Advanced symptom extraction with negation detection and structured output."""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any, Set
import re
from datetime import datetime


class SymptomLocation(str, Enum):
    """Body location categories for symptoms."""
    HEAD = "head"
    NECK = "neck"
    CHEST = "chest"
    ABDOMEN = "abdomen"
    BACK = "back"
    PELVIS = "pelvis"
    UPPER_EXTREMITY = "upper_extremity"
    LOWER_EXTREMITY = "lower_extremity"
    GENERAL = "general"
    SKIN = "skin"
    EYES = "eyes"
    EARS = "ears"
    NOSE = "nose"
    THROAT = "throat"
    CARDIOVASCULAR = "cardiovascular"
    RESPIRATORY = "respiratory"
    GASTROINTESTINAL = "gastrointestinal"
    NEUROLOGICAL = "neurological"
    PSYCHIATRIC = "psychiatric"
    GENITOURINARY = "genitourinary"
    MUSCULOSKELETAL = "musculoskeletal"
    ENDOCRINE = "endocrine"
    UNKNOWN = "unknown"


class SeverityLevel(str, Enum):
    """Symptom severity levels."""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    UNKNOWN = "unknown"


class OnsetType(str, Enum):
    """Symptom onset types."""
    SUDDEN = "sudden"
    GRADUAL = "gradual"
    RECENT = "recent"
    CHRONIC = "chronic"
    INTERMITTENT = "intermittent"
    UNKNOWN = "unknown"


class ProgressionType(str, Enum):
    """Symptom progression patterns."""
    IMPROVING = "improving"
    WORSENING = "worsening"
    STABLE = "stable"
    FLUCTUATING = "fluctuating"
    UNKNOWN = "unknown"


@dataclass
class ExtractedSymptom:
    """Structured representation of an extracted symptom."""
    name: str
    canonical_name: str
    location: SymptomLocation = SymptomLocation.UNKNOWN
    severity: SeverityLevel = SeverityLevel.UNKNOWN
    duration: Optional[str] = None
    onset: OnsetType = OnsetType.UNKNOWN
    progression: ProgressionType = ProgressionType.UNKNOWN
    frequency: Optional[str] = None
    negated: bool = False
    associated_symptoms: List[str] = field(default_factory=list)
    context: Optional[str] = None
    confidence: float = 1.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "canonical_name": self.canonical_name,
            "location": self.location.value,
            "severity": self.severity.value,
            "duration": self.duration,
            "onset": self.onset.value,
            "progression": self.progression.value,
            "frequency": self.frequency,
            "negated": self.negated,
            "associated_symptoms": self.associated_symptoms,
            "context": self.context,
            "confidence": self.confidence,
        }


# Comprehensive symptom dictionary with canonical names and locations
SYMPTOM_KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
    # Head/Neurological
    "headache": {"canonical": "headache", "location": SymptomLocation.HEAD, "category": "neurological"},
    "migraine": {"canonical": "migraine", "location": SymptomLocation.HEAD, "category": "neurological"},
    "head pain": {"canonical": "headache", "location": SymptomLocation.HEAD, "category": "neurological"},
    "dizziness": {"canonical": "dizziness", "location": SymptomLocation.HEAD, "category": "neurological"},
    "vertigo": {"canonical": "vertigo", "location": SymptomLocation.HEAD, "category": "neurological"},
    "lightheadedness": {"canonical": "lightheadedness", "location": SymptomLocation.HEAD, "category": "neurological"},
    "fainting": {"canonical": "syncope", "location": SymptomLocation.GENERAL, "category": "cardiovascular"},
    "syncope": {"canonical": "syncope", "location": SymptomLocation.GENERAL, "category": "cardiovascular"},
    "seizure": {"canonical": "seizure", "location": SymptomLocation.HEAD, "category": "neurological"},
    "convulsion": {"canonical": "seizure", "location": SymptomLocation.HEAD, "category": "neurological"},
    "numbness": {"canonical": "numbness", "location": SymptomLocation.NEUROLOGICAL, "category": "neurological"},
    "tingling": {"canonical": "paresthesia", "location": SymptomLocation.NEUROLOGICAL, "category": "neurological"},
    "weakness": {"canonical": "weakness", "location": SymptomLocation.GENERAL, "category": "neurological"},
    "paralysis": {"canonical": "paralysis", "location": SymptomLocation.NEUROLOGICAL, "category": "neurological"},
    "tremor": {"canonical": "tremor", "location": SymptomLocation.NEUROLOGICAL, "category": "neurological"},
    "memory loss": {"canonical": "memory impairment", "location": SymptomLocation.HEAD, "category": "neurological"},
    "confusion": {"canonical": "confusion", "location": SymptomLocation.HEAD, "category": "neurological"},
    
    # Cardiovascular
    "chest pain": {"canonical": "chest pain", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "chest discomfort": {"canonical": "chest pain", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "chest tightness": {"canonical": "chest pain", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "chest pressure": {"canonical": "chest pain", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "chest hurts": {"canonical": "chest pain", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "chest hurt": {"canonical": "chest pain", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "pain in chest": {"canonical": "chest pain", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "angina": {"canonical": "angina", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "palpitations": {"canonical": "palpitations", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "heart racing": {"canonical": "palpitations", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "irregular heartbeat": {"canonical": "arrhythmia", "location": SymptomLocation.CHEST, "category": "cardiovascular"},
    "high blood pressure": {"canonical": "hypertension", "location": SymptomLocation.CARDIOVASCULAR, "category": "cardiovascular"},
    "low blood pressure": {"canonical": "hypotension", "location": SymptomLocation.CARDIOVASCULAR, "category": "cardiovascular"},
    "shortness of breath": {"canonical": "dyspnea", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "difficulty breathing": {"canonical": "dyspnea", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "breathlessness": {"canonical": "dyspnea", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "orthopnea": {"canonical": "orthopnea", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "paroxysmal nocturnal dyspnea": {"canonical": "PND", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "swollen ankles": {"canonical": "peripheral edema", "location": SymptomLocation.LOWER_EXTREMITY, "category": "cardiovascular"},
    "edema": {"canonical": "edema", "location": SymptomLocation.GENERAL, "category": "cardiovascular"},
    
    # Respiratory
    "cough": {"canonical": "cough", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "dry cough": {"canonical": "dry cough", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "productive cough": {"canonical": "productive cough", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "hemoptysis": {"canonical": "hemoptysis", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "coughing blood": {"canonical": "hemoptysis", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "wheezing": {"canonical": "wheezing", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "stridor": {"canonical": "stridor", "location": SymptomLocation.RESPIRATORY, "category": "respiratory"},
    "sore throat": {"canonical": "pharyngitis", "location": SymptomLocation.THROAT, "category": "respiratory"},
    "hoarseness": {"canonical": "hoarseness", "location": SymptomLocation.THROAT, "category": "respiratory"},
    "runny nose": {"canonical": "rhinorrhea", "location": SymptomLocation.NOSE, "category": "respiratory"},
    "nasal congestion": {"canonical": "nasal congestion", "location": SymptomLocation.NOSE, "category": "respiratory"},
    "sneezing": {"canonical": "sneezing", "location": SymptomLocation.NOSE, "category": "respiratory"},
    "postnasal drip": {"canonical": "postnasal drip", "location": SymptomLocation.THROAT, "category": "respiratory"},
    
    # Gastrointestinal
    "nausea": {"canonical": "nausea", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "nauseous": {"canonical": "nausea", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "feeling nauseous": {"canonical": "nausea", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "queasy": {"canonical": "nausea", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "vomiting": {"canonical": "vomiting", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "throwing up": {"canonical": "vomiting", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "hematemesis": {"canonical": "hematemesis", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "vomiting blood": {"canonical": "hematemesis", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "abdominal pain": {"canonical": "abdominal pain", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "stomach pain": {"canonical": "abdominal pain", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "stomach ache": {"canonical": "abdominal pain", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "bloating": {"canonical": "bloating", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "gas": {"canonical": "flatulence", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "diarrhea": {"canonical": "diarrhea", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "constipation": {"canonical": "constipation", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "blood in stool": {"canonical": "hematochezia", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "melena": {"canonical": "melena", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "black stool": {"canonical": "melena", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "acid reflux": {"canonical": "GERD", "location": SymptomLocation.CHEST, "category": "gastrointestinal"},
    "heartburn": {"canonical": "heartburn", "location": SymptomLocation.CHEST, "category": "gastrointestinal"},
    "indigestion": {"canonical": "dyspepsia", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "loss of appetite": {"canonical": "anorexia", "location": SymptomLocation.ABDOMEN, "category": "gastrointestinal"},
    "weight loss": {"canonical": "weight loss", "location": SymptomLocation.GENERAL, "category": "general"},
    "weight gain": {"canonical": "weight gain", "location": SymptomLocation.GENERAL, "category": "general"},
    
    # Constitutional
    "fever": {"canonical": "fever", "location": SymptomLocation.GENERAL, "category": "general"},
    "high temperature": {"canonical": "fever", "location": SymptomLocation.GENERAL, "category": "general"},
    "chills": {"canonical": "chills", "location": SymptomLocation.GENERAL, "category": "general"},
    "sweating": {"canonical": "diaphoresis", "location": SymptomLocation.SKIN, "category": "general"},
    "night sweats": {"canonical": "night sweats", "location": SymptomLocation.SKIN, "category": "general"},
    "fatigue": {"canonical": "fatigue", "location": SymptomLocation.GENERAL, "category": "general"},
    "exhaustion": {"canonical": "fatigue", "location": SymptomLocation.GENERAL, "category": "general"},
    "malaise": {"canonical": "malaise", "location": SymptomLocation.GENERAL, "category": "general"},
    "lethargy": {"canonical": "lethargy", "location": SymptomLocation.GENERAL, "category": "general"},
    
    # Musculoskeletal
    "back pain": {"canonical": "back pain", "location": SymptomLocation.BACK, "category": "musculoskeletal"},
    "neck pain": {"canonical": "neck pain", "location": SymptomLocation.NECK, "category": "musculoskeletal"},
    "joint pain": {"canonical": "arthralgia", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "joint swelling": {"canonical": "joint swelling", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "muscle pain": {"canonical": "myalgia", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "muscle weakness": {"canonical": "muscle weakness", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "stiffness": {"canonical": "stiffness", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "morning stiffness": {"canonical": "morning stiffness", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "bone pain": {"canonical": "bone pain", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "fracture": {"canonical": "fracture", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    "sprain": {"canonical": "sprain", "location": SymptomLocation.MUSCULOSKELETAL, "category": "musculoskeletal"},
    
    # Skin
    "rash": {"canonical": "rash", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "skin rash": {"canonical": "rash", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "hives": {"canonical": "urticaria", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "itching": {"canonical": "pruritus", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "itchy skin": {"canonical": "pruritus", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "eczema": {"canonical": "eczema", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "psoriasis": {"canonical": "psoriasis", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "acne": {"canonical": "acne", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "skin lesion": {"canonical": "skin lesion", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "mole": {"canonical": "nevus", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "bruising": {"canonical": "ecchymosis", "location": SymptomLocation.SKIN, "category": "dermatological"},
    "bleeding": {"canonical": "bleeding", "location": SymptomLocation.SKIN, "category": "general"},
    
    # Eyes/Ears
    "blurred vision": {"canonical": "blurred vision", "location": SymptomLocation.EYES, "category": "ophthalmological"},
    "vision loss": {"canonical": "vision loss", "location": SymptomLocation.EYES, "category": "ophthalmological"},
    "double vision": {"canonical": "diplopia", "location": SymptomLocation.EYES, "category": "ophthalmological"},
    "eye pain": {"canonical": "eye pain", "location": SymptomLocation.EYES, "category": "ophthalmological"},
    "red eye": {"canonical": "red eye", "location": SymptomLocation.EYES, "category": "ophthalmological"},
    "eye infection": {"canonical": "eye infection", "location": SymptomLocation.EYES, "category": "ophthalmological"},
    "floaters": {"canonical": "floaters", "location": SymptomLocation.EYES, "category": "ophthalmological"},
    "ear pain": {"canonical": "otalgia", "location": SymptomLocation.EARS, "category": "otological"},
    "hearing loss": {"canonical": "hearing loss", "location": SymptomLocation.EARS, "category": "otological"},
    "tinnitus": {"canonical": "tinnitus", "location": SymptomLocation.EARS, "category": "otological"},
    "ringing in ears": {"canonical": "tinnitus", "location": SymptomLocation.EARS, "category": "otological"},
    
    # Genitourinary
    "painful urination": {"canonical": "dysuria", "location": SymptomLocation.GENITOURINARY, "category": "genitourinary"},
    "burning urination": {"canonical": "dysuria", "location": SymptomLocation.GENITOURINARY, "category": "genitourinary"},
    "blood in urine": {"canonical": "hematuria", "location": SymptomLocation.GENITOURINARY, "category": "genitourinary"},
    "frequent urination": {"canonical": "frequency", "location": SymptomLocation.GENITOURINARY, "category": "genitourinary"},
    "urgency": {"canonical": "urgency", "location": SymptomLocation.GENITOURINARY, "category": "genitourinary"},
    "incontinence": {"canonical": "urinary incontinence", "location": SymptomLocation.GENITOURINARY, "category": "genitourinary"},
    "kidney pain": {"canonical": "flank pain", "location": SymptomLocation.BACK, "category": "genitourinary"},
    
    # Psychiatric
    "anxiety": {"canonical": "anxiety", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    "depression": {"canonical": "depression", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    "insomnia": {"canonical": "insomnia", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    "sleep problems": {"canonical": "insomnia", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    "panic attack": {"canonical": "panic attack", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    "mood swings": {"canonical": "mood swings", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    "hallucinations": {"canonical": "hallucinations", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    "suicidal thoughts": {"canonical": "suicidal ideation", "location": SymptomLocation.PSYCHIATRIC, "category": "psychiatric"},
    
    # Endocrine
    "excessive thirst": {"canonical": "polydipsia", "location": SymptomLocation.ENDOCRINE, "category": "endocrine"},
    "frequent urination": {"canonical": "polyuria", "location": SymptomLocation.ENDOCRINE, "category": "endocrine"},
    "thyroid": {"canonical": "thyroid symptoms", "location": SymptomLocation.ENDOCRINE, "category": "endocrine"},
    "diabetes": {"canonical": "diabetes symptoms", "location": SymptomLocation.ENDOCRINE, "category": "endocrine"},
    "hormonal imbalance": {"canonical": "hormonal imbalance", "location": SymptomLocation.ENDOCRINE, "category": "endocrine"},
    "cold intolerance": {"canonical": "cold intolerance", "location": SymptomLocation.ENDOCRINE, "category": "endocrine"},
    "heat intolerance": {"canonical": "heat intolerance", "location": SymptomLocation.ENDOCRINE, "category": "endocrine"},
    
    # Allergic
    "allergic reaction": {"canonical": "allergic reaction", "location": SymptomLocation.GENERAL, "category": "allergic"},
    "allergy": {"canonical": "allergy", "location": SymptomLocation.GENERAL, "category": "allergic"},
    "hives": {"canonical": "urticaria", "location": SymptomLocation.SKIN, "category": "allergic"},
    "swelling": {"canonical": "angioedema", "location": SymptomLocation.GENERAL, "category": "allergic"},
    "anaphylaxis": {"canonical": "anaphylaxis", "location": SymptomLocation.GENERAL, "category": "allergic"},
    
    # Pediatric
    "irritable": {"canonical": "irritability", "location": SymptomLocation.GENERAL, "category": "pediatric"},
    "not eating": {"canonical": "poor feeding", "location": SymptomLocation.ABDOMEN, "category": "pediatric"},
    "not drinking": {"canonical": "poor fluid intake", "location": SymptomLocation.ABDOMEN, "category": "pediatric"},
}

# Negation patterns
NEGATION_PATTERNS = [
    r"\b(no|not|don'?t|doesn'?t|didn'?t|haven'?t|hasn'?t|hadn'?t|won'?t|wouldn'?t|can'?t|couldn'?t|shouldn'?t)\b",
    r"\b(without|absence of|lack of|free from|clear of)\b",
    r"\b(denie[sd]|negates?|rules? out)\b",
]

# Severity indicators
SEVERITY_PATTERNS = {
    SeverityLevel.MILD: [
        r"\b(mild|slight|minor|a little|barely|occasional)\b",
    ],
    SeverityLevel.MODERATE: [
        r"\b(moderate|significant|noticeable|bothersome|persistent)\b",
    ],
    SeverityLevel.SEVERE: [
        r"\b(severe|intense|extreme|excruciating|debilitating|agonizing|unbearable|worst)\b",
        r"\b(can'?t\s+(?:stand|bear|take|handle))\b",
    ],
}

# Duration patterns
DURATION_PATTERN = re.compile(
    r"\b(?:for|since|lasting|lasted)\s+"
    r"(\d+\s*(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?))",
    re.IGNORECASE
)

# Onset patterns
ONSET_PATTERNS = {
    OnsetType.SUDDEN: [r"\b(sudden(?:ly)?|abrupt(?:ly)?|acute|instant)\b"],
    OnsetType.GRADUAL: [r"\b(gradual(?:ly)?|slow(?:ly)?|progressive|over time)\b"],
    OnsetType.RECENT: [r"\b(recent(?:ly)?|new|just started|today|yesterday)\b"],
    OnsetType.CHRONIC: [r"\b(chronic|long[- ]?term|ongoing|persistent|for (?:months|years))\b"],
    OnsetType.INTERMITTENT: [r"\b(intermittent|on and off|comes and goes|sporadic)\b"],
}

# Frequency patterns
FREQUENCY_PATTERN = re.compile(
    r"\b(\d+\s*times?\s*(?:per|a|each)\s*(?:day|week|month|hour)|"
    r"daily|hourly|weekly|monthly|constantly|continuously|occasionally|rarely)\b",
    re.IGNORECASE
)

# Progression patterns
PROGRESSION_PATTERNS = {
    ProgressionType.IMPROVING: [r"\b(getting better|improving|resolving|going away|less)\b"],
    ProgressionType.WORSENING: [r"\b(getting worse|worsening|increasing|more severe|progressing)\b"],
    ProgressionType.STABLE: [r"\b(stable|same|unchanged|constant)\b"],
    ProgressionType.FLUCTUATING: [r"\b(fluctuating|comes and goes|varies|up and down)\b"],
}


class SymptomExtractor:
    """Advanced symptom extractor with negation detection and structured output."""
    
    def __init__(self, use_spacy: bool = True):
        self.use_spacy = use_spacy
        self._nlp = None
        if use_spacy:
            try:
                import spacy
                self._nlp = spacy.load("en_core_web_sm")
            except Exception:
                self._nlp = None
        
        # Build negation pattern
        self._negation_re = re.compile("|".join(NEGATION_PATTERNS), re.IGNORECASE)
        
        # Compile severity patterns
        self._severity_patterns = {
            level: [re.compile(p, re.IGNORECASE) for p in patterns]
            for level, patterns in SEVERITY_PATTERNS.items()
        }
        
        # Compile onset patterns
        self._onset_patterns = {
            onset: [re.compile(p, re.IGNORECASE) for p in patterns]
            for onset, patterns in ONSET_PATTERNS.items()
        }
        
        # Compile progression patterns
        self._progression_patterns = {
            prog: [re.compile(p, re.IGNORECASE) for p in patterns]
            for prog, patterns in PROGRESSION_PATTERNS.items()
        }
    
    def extract(self, text: str, explicit_symptoms: Optional[List[str]] = None) -> List[ExtractedSymptom]:
        """Extract structured symptoms from text."""
        if explicit_symptoms:
            return self._process_explicit_symptoms(explicit_symptoms, text)
        
        # Find all symptom mentions in text
        found_symptoms = self._find_symptoms(text)
        
        # Process each found symptom
        extracted = []
        for match in found_symptoms:
            symptom = self._process_symptom_match(match, text)
            if symptom:
                extracted.append(symptom)
        
        # Deduplicate by canonical name
        return self._deduplicate(extracted)
    
    def _find_symptoms(self, text: str) -> List[re.Match]:
        """Find all symptom mentions in text."""
        text_lower = text.lower()
        matches = []
        
        # Sort symptoms by length (longest first) to match multi-word symptoms first
        sorted_symptoms = sorted(SYMPTOM_KNOWLEDGE_BASE.keys(), key=len, reverse=True)
        
        for symptom in sorted_symptoms:
            # Escape special regex characters
            escaped = re.escape(symptom)
            pattern = re.compile(rf"\b{escaped}\b", re.IGNORECASE)
            for match in pattern.finditer(text):
                matches.append(match)
        
        return matches
    
    def _process_symptom_match(self, match: re.Match, text: str) -> Optional[ExtractedSymptom]:
        """Process a single symptom match into an ExtractedSymptom."""
        symptom_text = match.group().lower()
        knowledge = SYMPTOM_KNOWLEDGE_BASE.get(symptom_text)
        
        if not knowledge:
            return None
        
        # Check for negation in context around the match
        negated = self._check_negation(match, text)
        
        # Extract context window around the match
        context_start = max(0, match.start() - 100)
        context_end = min(len(text), match.end() + 100)
        context_window = text[context_start:context_end]
        
        # Extract attributes
        severity = self._extract_severity(context_window)
        duration = self._extract_duration(context_window)
        onset = self._extract_onset(context_window)
        progression = self._extract_progression(context_window)
        frequency = self._extract_frequency(context_window)
        
        return ExtractedSymptom(
            name=symptom_text,
            canonical_name=knowledge["canonical"],
            location=knowledge["location"],
            severity=severity,
            duration=duration,
            onset=onset,
            progression=progression,
            frequency=frequency,
            negated=negated,
            context=context_window.strip(),
            confidence=0.9,
        )
    
    def _check_negation(self, match: re.Match, text: str) -> bool:
        """Check if the symptom is negated in the text."""
        # Look in a window before the match
        window_start = max(0, match.start() - 50)
        window_text = text[window_start:match.start()].lower()
        
        return bool(self._negation_re.search(window_text))
    
    def _extract_severity(self, text: str) -> SeverityLevel:
        """Extract severity from text."""
        for level, patterns in self._severity_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    return level
        return SeverityLevel.UNKNOWN
    
    def _extract_duration(self, text: str) -> Optional[str]:
        """Extract duration from text."""
        match = DURATION_PATTERN.search(text)
        return match.group(1) if match else None
    
    def _extract_onset(self, text: str) -> OnsetType:
        """Extract onset type from text."""
        for onset, patterns in self._onset_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    return onset
        return OnsetType.UNKNOWN
    
    def _extract_progression(self, text: str) -> ProgressionType:
        """Extract progression from text."""
        for prog, patterns in self._progression_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    return prog
        return ProgressionType.UNKNOWN
    
    def _extract_frequency(self, text: str) -> Optional[str]:
        """Extract frequency from text."""
        match = FREQUENCY_PATTERN.search(text)
        return match.group(1) if match else None
    
    def _process_explicit_symptoms(self, symptoms: List[str], text: str) -> List[ExtractedSymptom]:
        """Process explicitly provided symptoms."""
        extracted = []
        for symptom in symptoms:
            knowledge = SYMPTOM_KNOWLEDGE_BASE.get(symptom.lower())
            if knowledge:
                extracted.append(ExtractedSymptom(
                    name=symptom,
                    canonical_name=knowledge["canonical"],
                    location=knowledge["location"],
                    context=text,
                ))
        return extracted
    
    def _deduplicate(self, symptoms: List[ExtractedSymptom]) -> List[ExtractedSymptom]:
        """Deduplicate symptoms by canonical name, keeping highest confidence."""
        seen: Dict[str, ExtractedSymptom] = {}
        for symptom in symptoms:
            key = symptom.canonical_name
            if key not in seen or symptom.confidence > seen[key].confidence:
                seen[key] = symptom
        return list(seen.values())


def extract_symptoms(text: str, explicit_symptoms: Optional[List[str]] = None) -> List[ExtractedSymptom]:
    """Convenience function for symptom extraction."""
    extractor = SymptomExtractor()
    return extractor.extract(text, explicit_symptoms)