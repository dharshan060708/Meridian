"""Medical disclaimer management for different risk levels."""
from dataclasses import dataclass
from enum import Enum


class DisclaimerLevel(str, Enum):
    """Disclaimer intensity levels."""
    GENERAL = "general"
    HIGH_RISK = "high_risk"
    EMERGENCY = "emergency"


@dataclass
class Disclaimer:
    """A medical disclaimer with metadata."""
    level: DisclaimerLevel
    text: str
    short_text: str
    should_display_prominently: bool = False


# Disclaimer texts for different levels
DISCLAIMERS = {
    DisclaimerLevel.GENERAL: Disclaimer(
        level=DisclaimerLevel.GENERAL,
        text=(
            "**Medical Disclaimer:** This AI assistant provides general health information "
            "for educational purposes only. It is not a substitute for professional medical "
            "advice, diagnosis, or treatment. Always seek the advice of a qualified healthcare "
            "provider with any questions you may have regarding a medical condition. "
            "Never disregard professional medical advice or delay in seeking it because of "
            "something you have read here."
        ),
        short_text=(
            "This assistant provides general health information and does not replace "
            "professional medical advice."
        ),
        should_display_prominently=False,
    ),
    DisclaimerLevel.HIGH_RISK: Disclaimer(
        level=DisclaimerLevel.HIGH_RISK,
        text=(
            "**⚠️ Important Medical Notice:** Based on your symptoms, prompt medical evaluation "
            "may be appropriate. This AI provides general health information only and cannot "
            "diagnose conditions or replace professional medical assessment. Please consult a "
            "healthcare professional for proper evaluation and care."
        ),
        short_text=(
            "Your symptoms may require prompt medical evaluation. This is not a substitute "
            "for professional medical advice."
        ),
        should_display_prominently=True,
    ),
    DisclaimerLevel.EMERGENCY: Disclaimer(
        level=DisclaimerLevel.EMERGENCY,
        text=(
            "**🚨 URGENT MEDICAL ATTENTION REQUIRED**\n\n"
            "Your symptoms may indicate a serious medical emergency. Please seek immediate "
            "professional medical care or contact your local emergency services (911 in the US, "
            "112 in Europe, 999 in the UK, or your local emergency number).\n\n"
            "**Do not rely on this chatbot for emergency treatment.** This AI provides general "
            "health information only and cannot diagnose conditions or provide emergency care."
        ),
        short_text=(
            "This may be an emergency. Seek immediate professional medical care. "
            "Do not rely on this chatbot for emergency treatment."
        ),
        should_display_prominently=True,
    ),
}


class DisclaimerManager:
    """Manages medical disclaimers based on risk level and context."""

    def __init__(self):
        pass

    def get_disclaimer(self, level: DisclaimerLevel) -> Disclaimer:
        """Get disclaimer for a specific level."""
        return DISCLAIMERS.get(level, DISCLAIMERS[DisclaimerLevel.GENERAL])

    def get_disclaimer_for_risk(
        self,
        risk_level: str,
        emergency_detected: bool = False,
        has_red_flags: bool = False,
    ) -> Disclaimer:
        """Determine appropriate disclaimer based on risk factors."""
        if emergency_detected:
            return self.get_disclaimer(DisclaimerLevel.EMERGENCY)
        if risk_level == "high" or has_red_flags:
            return self.get_disclaimer(DisclaimerLevel.HIGH_RISK)
        return self.get_disclaimer(DisclaimerLevel.GENERAL)

    def format_for_chat(self, disclaimer: Disclaimer) -> str:
        """Format disclaimer for chat display."""
        return disclaimer.text

    def format_for_ui(self, disclaimer: Disclaimer) -> dict:
        """Format disclaimer for UI components."""
        return {
            "level": disclaimer.level.value,
            "text": disclaimer.text,
            "short_text": disclaimer.short_text,
            "prominent": disclaimer.should_display_prominently,
        }


# Module-level manager
_manager = DisclaimerManager()


def get_disclaimer(
    risk_level: str = "low",
    emergency_detected: bool = False,
    has_red_flags: bool = False,
) -> Disclaimer:
    """Convenience function to get appropriate disclaimer."""
    return _manager.get_disclaimer_for_risk(risk_level, emergency_detected, has_red_flags)