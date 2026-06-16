from typing import Dict, Any

class RiskAgent:
    """
    Evaluates credit worthiness, computes Debt-to-Income (DTI) ratio,
    and assigns credit score and risk level.
    """
    def run(self, applicant_name: str, annual_income: float, loan_amount: float, ocr_monthly_income: float = None) -> Dict[str, Any]:
        # Determine monthly income
        app_monthly = annual_income / 12.0
        monthly_income = min(app_monthly, ocr_monthly_income) if ocr_monthly_income else app_monthly
        
        # Calculate monthly installment (assuming 36 month term at ~10% interest)
        monthly_installment = round((loan_amount * 1.30) / 36.0, 2)
        
        # Calculate Debt-To-Income (DTI) ratio
        dti_ratio = round(monthly_installment / max(monthly_income, 1.0), 4)

        # Simulate credit score based on name triggers
        name_lower = applicant_name.lower()
        if "low_credit" in name_lower:
            credit_score = 450
        elif "medium_credit" in name_lower:
            credit_score = 620
        else:
            credit_score = 750

        # Assess Risk Level
        risk_status = "PASSED"
        risk_level = "LOW"
        reason = "Credit profile is healthy, DTI ratio is within safe limits."

        if credit_score < 500 or dti_ratio > 0.55:
            risk_status = "FAILED"
            risk_level = "HIGH"
            reason = f"High credit risk: Credit Score is {credit_score} (< 500) or DTI ratio is {dti_ratio:.2%} (> 55%)."
        elif 500 <= credit_score < 650 or 0.40 < dti_ratio <= 0.55:
            risk_status = "WARNING"
            risk_level = "MEDIUM"
            reason = f"Moderate credit risk: Credit Score is {credit_score} or DTI ratio is {dti_ratio:.2%}. Refer to human reviewer."
            
        return {
            "status": risk_status,
            "confidence": 0.92,
            "findings": {
                "reason": reason,
                "credit_score": credit_score,
                "monthly_income": monthly_income,
                "monthly_payment": monthly_installment,
                "dti_ratio": dti_ratio,
                "risk_level": risk_level
            }
        }
