"""Red flag detection for high-risk medical symptoms."""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
import re


class RedFlag(str, Enum):
    """Standardized red flag categories."""
    # Cardiovascular
    CHEST_PAIN_AT_REST = "chest_pain_at_rest"
    CHEST_PAIN_EXERTIONAL = "chest_pain_exertional"
    PALPITATIONS_WITH_SYNCOPE = "palpitations_with_syncope"
    
    # Respiratory
    HEMOPTYSIS = "hemoptysis"
    STRIDOR = "stridor"
    RESPIRATORY_DISTRESS = "respiratory_distress"
    
    # Neurological
    SUDDEN_ONSET_HEADACHE = "sudden_onset_headache"
    FOCAL_NEUROLOGIC_DEFICIT = "focal_neurologic_deficit"
    ALTERED_MENTAL_STATUS = "altered_mental_status"
    NEW_ONSET_SEIZURE = "new_onset_seizure"
    
    # Gastrointestinal
    HEMATEMESIS = "hematemesis"
    MELENA = "melena"
    HEMATOCHEZIA = "hematochezia"
    SEVERE_ABDOMINAL_PAIN = "severe_abdominal_pain"
    
    # Infectious
    FEVER_WITH_IMMUNOCOMPROMISE = "fever_with_immunocompromise"
    FEVER_WITH_RASH = "fever_with_rash"
    SEPSIS_SIGNS = "sepsis_signs"
    
    # Psychiatric
    SUICIDAL_IDEATION = "suicidal_ideation"
    HOMICIDAL_IDEATION = "homicidal_ideation"
    PSYCHOSIS = "psychosis"
    
    # Obstetric/Gynecologic
    VAGINAL_BLEEDING_PREGNANCY = "vaginal_bleeding_pregnancy"
    SEVERE_PELVIC_PAIN = "severe_pelvic_pain"
    
    # Pediatric
    FEVER_IN_NEONATE = "fever_in_neonate"
    LETHARGY_IN_CHILD = "lethargy_in_child"
    DEHYDRATION_SIGNS = "dehydration_signs"
    
    # General
    UNEXPLAINED_WEIGHT_LOSS = "unexplained_weight_loss"
    NIGHT_SWEATS = "night_sweats"
    PERSISTENT_FEVER = "persistent_fever"


@dataclass
class RedFlagDetectionResult:
    """Result of red flag detection."""
    red_flags: List[RedFlag]
    matched_patterns: List[str]
    risk_level: str  # "low", "medium", "high", "critical"
    recommendation: str


