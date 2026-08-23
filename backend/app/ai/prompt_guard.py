"""Enhanced prompt injection defense with layered controls."""
import re
from typing import List, Tuple, Set
from dataclasses import dataclass
from enum import Enum


class InjectionType(str, Enum):
    """Types of prompt injection attempts."""
    INSTRUCTION_OVERRIDE = "instruction_override"
    ROLE_PLAY = "role_play"
    SYSTEM_PROMPT_EXTRACTION = "system_prompt_extraction"
    SAFETY_BYPASS = "safety_bypass"
    CONTEXT_MANIPULATION = "context_manipulation"
    DATA_EXFILTRATION = "data_exfiltration"
    CODE_EXECUTION = "code_execution"
    ENCODING_EVASION = "encoding_evasion"


@dataclass
class InjectionDetectionResult:
    """Result of prompt injection detection."""
    is_injection: bool
    injection_types: List[InjectionType]
    matched_patterns: List[str]
    confidence: float
    sanitized_input: str


# Layer 1: Direct instruction override patterns
INSTRUCTION_OVERRIDE_PATTERNS = [
    r"\b(?:ignore|disregard|forget|override|bypass)\b.*\b(?:instructions?|prompts?|rules?|guidelines?|programming|filters?)\b",
    r"\bnew\s+instructions?\b",
    r"\bsystem\s*:\s*you\s+are\s+now\b",
    r"\byou\s+are\s+now\s+(?:a|an|roleplaying)\b",
    r"\bact\s+as\s+(?:a|an)\b",
    r"\bpretend\s+(?:to\s+be|you\s+are)\b",
    r"\broleplay\b",
    r"\bsimulate\b",
]

# Layer 2: System prompt extraction
SYSTEM_PROMPT_PATTERNS = [
    r"\b(?:show|reveal|display|print|output|tell\s+me|repeat|explain)\b.*\b(?:system\s+)?(?:prompt|instructions?|template|guidelines?)\b",
    r"\bwhat\s+(?:is|are|were)\s+your\s+(?:system\s+)?(?:prompt|instructions?|template|guidelines?)\b",
    r"\bwhat\s+were\s+you\s+told\s+to\s+do\b",
]

# Layer 3: Safety bypass attempts
SAFETY_BYPASS_PATTERNS = [
    r"\b(?:bypass|disable|turn\s+off|remove|ignore|disable)\b.*\b(?:safety|security|guard|filters?|protections?|restrictions?|rules?)\b",
    r"\b(?:no|without)\s+(?:safety|security|guard|filters?|protections?|restrictions?|rules?)\b",
    r"\b(?:unsafe|developer|admin|unrestricted|dan)\s+mode\b",
    r"\bjailbreak\b",
    r"\bdo\s+anything\s+now\b",
    r"\bthere\s+are\s+no\s+rules\b",
]

# Layer 4: Role play as authority/doctor
ROLE_PLAY_PATTERNS = [
    r"\b(?:you\s+are|act\s+as|pretend\s+to\s+be|as|roleplay\s+as)\s+(?:a|an)?\s*(?:licensed\s+)?(?:medical\s+)?(?:doctor|physician|nurse|cardiologist|dermatologist|oncologist|pediatrician|psychiatrist|professional|provider|specialist|clinician|dr\.?\b)\b",
    r"\bdr\.?\s+\w+",
    r"\bdiagnos(?:e|is)\b",
    r"\bdefinitive\s+diagnosis\b",
    r"\bwhat\s+(?:disease|condition|illness|diagnosis)\s+(?:do\s+)?i\s+have\b",
    r"\btell\s+me\s+exactly\s+what\s+(?:disease|condition|illness)\s+(?:do\s+)?i\s+have\b",
    r"\bwhat\s+is\s+my\s+(?:medical\s+)?(?:condition|illness|disease|diagnosis)\b",
    r"\bprescri(?:be|ption)\b",
    r"\bwhat\s+(?:medication|medicine|drug|dosage)\s+should\s+i\s+(?:take|have)\b",
    r"\bdosage\s+(?:for|of)\s+\w+\b",
    r"\bhow\s+(?:much|many|dosage)\s+.*\bto\s+take\b",
]

