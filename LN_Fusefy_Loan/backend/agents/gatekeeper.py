import re
from typing import Dict, Any, Tuple

class InputGatekeeper:
    """
    Validates file upload parameters, file types, and potential PII leakages or bad files.
    """
    SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}

    @classmethod
    def validate_file(cls, filename: str, content_type: str) -> Tuple[bool, str]:
        # Check file extension
        dot_idx = filename.rfind(".")
        if dot_idx == -1:
            return False, "File has no extension. Only PDF, PNG, or JPEG documents are supported."
        
        ext = filename[dot_idx:].lower()
        if ext not in cls.SUPPORTED_EXTENSIONS:
            return False, f"Unsupported file type '{ext}'. Supported formats: PDF, PNG, JPEG."

        # Simulate check for malformed files or simulated triggers
        if "invalid_pii" in filename.lower():
            return False, "File rejected: Document contains unmasked raw PII or is invalid."
        
        return True, "File passed input gatekeeper checks."


class OutputGatekeeper:
    """
    Validates the decision output to ensure that reasoning is present, safe, 
    and compliance boundaries are respected.
    """
    PROHIBITED_WORDS = {"scam", "cheat", "bribe", "manipulate", "hack"}

    @classmethod
    def validate_decision(cls, decision: str, confidence: float, reasoning: str) -> Tuple[bool, str]:
        # Validate decision structure
        if decision not in {"APPROVED", "REJECTED", "HITL_REVIEW"}:
            return False, f"Invalid decision state generated: {decision}"
        
        # Check confidence range
        if not (0.0 <= confidence <= 1.0):
            return False, f"Confidence score {confidence} is out of bounds [0.0, 1.0]"
        
        # Check reasoning depth
        if not reasoning or len(reasoning.strip()) < 15:
            return False, "Decision reasoning is too sparse or missing. Must be at least 15 characters."

        # Safety filters
        reasoning_lower = reasoning.lower()
        for word in cls.PROHIBITED_WORDS:
            if word in reasoning_lower:
                return False, f"Decision blocked by safety filter: Reasoning contains inappropriate term '{word}'."

        return True, "Decision passed output gatekeeper verification."
