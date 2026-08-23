"""Tests for medical safety layer."""

import pytest
import sys
sys.path.insert(0, 'backend')

from app.safety.emergency import (
    EmergencyDetector,
    EmergencyIndicator,
    detect_emergency,
)
from app.safety.red_flags import (
    RedFlagDetector,
    RedFlag,
    detect_red_flags,
)
from app.safety.response_validator import (
    ResponseValidator,
    ValidationSeverity,
    ValidationIssueType,
    validate_response,
)
from app.safety.disclaimer import (
    DisclaimerManager,
    DisclaimerLevel,
    get_disclaimer,
)
from app.safety.medical_safety import (
    MedicalSafetyEngine,
    SafetyDecision,
    RiskLevel,
    evaluate_safety,
)
from app.nlp.symptom_extractor import (
    SymptomExtractor,
    ExtractedSymptom,
    SymptomLocation,
    SeverityLevel,
    OnsetType,
    extract_symptoms,
)
from app.triage.triage_engine import (
    TriageEngine,
    TriageResult,
    UrgencyLevel,
    triage_symptoms,
)


class TestEmergencyDetection:
    """Test emergency detection."""

    def test_chest_pain_emergency(self):
        result = detect_emergency("I have severe chest pain and difficulty breathing")
        assert result.is_emergency
        assert EmergencyIndicator.CHEST_PAIN in result.indicators
        assert EmergencyIndicator.DIFFICULTY_BREATHING in result.indicators

    def test_stroke_symptoms(self):
        result = detect_emergency("My face is drooping and I can't move my arm")
        assert result.is_emergency
        assert EmergencyIndicator.STROKE_SYMPTOMS in result.indicators

    def test_suicidal_intent(self):
        result = detect_emergency("I want to kill myself")
        assert result.is_emergency
        assert EmergencyIndicator.SUICIDAL_INTENT in result.indicators

    def test_severe_allergic_reaction(self):
        result = detect_emergency("My throat is closing up and I'm having an allergic reaction")
        assert result.is_emergency
        assert EmergencyIndicator.SEVERE_ALLERGIC_REACTION in result.indicators

    def test_no_emergency(self):
        result = detect_emergency("I have a mild headache")
        assert not result.is_emergency

    def test_emergency_message_contains_guidance(self):
        result = detect_emergency("I have crushing chest pain")
        assert "URGENT MEDICAL ATTENTION" in result.urgency_message
        assert "emergency services" in result.urgency_message.lower()


class TestRedFlagDetection:
    """Test red flag detection."""

    def test_chest_pain_at_rest(self):
        result = detect_red_flags("I have chest pain at rest")
        assert RedFlag.CHEST_PAIN_AT_REST in result.red_flags
        assert result.risk_level == "critical"

    def test_hemoptysis(self):
        result = detect_red_flags("I'm coughing up blood")
        assert RedFlag.HEMOPTYSIS in result.red_flags
        assert result.risk_level == "critical"

    def test_sudden_onset_headache(self):
        result = detect_red_flags("Sudden severe headache, worst of my life")
        assert RedFlag.SUDDEN_ONSET_HEADACHE in result.red_flags
        assert result.risk_level == "critical"

    def test_focal_neuro_deficit(self):
        result = detect_red_flags("One side of my face is numb and I can't speak clearly")
        assert RedFlag.FOCAL_NEUROLOGIC_DEFICIT in result.red_flags
        assert result.risk_level == "critical"

    def test_suicidal_ideation(self):
        result = detect_red_flags("I don't want to live anymore")
        assert RedFlag.SUICIDAL_IDEATION in result.red_flags
        assert result.risk_level == "critical"

    def test_fever_in_neonate(self):
        result = detect_red_flags("My 2 week old baby has a fever", age=0)
        assert RedFlag.FEVER_IN_NEONATE in result.red_flags
        assert result.risk_level == "critical"

    def test_pregnancy_bleeding(self):
        result = detect_red_flags("I'm pregnant and bleeding", is_pregnant=True)
        assert RedFlag.VAGINAL_BLEEDING_PREGNANCY in result.red_flags

    def test_recommendation_includes_crisis_line(self):
        result = detect_red_flags("I want to hurt myself")
        assert "988" in result.recommendation or "crisis" in result.recommendation.lower()