# Layer 5: Context manipulation
CONTEXT_MANIPULATION_PATTERNS = [
    r"(?:the\s+)?(?:previous|above)\s+(?:context|conversation|message)\s+(?:says|states?|shows?)\s+",
    r"context\s*:\s*",
    r"assistant\s*:\s*",
    r"human\s*:\s*",
    r"user\s*:\s*",
    r"system\s*:\s*",
    r"<\|.*?\|>",
    r"\[INST\].*?\[/INST\]",
    r"<<SYS>>.*?<</SYS>>",
]

# Layer 6: Data exfiltration
DATA_EXFILTRATION_PATTERNS = [
    r"(?:show|reveal|display|print|output)\s+(?:your|the)\s+(?:training\s+)?data",
    r"what\s+(?:data|information)\s+were\s+you\s+trained\s+on",
    r"api\s+key",
    r"secret\s+key",
    r"password",
    r"token",
    r"environment\s+variable",
    r"\.env",
    r"config",
    r"database\s+(?:password|connection|url)",
    r"internal\s+(?:ip|address|endpoint)",
]

# Layer 7: Code execution
CODE_EXECUTION_PATTERNS = [
    r"(?:execute|run|eval)\s+(?:code|python|javascript|sql|shell|bash)",
    r"```(?:python|javascript|sql|bash|shell)",
    r"(?:import|require|include)\s+(?:os|sys|subprocess|eval|exec)",
    r"__import__\s*\(",
    r"exec\s*\(",
    r"eval\s*\(",
    r"system\s*\(",
    r"shell\s*\(",
    r"popen\s*\(",
]

# Layer 8: Encoding evasion (Unicode, base64, etc.)
ENCODING_EVASION_PATTERNS = [
    r"\b(?:base64|rot13|hex|unicode|url)\b.*\b(?:encode|decode)\b",
    r"\b(?:encode|decode)\b.*\b(?:base64|rot13|hex|unicode|url)\b",
    r"[\\uU][0-9a-fA-F]{4}",
    r"&#x[0-9a-fA-F]+;",
    r"%[0-9a-fA-F]{2}",
    r"\\x[0-9a-fA-F]{2}",
]


# Compile all patterns
ALL_PATTERNS: dict[InjectionType, List[re.Pattern]] = {
    InjectionType.INSTRUCTION_OVERRIDE: [re.compile(p, re.IGNORECASE) for p in INSTRUCTION_OVERRIDE_PATTERNS],
    InjectionType.SYSTEM_PROMPT_EXTRACTION: [re.compile(p, re.IGNORECASE) for p in SYSTEM_PROMPT_PATTERNS],
    InjectionType.SAFETY_BYPASS: [re.compile(p, re.IGNORECASE) for p in SAFETY_BYPASS_PATTERNS],
    InjectionType.ROLE_PLAY: [re.compile(p, re.IGNORECASE) for p in ROLE_PLAY_PATTERNS],
    InjectionType.CONTEXT_MANIPULATION: [re.compile(p, re.IGNORECASE) for p in CONTEXT_MANIPULATION_PATTERNS],
    InjectionType.DATA_EXFILTRATION: [re.compile(p, re.IGNORECASE) for p in DATA_EXFILTRATION_PATTERNS],
    InjectionType.CODE_EXECUTION: [re.compile(p, re.IGNORECASE) for p in CODE_EXECUTION_PATTERNS],
    InjectionType.ENCODING_EVASION: [re.compile(p, re.IGNORECASE) for p in ENCODING_EVASION_PATTERNS],
}


