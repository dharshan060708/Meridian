"""Structured triage engine for medical urgency assessment."""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime

from ..nlp.symptom_extractor import ExtractedSymptom, SeverityLevel
from ..safety.red_flags import detect_red_flags, RedFlagDetectionResult
from ..safety.emergency import detect_emergency, EmergencyDetectionResult


class UrgencyLevel(str, Enum):
    """Clinical urgency levels."""
    ROUTINE = "routine"           # Can wait for scheduled appointment
    SAME_DAY = "same_day"         # Should be seen today
    URGENT = "urgent"             # Should be seen within 24 hours
    EMERGENT = "emergent"         # Requires emergency department
    CRITICAL = "critical"         # Life-threatening, immediate EMS


class RiskLevel(str, Enum):
    """Risk levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EMERGENCY = "emergency"


@dataclass
class TriageResult:
    """Structured triage result."""
    risk_level: RiskLevel
    severity_score: int  # 1-10
    urgency: UrgencyLevel
    emergency: bool
    reasoning: str
    red_flags: List[str] = field(default_factory=list)
    emergency_indicators: List[str] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)
    specialist_suggestions: List[str] = field(default_factory=list)
    follow_up_timeframe: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


# Symptom severity weights (1-10 scale)
SYMPTOM_SEVERITY_WEIGHTS: Dict[str, Dict[str, Any]] = {
    # Critical symptoms (high base weight)
    "chest pain": {"base_weight": 8, "category": "cardiovascular"},
    "angina": {"base_weight": 8, "category": "cardiovascular"},
    "dyspnea": {"base_weight": 8, "category": "respiratory"},
    "shortness of breath": {"base_weight": 8, "category": "respiratory"},
    "hemoptysis": {"base_weight": 9, "category": "respiratory"},
    "syncope": {"base_weight": 8, "category": "cardiovascular"},
    "seizure": {"base_weight": 8, "category": "neurological"},
    "hematemesis": {"base_weight": 9, "category": "gastrointestinal"},
    "melena": {"base_weight": 8, "category": "gastrointestinal"},
    "hematuria": {"base_weight": 7, "category": "genitourinary"},
    "focal neurologic deficit": {"base_weight": 9, "category": "neurological"},
    "altered mental status": {"base_weight": 9, "category": "neurological"},
    "anaphylaxis": {"base_weight": 10, "category": "allergic"},
    "suicidal ideation": {"base_weight": 10, "category": "psychiatric"},
    
    # High severity
    "severe abdominal pain": {"base_weight": 7, "category": "gastrointestinal"},
    "hematochezia": {"base_weight": 7, "category": "gastrointestinal"},
    "high fever": {"base_weight": 6, "category": "general"},
    "persistent fever": {"base_weight": 5, "category": "general"},
    "severe headache": {"base_weight": 6, "category": "neurological"},
    "thunderclap headache": {"base_weight": 9, "category": "neurological"},
    "vision loss": {"base_weight": 7, "category": "ophthalmological"},
    "weakness": {"base_weight": 6, "category": "neurological"},
    "paralysis": {"base_weight": 9, "category": "neurological"},
    
    # Moderate severity
    "fever": {"base_weight": 4, "category": "general"},
    "abdominal pain": {"base_weight": 4, "category": "gastrointestinal"},
    "vomiting": {"base_weight": 4, "category": "gastrointestinal"},
    "diarrhea": {"base_weight": 3, "category": "gastrointestinal"},
    "cough": {"base_weight": 3, "category": "respiratory"},
    "productive cough": {"base_weight": 4, "category": "respiratory"},
    "wheezing": {"base_weight": 5, "category": "respiratory"},
    "palpitations": {"base_weight": 4, "category": "cardiovascular"},
    "dizziness": {"base_weight": 3, "category": "neurological"},
    "vertigo": {"base_weight": 4, "category": "neurological"},
    "headache": {"base_weight": 3, "category": "neurological"},
    "migraine": {"base_weight": 5, "category": "neurological"},
    "numbness": {"base_weight": 5, "category": "neurological"},
    "tingling": {"base_weight": 4, "category": "neurological"},
    "rash": {"base_weight": 3, "category": "dermatological"},
    "hives": {"base_weight": 4, "category": "allergic"},
    "joint pain": {"base_weight": 3, "category": "musculoskeletal"},
    "back pain": {"base_weight": 3, "category": "musculoskeletal"},
    "fatigue": {"base_weight": 2, "category": "general"},
    "nausea": {"base_weight": 3, "category": "gastrointestinal"},
    "sore throat": {"base_weight": 2, "category": "respiratory"},
    "runny nose": {"base_weight": 1, "category": "respiratory"},
    "nasal congestion": {"base_weight": 1, "category": "respiratory"},
    
    # Lower severity
    "insomnia": {"base_weight": 2, "category": "psychiatric"},
    "anxiety": {"base_weight": 3, "category": "psychiatric"},
    "depression": {"base_weight": 3, "category": "psychiatric"},
    "weight loss": {"base_weight": 4, "category": "general"},
    "weight gain": {"base_weight": 2, "category": "general"},
    "night sweats": {"base_weight": 4, "category": "general"},
    "itching": {"base_weight": 2, "category": "dermatological"},
    "muscle pain": {"base_weight": 2, "category": "musculoskeletal"},
    "stiffness": {"base_weight": 2, "category": "musculoskeletal"},
    "ear pain": {"base_weight": 3, "category": "otological"},
    "hearing loss": {"base_weight": 4, "category": "otological"},
    "tinnitus": {"base_weight": 3, "category": "otological"},
    "eye pain": {"base_weight": 4, "category": "ophthalmological"},
    "blurred vision": {"base_weight": 5, "category": "ophthalmological"},
    "dysuria": {"base_weight": 4, "category": "genitourinary"},
    "frequency": {"base_weight": 3, "category": "genitourinary"},
}


# Severity multipliers based on ExtractedSymptom attributes
SEVERITY_MULTIPLIERS = {
    SeverityLevel.MILD: 0.7,
    SeverityLevel.MODERATE: 1.0,
    SeverityLevel.SEVERE: 1.5,
    SeverityLevel.UNKNOWN: 1.0,
}

ONSET_MULTIPLIERS = {
    "sudden": 1.3,
    "recent": 1.1,
    "gradual": 0.9,
    "chronic": 0.8,
    "intermittent": 0.9,
    "unknown": 1.0,
}

# Age risk factors
AGE_RISK_FACTORS = {
    (0, 2): 1.5,      # Neonates/infants
    (2, 12): 1.1,     # Children
    (12, 18): 1.0,    # Adolescents
    (18, 65): 1.0,    # Adults
    (65, 80): 1.2,    # Older adults
    (80, 150): 1.4,   # Elderly
}


class TriageEngine:
    """Structured triage engine for medical urgency assessment."""
    
    def __init__(self):
        pass
    
    def triage(
        self,
        symptoms: List[ExtractedSymptom],
        age: Optional[int] = None,
        is_pregnant: bool = False,
        known_conditions: Optional[List[str]] = None,
        medications: Optional[List[str]] = None,
        user_text: str = "",
    ) -> TriageResult:
        """
        Perform structured triage assessment.
        
        Args:
            symptoms: List of extracted symptoms with metadata
            age: Patient age in years
            is_pregnant: Whether patient is pregnant
            known_conditions: Known medical conditions
            medications: Current medications
            user_text: Original user text for red flag/emergency detection
            
        Returns:
            TriageResult with risk assessment and recommendations
        """
        # 1. Emergency detection (highest priority)
        emergency_result = detect_emergency(user_text)
        
        # 2. Red flag detection
        red_flag_result = detect_red_flags(user_text, age, is_pregnant)
        
        # 3. Calculate symptom severity score
        severity_score = self._calculate_severity_score(symptoms, age, is_pregnant)
        
        # 4. Determine risk level and urgency
        risk_level, urgency = self._determine_risk_and_urgency(
            severity_score,
            emergency_result,
            red_flag_result,
            age,
            is_pregnant,
        )
        
        # 5. Build reasoning
        reasoning = self._build_reasoning(
            symptoms,
            severity_score,
            emergency_result,
            red_flag_result,
            age,
            is_pregnant,
        )
        
        # 6. Generate recommendations
        recommended_actions = self._generate_recommendations(
            urgency,
            emergency_result,
            red_flag_result,
            symptoms,
        )
        
        # 7. Suggest specialists
        specialist_suggestions = self._suggest_specialists(symptoms)
        
        # 8. Determine follow-up timeframe
        follow_up = self._determine_follow_up(urgency, risk_level)
        
        return TriageResult(
            risk_level=risk_level,
            severity_score=min(severity_score, 10),
            urgency=urgency,
            emergency=emergency_result.is_emergency,
            reasoning=reasoning,
            red_flags=[flag.value for flag in red_flag_result.red_flags],
            emergency_indicators=[ind.value for ind in emergency_result.indicators],
            recommended_actions=recommended_actions,
            specialist_suggestions=specialist_suggestions,
            follow_up_timeframe=follow_up,
            metadata={
                "age": age,
                "is_pregnant": is_pregnant,
                "known_conditions": known_conditions or [],
                "medications": medications or [],
                "symptom_count": len(symptoms),
                "max_symptom_severity": max(
                    (s.severity.value for s in symptoms),
                    default="unknown"
                ),
            },
        )
    
    def _calculate_severity_score(
        self,
        symptoms: List[ExtractedSymptom],
        age: Optional[int],
        is_pregnant: bool,
    ) -> int:
        """Calculate overall severity score (1-10)."""
        # Filter out negated symptoms
        active_symptoms = [s for s in symptoms if not s.negated]
        if not active_symptoms:
            return 1
        
        total_weight = 0.0
        count = 0
        
        for symptom in active_symptoms:
            # Get base weight for canonical symptom name
            weight_info = SYMPTOM_SEVERITY_WEIGHTS.get(symptom.canonical_name, {})
            base_weight = weight_info.get("base_weight", 3)
            
            # Apply severity multiplier
            severity_mult = SEVERITY_MULTIPLIERS.get(symptom.severity, 1.0)
            
            # Apply onset multiplier
            onset_mult = ONSET_MULTIPLIERS.get(symptom.onset.value, 1.0)
            
            # Calculate weighted score for this symptom
            symptom_score = base_weight * severity_mult * onset_mult
            total_weight += symptom_score
            count += 1
        
        # Average score
        avg_score = total_weight / count if count > 0 else 1
        
        # Apply age risk factor
        age_factor = 1.0
        if age is not None:
            for (min_age, max_age), factor in AGE_RISK_FACTORS.items():
                if min_age <= age < max_age:
                    age_factor = factor
                    break
        
        # Apply pregnancy factor
        pregnancy_factor = 1.2 if is_pregnant else 1.0
        
        final_score = avg_score * age_factor * pregnancy_factor
        
        return int(round(min(max(final_score, 1), 10)))
    
    def _determine_risk_and_urgency(
        self,
        severity_score: int,
        emergency_result: EmergencyDetectionResult,
        red_flag_result: RedFlagDetectionResult,
        age: Optional[int],
        is_pregnant: bool,
    ) -> tuple[RiskLevel, UrgencyLevel]:
        """Determine risk level and urgency from all factors."""
        
        # Emergency detected = immediate emergency
        if emergency_result.is_emergency:
            return RiskLevel.EMERGENCY, UrgencyLevel.CRITICAL
        
        # Critical red flags
        if red_flag_result.risk_level == "critical":
            return RiskLevel.EMERGENCY, UrgencyLevel.EMERGENT
        
        # High red flags
        if red_flag_result.risk_level == "high":
            return RiskLevel.HIGH, UrgencyLevel.URGENT
        
        # Score-based determination
        if severity_score >= 8:
            return RiskLevel.HIGH, UrgencyLevel.EMERGENT
        elif severity_score >= 6:
            return RiskLevel.HIGH, UrgencyLevel.URGENT
        elif severity_score >= 4:
            return RiskLevel.MEDIUM, UrgencyLevel.SAME_DAY
        elif severity_score >= 2:
            return RiskLevel.LOW, UrgencyLevel.ROUTINE
        else:
            return RiskLevel.LOW, UrgencyLevel.ROUTINE
    
    def _build_reasoning(
        self,
        symptoms: List[ExtractedSymptom],
        severity_score: int,
        emergency_result: EmergencyDetectionResult,
        red_flag_result: RedFlagDetectionResult,
        age: Optional[int],
        is_pregnant: bool,
    ) -> str:
        """Build human-readable reasoning for triage decision."""
        parts = []
        
        if symptoms:
            symptom_names = [s.canonical_name for s in symptoms]
            parts.append(f"Identified symptoms: {', '.join(symptom_names)}.")
        
        if emergency_result.is_emergency:
            parts.append(
                f"EMERGENCY INDICATORS DETECTED: {', '.join(i.value.replace('_', ' ') for i in emergency_result.indicators)}. "
                f"This requires immediate emergency medical attention."
            )
        
        if red_flag_result.red_flags:
            parts.append(
                f"RED FLAGS: {', '.join(f.value.replace('_', ' ') for f in red_flag_result.red_flags)}. "
                f"Risk level: {red_flag_result.risk_level.upper()}."
            )
        
        parts.append(
            f"Calculated severity score: {severity_score}/10 based on symptom severity, "
            f"onset, and patient factors."
        )
        
        if age is not None:
            parts.append(f"Patient age: {age} years (age-adjusted risk applied).")
        
        if is_pregnant:
            parts.append("Patient is pregnant (increased clinical vigilance recommended).")
        
        return " ".join(parts)
    
    def _generate_recommendations(
        self,
        urgency: UrgencyLevel,
        emergency_result: EmergencyDetectionResult,
        red_flag_result: RedFlagDetectionResult,
        symptoms: List[ExtractedSymptom],
    ) -> List[str]:
        """Generate actionable recommendations based on triage result."""
        recommendations = []
        
        if emergency_result.is_emergency:
            recommendations.append(
                "🚨 CALL EMERGENCY SERVICES (911 in US, 112 in Europe, 999 in UK) OR GO TO NEAREST EMERGENCY DEPARTMENT IMMEDIATELY."
            )
            recommendations.append("Do not drive yourself. Do not wait for symptoms to improve.")
            return recommendations
        
        urgency_actions = {
            UrgencyLevel.CRITICAL: [
                "🚨 SEEK EMERGENCY MEDICAL CARE IMMEDIATELY.",
                "Call emergency services or go to the nearest emergency department.",
            ],
            UrgencyLevel.EMERGENT: [
                "⚠️ GO TO EMERGENCY DEPARTMENT OR URGENT CARE NOW.",
                "Do not delay seeking care.",
            ],
            UrgencyLevel.URGENT: [
                "⚠️ SEEK MEDICAL ATTENTION TODAY.",
                "Contact your healthcare provider for same-day appointment or visit urgent care.",
            ],
            UrgencyLevel.SAME_DAY: [
                "📅 SCHEDULE APPOINTMENT TODAY.",
                "Contact your primary care provider or visit a walk-in clinic.",
            ],
            UrgencyLevel.ROUTINE: [
                "📋 SCHEDULE ROUTINE APPOINTMENT.",
                "Contact your healthcare provider within the next few days.",
                "Monitor symptoms and seek care sooner if they worsen.",
            ],
        }
        
        recommendations.extend(urgency_actions.get(urgency, []))
        
        # Add red flag specific recommendations
        if red_flag_result.red_flags:
            recommendations.append(
                f"Specific concerns detected: {', '.join(f.value.replace('_', ' ') for f in red_flag_result.red_flags)}."
            )
        
        # Add general self-care if not emergency
        if urgency in (UrgencyLevel.ROUTINE, UrgencyLevel.SAME_DAY):
            recommendations.append(
                "In the meantime: rest, stay hydrated, avoid known triggers, and track symptom changes."
            )
        
        recommendations.append(
            "This assessment is for informational purposes only and does not replace professional medical evaluation."
        )
        
        return recommendations
    
    def _suggest_specialists(self, symptoms: List[ExtractedSymptom]) -> List[str]:
        """Suggest relevant specialists based on symptoms."""
        specialists = set()
        
        specialist_map = {
            "cardiovascular": "Cardiologist",
            "respiratory": "Pulmonologist",
            "neurological": "Neurologist",
            "gastrointestinal": "Gastroenterologist",
            "dermatological": "Dermatologist",
            "musculoskeletal": "Orthopedist",
            "psychiatric": "Psychiatrist",
            "genitourinary": "Urologist",
            "ophthalmological": "Ophthalmologist",
            "otological": "ENT Specialist",
            "endocrine": "Endocrinologist",
            "allergic": "Allergist",
        }
        
        for symptom in symptoms:
            weight_info = SYMPTOM_SEVERITY_WEIGHTS.get(symptom.canonical_name, {})
            category = weight_info.get("category")
            if category and category in specialist_map:
                specialists.add(specialist_map[category])
        
        # Always include General Physician as fallback
        if not specialists:
            specialists.add("General Physician")
        
        return sorted(specialists)
    
    def _determine_follow_up(self, urgency: UrgencyLevel, risk_level: RiskLevel) -> Optional[str]:
        """Determine recommended follow-up timeframe."""
        follow_up_map = {
            UrgencyLevel.CRITICAL: "Immediate - call emergency services",
            UrgencyLevel.EMERGENT: "Immediate - emergency department",
            UrgencyLevel.URGENT: "Within 24 hours",
            UrgencyLevel.SAME_DAY: "Today",
            UrgencyLevel.ROUTINE: "Within 1-2 weeks",
        }
        return follow_up_map.get(urgency)


def triage_symptoms(
    symptoms: List[ExtractedSymptom],
    age: Optional[int] = None,
    is_pregnant: bool = False,
    known_conditions: Optional[List[str]] = None,
    medications: Optional[List[str]] = None,
    user_text: str = "",
) -> TriageResult:
    """Convenience function for triage."""
    engine = TriageEngine()
    return engine.triage(symptoms, age, is_pregnant, known_conditions, medications, user_text)