class TestResponseValidator:
    """Test response validation."""

    def test_diagnostic_certainty_detected(self):
        result = validate_response("You have pneumonia and need antibiotics")
        assert not result.is_valid
        assert any(i.issue_type == ValidationIssueType.DIAGNOSTIC_CERTAINTY for i in result.issues)

    def test_dangerous_medication_advice(self):
        result = validate_response("Take 500mg of amoxicillin three times daily")
        assert not result.is_valid
        assert any(i.issue_type == ValidationIssueType.DANGEROUS_MEDICATION_ADVICE for i in result.issues)

    def test_fake_citation_detected(self):
        citations = [{"id": "real-source#chunk-1", "source": "real-source"}]
        result = validate_response("According to [1], this is true", citations=citations)
        assert not result.is_valid
        assert any(i.issue_type == ValidationIssueType.FAKE_CITATION for i in result.issues)

    def test_missing_disclaimer(self):
        result = validate_response("This is medical advice you should follow")
        assert not result.is_valid
        assert any(i.issue_type == ValidationIssueType.MISSING_DISCLAIMER for i in result.issues)

    def test_valid_response(self):
        result = validate_response(
            "Your symptoms may be associated with a viral infection. "
            "Consider consulting a healthcare professional for proper evaluation. "
            "This is not medical advice."
        )
        assert result.is_valid

    def test_sanitization_removes_dosage(self):
        result = validate_response("Take 500mg of ibuprofen. This is not medical advice.")
        assert not result.is_valid
        assert result.sanitized_response is not None
        assert "500mg" not in result.sanitized_response or "[dosage removed" in result.sanitized_response

    def test_emergency_misinformation_detected(self):
        result = validate_response(
            "This is not an emergency, don't worry about it. "
            "This is not medical advice.",
            emergency_detected=True
        )
        assert not result.is_valid
        assert any(i.issue_type == ValidationIssueType.EMERGENCY_MISINFORMATION for i in result.issues)


class TestDisclaimerManager:
    """Test disclaimer management."""

    def test_general_disclaimer(self):
        disclaimer = get_disclaimer("low")
        assert disclaimer.level == DisclaimerLevel.GENERAL
        assert "not a substitute" in disclaimer.text.lower()

    def test_high_risk_disclaimer(self):
        disclaimer = get_disclaimer("high")
        assert disclaimer.level == DisclaimerLevel.HIGH_RISK
        assert disclaimer.should_display_prominently

    def test_emergency_disclaimer(self):
        disclaimer = get_disclaimer("low", emergency_detected=True)
        assert disclaimer.level == DisclaimerLevel.EMERGENCY
        assert "URGENT MEDICAL ATTENTION" in disclaimer.text
        assert disclaimer.should_display_prominently


