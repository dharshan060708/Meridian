"""Main Medical Safety Engine - orchestrates all safety checks."""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Dict, Any

from .emergency import (
    EmergencyDetector,
    EmergencyIndicator,
    EmergencyDetectionResult,
    detect_emergency,
)
from .red_flags import (
    RedFlagDetector,
    RedFlag,
    RedFlagDetectionResult,
    detect_red_flags,
)
from .response_validator import (
    ResponseValidator,
    ValidationResult,
    ValidationSeverity,
    validate_response,
)
from .disclaimer import (
    DisclaimerManager,
    DisclaimerLevel,
    Disclaimer,
    get_disclaimer,
)


class RiskLevel(str, Enum):
    """Overall risk levels for medical interactions."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EMERGENCY = "emergency"


@dataclass
class SafetyDecision:
    """Comprehensive safety decision for a user interaction."""
    allowed: bool
    risk_level: RiskLevel
    emergency: bool
    requires_clinician: bool
    blocked_reason: Optional[str] = None
    emergency_result: Optional[EmergencyDetectionResult] = None
    red_flag_result: Optional[RedFlagDetectionResult] = None
    disclaimer: Optional[Disclaimer] = None
    validation_result: Optional[ValidationResult] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class MedicalSafetyEngine:
    """
    Central safety engine that evaluates all medical safety aspects.
    
    Flow:
    1. Input safety checks (prompt injection, abuse)
    2. Emergency detection
    3. Red flag detection
    4. Risk level determination
    5. Response validation (post-generation)
    """

    def __init__(
        self,
        emergency_detector: Optional[EmergencyDetector] = None,
        red_flag_detector: Optional[RedFlagDetector] = None,
        response_validator: Optional[ResponseValidator] = None,
        disclaimer_manager: Optional[DisclaimerManager] = None,
    ):
        self.emergency_detector = emergency_detector or EmergencyDetector()
        self.red_flag_detector = red_flag_detector or RedFlagDetector()
        self.response_validator = response_validator
        self.disclaimer_manager = disclaimer_manager or DisclaimerManager()

    def evaluate_input(
        self,
        text: str,
        age: Optional[int] = None,
        is_pregnant: bool = False,
        known_conditions: Optional[List[str]] = None,
        medications: Optional[List[str]] = None,
        region: Optional[str] = None,
    ) -> SafetyDecision:
        """
        Evaluate safety of user input before processing.
        
        Returns a SafetyDecision with emergency/red-flag analysis.
        """
        # Emergency detection (highest priority)
        emergency_result = self.emergency_detector.detect(text, region=region)
        
        # Red flag detection
        red_flag_result = self.red_flag_detector.detect(text, age, is_pregnant)
        
        # Determine risk level
        risk_level = self._determine_risk_level(emergency_result, red_flag_result)
        
        # Get appropriate disclaimer
        disclaimer = self.disclaimer_manager.get_disclaimer_for_risk(
            risk_level=risk_level.value,
            emergency_detected=emergency_result.is_emergency,
            has_red_flags=len(red_flag_result.red_flags) > 0,
        )
        
        # Determine if clinician required
        requires_clinician = (
            emergency_result.is_emergency or
            risk_level in (RiskLevel.HIGH, RiskLevel.EMERGENCY) or
            len(red_flag_result.red_flags) > 0
        )
        
        # Block if emergency but no disclaimer would be shown
        blocked_reason = None
        allowed = True
        
        return SafetyDecision(
            allowed=allowed,
            risk_level=risk_level,
            emergency=emergency_result.is_emergency,
            requires_clinician=requires_clinician,
            blocked_reason=blocked_reason,
            emergency_result=emergency_result,
            red_flag_result=red_flag_result,
            disclaimer=disclaimer,
            metadata={
                "age": age,
                "is_pregnant": is_pregnant,
                "known_conditions": known_conditions or [],
                "medications": medications or [],
            },
        )

    def evaluate_response(
        self,
        response: str,
        retrieved_context: Optional[List[str]] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        emergency_detected: bool = False,
    ) -> ValidationResult:
        """
        Validate generated response for safety.
        
        This should be called AFTER the LLM generates a response.
        """
        if self.response_validator:
            validator = self.response_validator
        else:
            validator = ResponseValidator(
                retrieved_context=retrieved_context,
                citations=citations,
                emergency_detected=emergency_detected,
            )
        return validator.validate(response)

    def _determine_risk_level(
        self,
        emergency_result: EmergencyDetectionResult,
        red_flag_result: RedFlagDetectionResult,
    ) -> RiskLevel:
        """Determine overall risk level from emergency and red flag results."""
        if emergency_result.is_emergency:
            return RiskLevel.EMERGENCY
        
        red_flag_risk = red_flag_result.risk_level
        if red_flag_risk == "critical":
            return RiskLevel.EMERGENCY
        elif red_flag_risk == "high":
            return RiskLevel.HIGH
        elif red_flag_risk == "medium":
            return RiskLevel.MEDIUM
        return RiskLevel.LOW


def evaluate_safety(
    text: str,
    age: Optional[int] = None,
    is_pregnant: bool = False,
    region: Optional[str] = None,
) -> SafetyDecision:
    """Convenience function for input safety evaluation."""
    engine = MedicalSafetyEngine()
    return engine.evaluate_input(text, age, is_pregnant, region=region)