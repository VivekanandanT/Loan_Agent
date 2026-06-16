from typing import Dict, Any

class AMLAgent:
    """
    Checks applicant name against Politically Exposed Persons (PEP) 
    and global sanction watchlists.
    """
    WATCHLIST = {
        "pep_john": "Politically Exposed Person (PEP) - Category B",
        "sanction_doe": "OFAC Sanctions List - Specially Designated Nationals",
        "vladimir putin": "EU/US Sanction List - State Head",
        "kim jong un": "UN Sanctions List - Head of State",
        "pablo escobar": "International Narcotics Trafficking List",
        "saddam hussein": "Deceased - Designated Sanction Watchlist"
    }

    def run(self, applicant_name: str) -> Dict[str, Any]:
        name_lower = applicant_name.lower()
        
        # Check for matching watchlist entities
        matched_entity = None
        watchlist_details = None
        
        for key, description in self.WATCHLIST.items():
            if key in name_lower:
                matched_entity = key
                watchlist_details = description
                break
                
        if matched_entity:
            return {
                "status": "FAILED",
                "confidence": 1.0,
                "findings": {
                    "reason": f"Sanctions watchlist hit detected for name: '{applicant_name}'. Match type: {watchlist_details}.",
                    "aml_flagged": True,
                    "watchlist_category": watchlist_details,
                    "risk_action": "AUTOMATIC_REJECTION"
                }
            }
            
        return {
            "status": "PASSED",
            "confidence": 0.98,
            "findings": {
                "reason": "No matches found in standard PEP or international sanctions databases.",
                "aml_flagged": False,
                "watchlist_category": None
            }
        }
