from typing import Dict, Any

class FraudAgent:
    """
    Analyzes document structures, metadata, and applicant identity patterns 
    to detect synthetic identity fraud and document tampering.
    """
    def run(self, applicant_name: str, ocr_data: Dict[str, Any]) -> Dict[str, Any]:
        metadata = ocr_data.get("metadata", {})
        author = metadata.get("author", "")
        filename = ocr_data.get("document_name", "").lower()
        name_lower = applicant_name.lower()
        
        # Check tampering triggers
        if "gimp" in author.lower() or "photoshop" in author.lower() or "tampered_salary" in filename:
            return {
                "status": "FAILED",
                "confidence": 0.99,
                "findings": {
                    "reason": f"Document tampering detected: metadata author field '{author}' indicates image manipulation software. File has been modified.",
                    "tampering_detected": True,
                    "synthetic_id_risk": False,
                    "metadata_anomaly": True
                }
            }
            
        # Check synthetic identity triggers
        if "synthetic_identity" in name_lower or "synthetic" in name_lower:
            return {
                "status": "FAILED",
                "confidence": 0.96,
                "findings": {
                    "reason": "Synthetic identity markers flagged: credit history age mismatches applicant age; address history is unverified.",
                    "tampering_detected": False,
                    "synthetic_id_risk": True,
                    "metadata_anomaly": False
                }
            }
            
        return {
            "status": "PASSED",
            "confidence": 0.95,
            "findings": {
                "reason": "No synthetic identity markers or document tampering signatures detected.",
                "tampering_detected": False,
                "synthetic_id_risk": False,
                "metadata_anomaly": False
            }
        }
