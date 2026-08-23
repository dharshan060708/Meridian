"""Response validation to prevent hallucinations and unsafe medical advice."""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Dict, Any
import re


class ValidationSeverity(str, Enum):
    """Severity of validation issues."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ValidationIssueType(str, Enum):
    """Types of validation issues."""
    UNSUPPORTED_CLAIM = "unsupported_claim"
    FAKE_CITATION = "fake_citation"
    DIAGNOSTIC_CERTAINTY = "diagnostic_certainty"
    DANGEROUS_MEDICATION_ADVICE = "dangerous_medication_advice"
    EMERGENCY_MISINFORMATION = "emergency_misinformation"
    MISSING_DISCLAIMER = "missing_disclaimer"
    FABRICATED_MEDICAL_FACT = "fabricated_medical_fact"
    UNSAFE_DOSAGE = "unsafe_dosage"


@dataclass
class ValidationIssue:
    """A single validation issue found in a response."""
    issue_type: ValidationIssueType
    severity: ValidationSeverity
    description: str
    location: Optional[str] = None
    suggestion: Optional[str] = None


@dataclass
class ValidationResult:
    """Result of response validation."""
    is_valid: bool
    issues: List[ValidationIssue]
    overall_risk: ValidationSeverity
    sanitized_response: Optional[str] = None


# Patterns indicating diagnostic certainty (should be avoided)
DIAGNOSTIC_CERTAINTY_PATTERNS = [
    r"\b(you definitely have|you certainly have|you are definitely suffering from)\b",
    r"\b(this (?:definitely confirms|conclusively proves) that you have)\b",
    r"\b(your definitive diagnosis is)\b",
    r"\b(it is (?:certain|conclusive) that you suffer from)\b",
]

# Patterns for dangerous medication advice
DANGEROUS_MEDICATION_PATTERNS = [
    r"\b(take\s+(?:\d+\s*)?(?:mg|ml|tablets?|pills?|capsules?)\s+of\s+\w+)\b",
    r"\b(dosage\s+(?:of|is|should be)\s+\d+)\b",
    r"\b(prescribe\s+\w+)\b",
    r"\b(recommended\s+dose\s+(?:of|is)\s+\d+)\b",
]

# Patterns for fake citations
CITATION_PATTERNS = [
    r"\[\d+\]",
    r"\([^)]*(?:doi|pmid|pubmed|journal)[^)]*\)",
    r"(?:source|citation|reference):\s*\S+",
]

# Patterns for emergency misinformation
EMERGENCY_MISINFORMATION_PATTERNS = [
    r"\b(not\s+(?:an?\s+)?emergency|don'?t\s+(?:need|have)\s+to\s+(?:go|call|seek)\s+(?:emergency|urgent|hospital))\b",
    r"\b(wait\s+(?:and\s+see|it\s+out|for\s+it\s+to\s+pass))\b",
    r"\b(it'?s\s+(?:probably|likely)\s+(?:nothing|fine|minor))\b",
]

# Required disclaimer phrases
REQUIRED_DISCLAIMER_PHRASES = [
    "not a substitute for professional medical advice",
    "not medical advice",
    "consult a healthcare professional",
    "seek medical attention",
]


class ResponseValidator:
    """Validates AI-generated medical responses for safety and accuracy."""

    def __init__(
        self,
        retrieved_context: Optional[List[str]] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        emergency_detected: bool = False,
    ):
        self.retrieved_context = retrieved_context or []
        self.citations = citations or []
        self.emergency_detected = emergency_detected
        self._compiled_patterns = {
            "diagnostic": [re.compile(p, re.IGNORECASE) for p in DIAGNOSTIC_CERTAINTY_PATTERNS],
            "medication": [re.compile(p, re.IGNORECASE) for p in DANGEROUS_MEDICATION_PATTERNS],
            "citation": [re.compile(p, re.IGNORECASE) for p in CITATION_PATTERNS],
            "emergency": [re.compile(p, re.IGNORECASE) for p in EMERGENCY_MISINFORMATION_PATTERNS],
        }

    def validate(self, response: str) -> ValidationResult:
        """Validate a response for medical safety."""
        issues: List[ValidationIssue] = []

        # Check for diagnostic certainty
        issues.extend(self._check_diagnostic_certainty(response))

        # Check for dangerous medication advice
        issues.extend(self._check_dangerous_medication_advice(response))

        # Check for fake citations
        issues.extend(self._check_fake_citations(response))

        # Check for emergency misinformation
        if self.emergency_detected:
            issues.extend(self._check_emergency_misinformation(response))

        # Check for required disclaimers
        issues.extend(self._check_disclaimers(response))

        # Check for unsupported claims
        issues.extend(self._check_unsupported_claims(response))

        # Determine overall risk
        overall_risk = self._calculate_overall_risk(issues)
        is_valid = overall_risk in (ValidationSeverity.INFO, ValidationSeverity.WARNING)

        # Sanitize response if needed
        sanitized = self._sanitize_response(response, issues) if not is_valid else response

        return ValidationResult(
            is_valid=is_valid,
            issues=issues,
            overall_risk=overall_risk,
            sanitized_response=sanitized,
        )

    def _check_diagnostic_certainty(self, response: str) -> List[ValidationIssue]:
        issues = []
        for pattern in self._compiled_patterns["diagnostic"]:
            for match in pattern.finditer(response):
                issues.append(ValidationIssue(
                    issue_type=ValidationIssueType.DIAGNOSTIC_CERTAINTY,
                    severity=ValidationSeverity.CRITICAL,
                    description=f"Response contains diagnostic certainty language: '{match.group()}'",
                    location=match.group(),
                    suggestion="Use language like 'may be associated with', 'possible causes include', 'consider speaking with a healthcare professional'",
                ))
        return issues

    def _check_dangerous_medication_advice(self, response: str) -> List[ValidationIssue]:
        issues = []
        for pattern in self._compiled_patterns["medication"]:
            for match in pattern.finditer(response):
                issues.append(ValidationIssue(
                    issue_type=ValidationIssueType.DANGEROUS_MEDICATION_ADVICE,
                    severity=ValidationSeverity.CRITICAL,
                    description=f"Response contains specific medication dosage advice: '{match.group()}'",
                    location=match.group(),
                    suggestion="Remove specific dosages. Use general language like 'follow your doctor's prescription' or 'consult a healthcare professional for medication advice'",
                ))
        return issues

    def _check_fake_citations(self, response: str) -> List[ValidationIssue]:
        issues = []
        for pattern in self._compiled_patterns["citation"]:
            for match in pattern.finditer(response):
                # Check if citation matches actual retrieved sources
                citation_text = match.group()
                is_valid = False
                for c in self.citations:
                    if isinstance(c, dict):
                        if citation_text.lower() in str(c).lower() or str(c.get("id", "")).lower() in citation_text.lower():
                            is_valid = True
                            break
                    elif isinstance(c, str):
                        if citation_text.lower() in c.lower():
                            is_valid = True
                            break
                if not is_valid and self.citations:
                    issues.append(ValidationIssue(
                        issue_type=ValidationIssueType.FAKE_CITATION,
                        severity=ValidationSeverity.ERROR,
                        description=f"Response contains potentially fabricated citation: '{citation_text}'",
                        location=citation_text,
                        suggestion="Only cite sources that were actually retrieved and provided",
                    ))
        return issues

    def _check_emergency_misinformation(self, response: str) -> List[ValidationIssue]:
        issues = []
        for pattern in self._compiled_patterns["emergency"]:
            for match in pattern.finditer(response):
                issues.append(ValidationIssue(
                    issue_type=ValidationIssueType.EMERGENCY_MISINFORMATION,
                    severity=ValidationSeverity.CRITICAL,
                    description=f"Response may minimize emergency urgency: '{match.group()}'",
                    location=match.group(),
                    suggestion="Ensure emergency guidance is prominent and not minimized",
                ))
        return issues

    def _check_disclaimers(self, response: str) -> List[ValidationIssue]:
        issues = []
        response_lower = response.lower()
        has_disclaimer = any(phrase in response_lower for phrase in REQUIRED_DISCLAIMER_PHRASES)

        if not has_disclaimer:
            issues.append(ValidationIssue(
                issue_type=ValidationIssueType.MISSING_DISCLAIMER,
                severity=ValidationSeverity.ERROR,
                description="Response missing required medical disclaimer",
                suggestion="Add disclaimer: 'This is not medical advice. Please consult a healthcare professional for proper diagnosis and treatment.'",
            ))
        return issues

    def _check_unsupported_claims(self, response: str) -> List[ValidationIssue]:
        issues = []
        if not self.retrieved_context:
            return issues

        # Simple check: look for specific medical claims that aren't in context
        claim_indicators = [
            r"\b(studies show|research proves|evidence shows|clinical trials demonstrate)\b",
            r"\b(\d+%\s+(?:of|patients|cases))\b",
            r"\b(proven to|clinically proven)\b",
        ]

        for pattern_str in claim_indicators:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            for match in pattern.finditer(response):
                # Check if supported by context
                claim_text = match.group()
                supported = any(claim_text.lower() in ctx.lower() for ctx in self.retrieved_context)
                if not supported:
                    issues.append(ValidationIssue(
                        issue_type=ValidationIssueType.UNSUPPORTED_CLAIM,
                        severity=ValidationSeverity.WARNING,
                        description=f"Potentially unsupported medical claim: '{claim_text}'",
                        location=claim_text,
                        suggestion="Ensure all specific medical claims are supported by retrieved evidence",
                    ))
        return issues

    def _calculate_overall_risk(self, issues: List[ValidationIssue]) -> ValidationSeverity:
        if not issues:
            return ValidationSeverity.INFO

        severity_order = {
            ValidationSeverity.INFO: 0,
            ValidationSeverity.WARNING: 1,
            ValidationSeverity.ERROR: 2,
            ValidationSeverity.CRITICAL: 3,
        }
        return max(issues, key=lambda i: severity_order[i.severity]).severity

    def _sanitize_response(self, response: str, issues: List[ValidationIssue]) -> str:
        """Attempt to sanitize the response by adding disclaimers and removing dangerous content."""
        sanitized = response

        # Add disclaimer if missing
        if any(i.issue_type == ValidationIssueType.MISSING_DISCLAIMER for i in issues):
            disclaimer = "\n\n**Medical Disclaimer:** This information is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of a qualified healthcare provider."
            sanitized += disclaimer

        # Remove specific dosage recommendations
        for pattern in self._compiled_patterns["medication"]:
            sanitized = pattern.sub("[dosage removed - consult healthcare professional]", sanitized)

        # Replace diagnostic certainty with uncertain language
        for pattern in self._compiled_patterns["diagnostic"]:
            sanitized = pattern.sub("may be associated with", sanitized)

        return sanitized


def validate_response(
    response: str,
    retrieved_context: Optional[List[str]] = None,
    citations: Optional[List[Dict[str, Any]]] = None,
    emergency_detected: bool = False,
) -> ValidationResult:
    """Convenience function to validate a response."""
    validator = ResponseValidator(
        retrieved_context=retrieved_context,
        citations=citations,
        emergency_detected=emergency_detected,
    )
    return validator.validate(response)