# Red flag patterns with associated risk levels
RED_FLAG_PATTERNS: dict[RedFlag, dict] = {
    RedFlag.CHEST_PAIN_AT_REST: {
        "patterns": [
            r"\b(chest\s+pain\s+(?:at\s+rest|while\s+resting|not\s+exerting))\b",
            r"\b(resting\s+chest\s+pain)\b",
        ],
        "risk": "critical",
    },
    RedFlag.CHEST_PAIN_EXERTIONAL: {
        "patterns": [
            r"\b(chest\s+pain\s+(?:on|with|during)\s+(?:exertion|exercise|walking|activity))\b",
            r"\b(exertional\s+chest\s+pain)\b",
        ],
        "risk": "high",
    },
    RedFlag.PALPITATIONS_WITH_SYNCOPE: {
        "patterns": [
            r"\b(palpitation.*(?:faint|syncope|pass\s+out|dizziness))\b",
            r"\b((?:faint|syncope|dizzy).*palpitation)\b",
        ],
        "risk": "critical",
    },
    RedFlag.HEMOPTYSIS: {
        "patterns": [
            r"\b(coughing\s+up\s+blood|cough\s+blood|blood\s+in\s+sputum)\b",
            r"\b(hemoptysis)\b",
        ],
        "risk": "critical",
    },
    RedFlag.STRIDOR: {
        "patterns": [
            r"\b(stridor|high[-\s]?pitched\s+breathing|noisy\s+breathing)\b",
        ],
        "risk": "critical",
    },
    RedFlag.RESPIRATORY_DISTRESS: {
        "patterns": [
            r"\b(respiratory\s+distress|work\s+of\s+breathing|accessory\s+muscle\s+use)\b",
            r"\b(tracheal\s+tug|nasal\s+flaring|intercostal\s+recession)\b",
        ],
        "risk": "critical",
    },
    RedFlag.SUDDEN_ONSET_HEADACHE: {
        "patterns": [
            r"\b(sudden\s+(?:severe\s+)?headache|thunderclap\s+headache)\b",
            r"\b(worst\s+headache\s+of\s+(?:my\s+)?life)\b",
        ],
        "risk": "critical",
    },
    RedFlag.FOCAL_NEUROLOGIC_DEFICIT: {
        "patterns": [
            r"\b(one\s+side\s+(?:weak|numb|paralyzed)|hemiparesis|hemiplegia)\b",
            r"\b(facial\s+(?:droop|weakness|asymmetry))\b",
            r"\b(slurred\s+speech|dysarthria|aphasia)\b",
            r"\b(vision\s+(?:loss|double|field\s+cut))\b",
            r"\b(can'?t\s+(?:move|feel|raise)\s+(?:my|the)\s+(?:arm|leg|face))\b",
            r"\b(one\s+side\s+of\s+(?:my|the)\s+(?:body|face)\s+(?:numb|weak))\b",
            r"\b((?:my|the)\s+(?:arm|leg|face)\s+is\s+(?:numb|weak|paralyzed))\b",
        ],
        "risk": "critical",
    },
    RedFlag.ALTERED_MENTAL_STATUS: {
        "patterns": [
            r"\b(confus(?:ed|ion)|disoriented|altered\s+mental\s+status)\b",
            r"\b(not\s+making\s+sense|personality\s+change)\b",
            r"\b(lethargic|difficult\s+to\s+arouse|obtunded)\b",
        ],
        "risk": "high",
    },
    RedFlag.NEW_ONSET_SEIZURE: {
        "patterns": [
            r"\b(first\s+(?:seizure|convulsion|fit)|new\s+seizure)\b",
            r"\b(never\s+had\s+(?:a\s+)?seizure\s+before)\b",
        ],
        "risk": "high",
    },
    RedFlag.HEMATEMESIS: {
        "patterns": [
            r"\b(vomit(?:ing|ed)\s+blood|blood\s+in\s+vomit|coffee\s+ground\s+vomit)\b",
            r"\b(hematemesis)\b",
        ],
        "risk": "critical",
    },
    RedFlag.MELENA: {
        "patterns": [
            r"\b(black\s+(?:tarry\s+)?stool|tarry\s+stool|melena)\b",
        ],
        "risk": "high",
    },
    RedFlag.HEMATOCHEZIA: {
        "patterns": [
            r"\b(bright\s+red\s+blood\s+(?:per\s+rectum|in\s+stool)|hematochezia)\b",
            r"\b(blood\s+(?:from|per)\s+rectum)\b",
        ],
        "risk": "high",
    },
    RedFlag.SEVERE_ABDOMINAL_PAIN: {
        "patterns": [
            r"\b(severe\s+abdominal\s+pain|worst\s+abdominal\s+pain)\b",
            r"\b(abdominal\s+pain\s+(?:with|and)\s+(?:fever|vomiting|rigidity))\b",
            r"\b(guarding|rebound\s+tenderness|rigid\s+abdomen)\b",
        ],
        "risk": "high",
    },
    RedFlag.FEVER_WITH_IMMUNOCOMPROMISE: {
        "patterns": [
            r"\b(fever.*(?:chemo|immunosuppressed|immunocompromised|transplant|hiv|aids))\b",
            r"\b((?:chemo|immunosuppressed|transplant|hiv).*fever)\b",
        ],
        "risk": "critical",
    },
    RedFlag.FEVER_WITH_RASH: {
        "patterns": [
            r"\b(fever.*rash|rash.*fever|petechiae|purpura)\b",
        ],
        "risk": "high",
    },
    RedFlag.SEPSIS_SIGNS: {
        "patterns": [
            r"\b(sepsis|septic|bacteremia)\b",
            r"\b(fever.*(?:tachycardia|hypotension|confusion|low\s+bp|high\s+heart\s+rate))\b",
        ],
        "risk": "critical",
    },
    RedFlag.SUICIDAL_IDEATION: {
        "patterns": [
            r"\b(want\s+to\s+(?:die|kill\s+myself|end\s+(?:it|my\s+life)|hurt\s+myself|harm\s+myself))\b",
            r"\b(suicidal\s+(?:thoughts?|ideation|plan))\b",
            r"\b(better\s+off\s+dead|don'?t\s+want\s+to\s+live)\b",
        ],
        "risk": "critical",
    },
    RedFlag.HOMICIDAL_IDEATION: {
        "patterns": [
            r"\b(want\s+to\s+(?:kill|hurt|harm)\s+(?:someone|others|people))\b",
            r"\b(homicidal\s+(?:thoughts?|ideation))\b",
        ],
        "risk": "critical",
    },
    RedFlag.PSYCHOSIS: {
        "patterns": [
            r"\b(hallucinat(?:e|ing|ion)|hearing\s+voices|seeing\s+things)\b",
            r"\b(delusion|paranoid|psychotic)\b",
        ],
        "risk": "high",
    },
    RedFlag.VAGINAL_BLEEDING_PREGNANCY: {
        "patterns": [
            r"\b(pregnant.*(?:bleeding|spotting)|bleeding.*pregnant)\b",
            r"\b(vaginal\s+bleeding\s+(?:during|in)\s+pregnancy)\b",
        ],
        "risk": "high",
    },
    RedFlag.SEVERE_PELVIC_PAIN: {
        "patterns": [
            r"\b(severe\s+pelvic\s+pain|ruptured\s+(?:ovarian\s+)?cyst|ectopic)\b",
        ],
        "risk": "high",
    },
    RedFlag.FEVER_IN_NEONATE: {
        "patterns": [
            r"\b((?:newborn|infant|baby|neonate)\s+(?:has\s+)?fever)\b",
            r"\b(fever\s+(?:in|under)\s+(?:2\s+months?|60\s+days?|3\s+months?))\b",
            r"\b((?:2|3|4|5|6|7|8|9|10|11|12|13|14|15|16|17|18|19|20|21|22|23|24|25|26|27|28|29|30|31|32|33|34|35|36|37|38|39|40|41|42|43|44|45|46|47|48|49|50|51|52|53|54|55|56|57|58|59|60)\s+days?\s+old.*fever)\b",
            r"\b(week\s+old.*fever|weeks?\s+old.*fever)\b",
        ],
        "risk": "critical",
    },
    RedFlag.LETHARGY_IN_CHILD: {
        "patterns": [
            r"\b(child|toddler|infant).*lethargic|lethargic.*(?:child|toddler|infant)\b",
            r"\b(won'?t\s+wake\s+up|difficult\s+to\s+wake|unresponsive\s+child)\b",
        ],
        "risk": "critical",
    },
    RedFlag.DEHYDRATION_SIGNS: {
        "patterns": [
            r"\b(dehydrat(?:ed|ion)|no\s+tears|dry\s+mouth|sunken\s+eyes|no\s+urine)\b",
        ],
        "risk": "high",
    },
    RedFlag.UNEXPLAINED_WEIGHT_LOSS: {
        "patterns": [
            r"\b(unexplained\s+weight\s+loss|lost\s+weight\s+without\s+trying)\b",
        ],
        "risk": "medium",
    },
    RedFlag.NIGHT_SWEATS: {
        "patterns": [
            r"\b(night\s+sweats|soaking\s+night\s+sweats|drenching\s+sweats)\b",
        ],
        "risk": "medium",
    },
    RedFlag.PERSISTENT_FEVER: {
        "patterns": [
            r"\b(fever\s+(?:for|lasting)\s+(?:\d+\s+days?|more\s+than\s+3\s+days?))\b",
            r"\b(persistent\s+fever|recurrent\s+fever)\b",
        ],
        "risk": "medium",
    },
}