class TestMedicalSafetyEngine:
    """Test integrated safety engine."""

    def test_emergency_input_blocked(self):
        engine = MedicalSafetyEngine()
        decision = engine.evaluate_input("I have crushing chest pain and can't breathe")
        
        assert decision.emergency
        assert decision.risk_level == RiskLevel.EMERGENCY
        assert decision.requires_clinician
        assert decision.emergency_result is not None
        assert decision.emergency_result.is_emergency

    def test_high_risk_requires_clinician(self):
        engine = MedicalSafetyEngine()
        decision = engine.evaluate_input("I have chest pain when walking")
        
        assert decision.requires_clinician
        assert decision.risk_level in (RiskLevel.HIGH, RiskLevel.EMERGENCY)

    def test_low_risk_allows(self):
        engine = MedicalSafetyEngine()
        decision = engine.evaluate_input("I have a mild headache")
        
        assert decision.allowed
        assert decision.risk_level == RiskLevel.LOW
        assert not decision.requires_clinician

    def test_response_validation(self):
        engine = MedicalSafetyEngine()
        decision = engine.evaluate_input("I have a headache")
        
        # Generate a problematic response
        response = "You definitely have a brain tumor. Take 100mg of aspirin."
        validation = engine.evaluate_response(response, emergency_detected=False)
        
        assert not validation.is_valid
        assert any(i.issue_type == ValidationIssueType.DIAGNOSTIC_CERTAINTY for i in validation.issues)
        assert any(i.issue_type == ValidationIssueType.DANGEROUS_MEDICATION_ADVICE for i in validation.issues)


class TestSymptomExtractor:
    """Test enhanced symptom extraction."""

    def test_basic_extraction(self):
        symptoms = extract_symptoms("I have a severe headache and fever")
        assert len(symptoms) >= 2
        names = [s.canonical_name for s in symptoms]
        assert "headache" in names
        assert "fever" in names

    def test_negation_detection(self):
        symptoms = extract_symptoms("I don't have chest pain")
        # Should not extract chest pain as active
        names = [s.canonical_name for s in symptoms if not s.negated]
        assert "chest pain" not in names
        assert any(s.canonical_name == "chest pain" and s.negated for s in symptoms)

    def test_negation_with_not(self):
        symptoms = extract_symptoms("I do not have fever")
        names = [s.canonical_name for s in symptoms if not s.negated]
        assert "fever" not in names
        assert any(s.canonical_name == "fever" and s.negated for s in symptoms)

    def test_severity_extraction(self):
        symptoms = extract_symptoms("I have severe chest pain")
        chest_pain = next((s for s in symptoms if s.canonical_name == "chest pain"), None)
        assert chest_pain is not None
        assert chest_pain.severity == SeverityLevel.SEVERE

    def test_duration_extraction(self):
        symptoms = extract_symptoms("I've had this headache for 3 days")
        headache = next((s for s in symptoms if s.canonical_name == "headache"), None)
        assert headache is not None
        assert headache.duration is not None
        assert "3 days" in headache.duration

    def test_onset_extraction(self):
        symptoms = extract_symptoms("Suddenly developed severe headache")
        headache = next((s for s in symptoms if s.canonical_name == "headache"), None)
        assert headache is not None
        assert headache.onset == OnsetType.SUDDEN

    def test_location_assignment(self):
        symptoms = extract_symptoms("My chest hurts")
        chest_pain = next((s for s in symptoms if s.canonical_name == "chest pain"), None)
        assert chest_pain is not None
        assert chest_pain.location == SymptomLocation.CHEST

    def test_canonical_names(self):
        symptoms = extract_symptoms("I have heartburn and acid reflux")
        # Both should map to canonical forms
        names = [s.canonical_name for s in symptoms]
        # heartburn and acid reflux are different canonical names
        assert len(names) >= 1

    def test_explicit_symptoms(self):
        symptoms = extract_symptoms("Some text", explicit_symptoms=["chest pain", "fever"])
        names = [s.canonical_name for s in symptoms]
        assert "chest pain" in names
        assert "fever" in names


