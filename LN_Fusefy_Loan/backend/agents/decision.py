from typing import List, Dict, Any, Tuple

class DecisionAgent:
    """
    Synthesizes outputs of all preceding agents (OCR, KYC, AML, Risk, Fraud),
    computes an overall confidence score, and generates a final loan recommendation.
    """
    def run(self, agent_assessments: Dict[str, Dict[str, Any]]) -> Tuple[str, float, str]:
        """
        Takes a dictionary of agent assessments, e.g.:
        {
            "KYC": {"status": "PASSED", "confidence": 0.99, "findings": {...}},
            "AML": {"status": "PASSED", "confidence": 0.98, "findings": {...}},
            ...
        }
        Returns: (decision: APPROVED | REJECTED | HITL_REVIEW, confidence: float, reasoning: str)
        """
        # Extract individual agent outputs
        kyc = agent_assessments.get("KYC", {"status": "FAILED", "confidence": 0.0, "findings": {"reason": "KYC not run."}})
        aml = agent_assessments.get("AML", {"status": "FAILED", "confidence": 0.0, "findings": {"reason": "AML not run."}})
        risk = agent_assessments.get("RISK", {"status": "FAILED", "confidence": 0.0, "findings": {"reason": "Risk not run."}})
        fraud = agent_assessments.get("FRAUD", {"status": "FAILED", "confidence": 0.0, "findings": {"reason": "Fraud not run."}})

        # 1. Critical Rejections (Auto-Reject)
        if aml["status"] == "FAILED":
            reason = f"Application automatically rejected due to critical AML/PEP compliance alert: {aml.get('findings', {}).get('reason', 'Watchlist hit')}"
            return "REJECTED", aml["confidence"], reason
            
        if fraud["status"] == "FAILED":
            reason = f"Application automatically rejected due to fraud validation failure: {fraud.get('findings', {}).get('reason', 'Tampering or Synthetic ID risk')}"
            return "REJECTED", fraud["confidence"], reason
            
        if risk["status"] == "FAILED":
            reason = f"Application automatically rejected due to high credit risk profile: {risk.get('findings', {}).get('reason', 'Risk assessment failed')}"
            return "REJECTED", risk["confidence"], reason

        # 2. Referrals (Human-In-The-Loop Review)
        referral_reasons = []
        if kyc["status"] == "FAILED":
            referral_reasons.append(f"KYC verification failed: {kyc.get('findings', {}).get('reason', '')}")
            
        if risk["status"] == "WARNING":
            referral_reasons.append(f"Elevated Credit/DTI risk: {risk.get('findings', {}).get('reason', '')}")

        if referral_reasons:
            reason = "Application routed to Human-in-the-Loop (HITL) review queue. Details: " + " | ".join(referral_reasons)
            # Confidence is based on the lowest score of the warnings
            min_confidence = min(kyc["confidence"], risk["confidence"])
            return "HITL_REVIEW", min_confidence, reason

        # 3. Clean Approvals (Auto-Approve)
        # Calculate average confidence
        total_conf = kyc["confidence"] + aml["confidence"] + risk["confidence"] + fraud["confidence"]
        avg_confidence = round(total_conf / 4.0, 2)
        
        reason = "All agent verifications completed successfully. Document integrity verified, KYC matches, no AML listings, and credit parameters are within low-risk limits. Recommended for approval."
        
        return "APPROVED", avg_confidence, reason