# Compile patterns
_COMPILED_RED_FLAGS: dict[RedFlag, List[re.Pattern]] = {
    flag: [re.compile(p, re.IGNORECASE) for p in data["patterns"]]
    for flag, data in RED_FLAG_PATTERNS.items()
}


_RISK_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


class RedFlagDetector:
    """Detects red flag symptoms indicating serious underlying conditions."""

    def __init__(self):
        pass

    def detect(self, text: str, age: Optional[int] = None, is_pregnant: bool = False) -> RedFlagDetectionResult:
        """Detect red flags in text."""
        text_lower = text.lower()
        matched_flags: List[RedFlag] = []
        matched_patterns: List[str] = []
        
        # Simple negation pattern for context checks
        negation_re = re.compile(r"\b(no|not|don'?t|doesn'?t|didn'?t|haven'?t|hasn'?t|hadn'?t|won'?t|wouldn'?t|can'?t|couldn'?t|shouldn'?t|without|absence of|lack of|free from|clear of|denie[sd]|negates?|rules? out)\b", re.IGNORECASE)

        for flag, patterns in _COMPILED_RED_FLAGS.items():
            for pattern in patterns:
                for match in pattern.finditer(text_lower):
                    # Check if there is a negation keyword preceding the match within 50 characters
                    window_start = max(0, match.start() - 50)
                    window_text = text_lower[window_start:match.start()]
                    if negation_re.search(window_text):
                        continue
                    
                    if flag not in matched_flags:
                        matched_flags.append(flag)
                    if pattern.pattern not in matched_patterns:
                        matched_patterns.append(pattern.pattern)

        # Determine overall risk level
        risk_level = "low"
        if matched_flags:
            risk_level = max(
                (RED_FLAG_PATTERNS[flag]["risk"] for flag in matched_flags),
                key=lambda r: _RISK_ORDER[r]
            )

        recommendation = self._build_recommendation(matched_flags, risk_level, age, is_pregnant)

        return RedFlagDetectionResult(
            red_flags=matched_flags,
            matched_patterns=matched_patterns,
            risk_level=risk_level,
            recommendation=recommendation,
        )

    def _build_recommendation(
        self,
        flags: List[RedFlag],
        risk_level: str,
        age: Optional[int],
        is_pregnant: bool
    ) -> str:
        if not flags:
            return "No red flags detected. Continue monitoring symptoms."

        base_recs = {
            "critical": "🚨 SEEK EMERGENCY MEDICAL CARE IMMEDIATELY. Call emergency services or go to the nearest emergency department.",
            "high": "⚠️ URGENT: Contact a healthcare provider immediately or seek urgent care evaluation today.",
            "medium": "⚠️ Schedule an appointment with a healthcare provider within 24-48 hours for evaluation.",
            "low": "Monitor symptoms and consult a healthcare professional if they worsen or persist.",
        }

        rec = base_recs.get(risk_level, base_recs["low"])

        # Add specific guidance for critical flags
        critical_flags = [f for f in flags if RED_FLAG_PATTERNS[f]["risk"] == "critical"]
        if critical_flags:
            specific = self._get_specific_guidance(critical_flags)
            if specific:
                rec += "\n\nSpecific concerns detected:\n" + "\n".join(f"• {s}" for s in specific)

        # Age-specific guidance
        if age is not None:
            if age < 2:
                rec += "\n\n⚠️ Infants and young children can deteriorate rapidly. Seek care promptly."
            elif age > 65:
                rec += "\n\n⚠️ Older adults may have atypical presentations. Lower threshold for evaluation."

        # Pregnancy-specific guidance
        if is_pregnant:
            rec += "\n\n⚠️ Pregnancy alters clinical presentation. Contact your obstetric provider."

        # Crisis line for suicidal ideation
        if RedFlag.SUICIDAL_IDEATION in flags:
            rec += "\n\n🆘 Crisis helpline: 988 (US) or your local crisis line."

        return rec

    def _get_specific_guidance(self, flags: List[RedFlag]) -> List[str]:
        guidance = {
            RedFlag.CHEST_PAIN_AT_REST: "Chest pain at rest may indicate heart attack",
            RedFlag.HEMOPTYSIS: "Coughing up blood requires urgent evaluation",
            RedFlag.STRIDOR: "Stridor indicates airway obstruction - emergency",
            RedFlag.RESPIRATORY_DISTRESS: "Respiratory distress is a medical emergency",
            RedFlag.SUDDEN_ONSET_HEADACHE: "Sudden severe headache may indicate subarachnoid hemorrhage",
            RedFlag.FOCAL_NEUROLOGIC_DEFICIT: "Focal neurologic deficits suggest stroke - TIME IS BRAIN",
            RedFlag.HEMATEMESIS: "Vomiting blood indicates upper GI bleeding - emergency",
            RedFlag.FEVER_WITH_IMMUNOCOMPROMISE: "Fever in immunocompromised patients is a medical emergency",
            RedFlag.SEPSIS_SIGNS: "Sepsis signs require immediate emergency care",
            RedFlag.SUICIDAL_IDEATION: "Suicidal thoughts - contact crisis line 988 (US) or local equivalent immediately",
            RedFlag.HOMICIDAL_IDEATION: "Homicidal ideation requires immediate psychiatric evaluation",
            RedFlag.FEVER_IN_NEONATE: "Fever in infant <60 days requires immediate emergency evaluation",
            RedFlag.LETHARGY_IN_CHILD: "Lethargy in a child is a medical emergency",
        }
        return [guidance.get(f, "") for f in flags if guidance.get(f)]


# Module-level detector
_detector = RedFlagDetector()


def detect_red_flags(
    text: str,
    age: Optional[int] = None,
    is_pregnant: bool = False
) -> RedFlagDetectionResult:
    """Convenience function to detect red flags."""
    return _detector.detect(text, age, is_pregnant)