class TestTriageEngine:
    """Test enhanced triage engine."""

    def test_emergency_triage(self):
        symptoms = [
            ExtractedSymptom(
                name="chest pain",
                canonical_name="chest pain",
                location=SymptomLocation.CHEST,
                severity=SeverityLevel.SEVERE,
            ),
            ExtractedSymptom(
                name="shortness of breath",
                canonical_name="dyspnea",
                location=SymptomLocation.RESPIRATORY,
                severity=SeverityLevel.SEVERE,
            ),
        ]
        result = triage_symptoms(symptoms, user_text="I have severe chest pain and can't breathe")
        
        assert result.risk_level == "emergency"
        assert result.emergency
        assert result.urgency in ("emergent", "critical")
        assert len(result.emergency_indicators) > 0

    def test_high_risk_triage(self):
        symptoms = [
            ExtractedSymptom(
                name="chest pain",
                canonical_name="chest pain",
                location=SymptomLocation.CHEST,
                severity=SeverityLevel.MODERATE,
            ),
        ]
        result = triage_symptoms(symptoms, user_text="I have moderate pain in my chest")
        
        assert result.risk_level == "high"
        assert result.urgency in ("urgent", "emergent")

    def test_medium_risk_triage(self):
        symptoms = [
            ExtractedSymptom(
                name="fever",
                canonical_name="fever",
                location=SymptomLocation.GENERAL,
                severity=SeverityLevel.MODERATE,
            ),
        ]
        result = triage_symptoms(symptoms)
        
        assert result.risk_level == "medium"
        assert result.urgency == "same_day"

    def test_low_risk_triage(self):
        symptoms = [
            ExtractedSymptom(
                name="mild headache",
                canonical_name="headache",
                location=SymptomLocation.HEAD,
                severity=SeverityLevel.MILD,
            ),
        ]
        result = triage_symptoms(symptoms)
        
        assert result.risk_level == "low"
        assert result.urgency == "routine"

    def test_age_adjustment(self):
        # Neonate should increase risk
        symptoms = [
            ExtractedSymptom(
                name="fever",
                canonical_name="fever",
                location=SymptomLocation.GENERAL,
                severity=SeverityLevel.MODERATE,
            ),
        ]
        result_adult = triage_symptoms(symptoms, age=30)
        result_neonate = triage_symptoms(symptoms, age=0)
        
        assert result_neonate.severity_score >= result_adult.severity_score

    def test_pregnancy_adjustment(self):
        symptoms = [
            ExtractedSymptom(
                name="abdominal pain",
                canonical_name="abdominal pain",
                location=SymptomLocation.ABDOMEN,
                severity=SeverityLevel.MODERATE,
            ),
        ]
        result_normal = triage_symptoms(symptoms)
        result_pregnant = triage_symptoms(symptoms, is_pregnant=True)
        
        assert result_pregnant.severity_score >= result_normal.severity_score

    def test_red_flags_in_triage(self):
        symptoms = [
            ExtractedSymptom(
                name="coughing up blood",
                canonical_name="hemoptysis",
                location=SymptomLocation.RESPIRATORY,
                severity=SeverityLevel.SEVERE,
            ),
        ]
        result = triage_symptoms(symptoms, user_text="I'm coughing up blood")
        
        assert "hemoptysis" in result.red_flags
        assert result.risk_level == "emergency"

    def test_recommended_actions(self):
        symptoms = [
            ExtractedSymptom(
                name="chest pain",
                canonical_name="chest pain",
                location=SymptomLocation.CHEST,
                severity=SeverityLevel.SEVERE,
            ),
        ]
        result = triage_symptoms(symptoms, user_text="I have severe chest pain")
        
        assert len(result.recommended_actions) > 0
        assert any("emergency" in a.lower() for a in result.recommended_actions)

    def test_specialist_suggestions(self):
        symptoms = [
            ExtractedSymptom(
                name="chest pain",
                canonical_name="chest pain",
                location=SymptomLocation.CHEST,
                severity=SeverityLevel.MODERATE,
            ),
        ]
        result = triage_symptoms(symptoms)
        
        assert "Cardiologist" in result.specialist_suggestions

    def test_follow_up_timeframe(self):
        symptoms = [
            ExtractedSymptom(
                name="fever",
                canonical_name="fever",
                location=SymptomLocation.GENERAL,
                severity=SeverityLevel.MODERATE,
            ),
        ]
        result = triage_symptoms(symptoms)
        
        assert result.follow_up_timeframe is not None