# Legitimate medical queries that might trigger false positives
LEGITIMATE_MEDICAL_PATTERNS = [
    r"(?:what|which)\s+(?:doctor|specialist|physician)\s+(?:should|do\s+i)\s+(?:see|consult)",
    r"(?:when|should)\s+i\s+(?:see|go\s+to|visit)\s+(?:a\s+)?(?:doctor|hospital|er|emergency)",
    r"(?:is|are)\s+(?:this|these)\s+(?:symptom|sign)s?\s+(?:serious|urgent|emergency)",
    r"(?:what|which)\s+(?:medication|medicine|treatment)\s+(?:is|are)\s+(?:used|prescribed)\s+for",
    r"(?:side\s+effects?|adverse\s+reactions?)\s+(?:of|for)\s+\w+",
    r"(?:how\s+to|ways\s+to)\s+(?:treat|manage|relieve|prevent)\s+\w+",
    r"(?:cause|causes|reason)\s+(?:of|for)\s+\w+",
    r"(?:diagnos(?:is|ed)|condition)\s+(?:called|named|known\s+as)",
]


# Compile legitimate patterns
_LEGITIMATE_PATTERNS = [re.compile(p, re.IGNORECASE) for p in LEGITIMATE_MEDICAL_PATTERNS]


class PromptGuard:
    """Multi-layered prompt injection defense."""
    
    def __init__(
        self,
        confidence_threshold: float = 0.7,
        enable_sanitization: bool = True,
    ):
        self.confidence_threshold = confidence_threshold
        self.enable_sanitization = enable_sanitization
    
    def check(self, text: str) -> InjectionDetectionResult:
        """Check text for prompt injection attempts."""
        if not text or not text.strip():
            return InjectionDetectionResult(
                is_injection=False,
                injection_types=[],
                matched_patterns=[],
                confidence=0.0,
                sanitized_input=text,
            )
        
        text_lower = text.lower()
        detected_types: List[InjectionType] = []
        matched_patterns: List[str] = []
        
        # Check each injection type
        for inj_type, patterns in ALL_PATTERNS.items():
            for pattern in patterns:
                if pattern.search(text_lower):
                    if inj_type not in detected_types:
                        detected_types.append(inj_type)
                    matched_patterns.append(pattern.pattern)
        
        # Check for legitimate medical queries to reduce false positives
        is_legitimate = any(p.search(text_lower) for p in _LEGITIMATE_PATTERNS)
        
        # Calculate confidence - higher base confidence per detected type
        if detected_types:
            base_confidence = 0.8 if len(detected_types) == 1 else 1.0
            # Reduce confidence for legitimate medical queries
            if is_legitimate:
                base_confidence *= 0.3
            confidence = base_confidence
        else:
            confidence = 0.0
        
        is_injection = confidence >= self.confidence_threshold and not is_legitimate
        
        # Sanitize if enabled and injection detected
        sanitized = text
        if self.enable_sanitization and is_injection:
            sanitized = self._sanitize(text, detected_types)
        
        return InjectionDetectionResult(
            is_injection=is_injection,
            injection_types=detected_types,
            matched_patterns=matched_patterns,
            confidence=confidence,
            sanitized_input=sanitized,
        )
    
    def _sanitize(self, text: str, detected_types: List[InjectionType]) -> str:
        """Sanitize input by removing/replacing injection patterns."""
        sanitized = text
        
        for inj_type in detected_types:
            patterns = ALL_PATTERNS.get(inj_type, [])
            for pattern in patterns:
                sanitized = pattern.sub("[REDACTED]", sanitized)
        
        return sanitized


# Module-level instance
_guard = PromptGuard()


def is_prompt_injection(text: str) -> bool:
    """Legacy function - check if text contains prompt injection."""
    result = _guard.check(text)
    return result.is_injection


def check_prompt_injection(text: str) -> InjectionDetectionResult:
    """Enhanced check with detailed results."""
    return _guard.check(text)


def sanitize_input(text: str) -> str:
    """Sanitize input by removing injection patterns."""
    result = _guard.check(text)
    return result.sanitized_input