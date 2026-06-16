import re
from typing import Dict, Any

class OCRAgent:
    """
    Simulates OCR extraction of document text and metadata.
    Extracts name, government identifiers, monthly income, and document metadata.
    """
    def run(self, filename: str, file_type: str, applicant_name: str, annual_income: float) -> Dict[str, Any]:
        """
        Runs mock OCR parser on the given file metadata and returns structured dictionary.
        """
        filename_lower = filename.lower()
        
        # Default extracted values based on the applicant's profile
        extracted_name = applicant_name
        # Generates a standard PAN format (ABCDE1234F) or Aadhaar format
        extracted_id = "ABCDE1234F" if file_type.upper() == "ID_PROOF" else "1234-5678-9012"
        # Monthly income is typically around annual_income / 12
        extracted_monthly_income = round(annual_income / 12.0, 2)
        
        # Tampering or error triggers
        mismatch_flag = False
        meta_author = "Adobe PDF Printer"
        
        if "mismatch_id" in filename_lower:
            extracted_name = "Wrong Name Person"
            extracted_id = "XYZWY9876Q"
            mismatch_flag = True
            
        elif "tampered_salary" in filename_lower:
            # Salary is inflated abnormally in the document compared to application
            extracted_monthly_income = round((annual_income / 12.0) * 2.5, 2)
            meta_author = "GNU Image Manipulation Program (GIMP) v2.10" # Fraud trigger
            
        elif "synthetic_id" in filename_lower:
            extracted_id = "0000000000" # Invalid ID trigger
            
        return {
            "document_name": filename,
            "document_type": file_type,
            "extracted_name": extracted_name,
            "extracted_id": extracted_id,
            "extracted_monthly_income": extracted_monthly_income,
            "metadata": {
                "pages": 1,
                "author": meta_author,
                "mismatch_flag": mismatch_flag,
                "is_encrypted": False
            }
        }
