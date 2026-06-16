import sys
import os
from io import BytesIO
from fastapi.testclient import TestClient

# Ensure backend folder is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import app
from database import init_db, SessionLocal, Application, Assessment, Document, AuditLog

client = TestClient(app)

# Helper for ASCII print
def print_success(msg):
    print(f"PASS: {msg}")

def print_failure(msg):
    print(f"FAIL: {msg}")

def run_tests():
    print("=" * 60)
    print("STARTING INTEGRATION VERIFICATION RUN FOR LOAN PIPELINE")
    print("=" * 60)
    
    # Initialize DB schema
    init_db()
    
    # Clear database from previous test runs to have clean slate metrics
    db = SessionLocal()
    db.query(Assessment).delete()
    db.query(Document).delete()
    db.query(AuditLog).delete()
    db.query(Application).delete()
    db.commit()
    db.close()
    
    try:
        # ----------------------------------------------------
        # TEST CASE 1: Perfect Flow (Auto-Approval)
        # ----------------------------------------------------
        print("\n--- Test Case 1: Perfect Flow (Auto-Approval) ---")
        app_data = {
            "applicant_name": "Alice Green",
            "applicant_email": "alice@gmail.com",
            "annual_income": 120000.0,
            "loan_amount": 10000.0,
            "loan_purpose": "Home upgrade renovation"
        }
        res = client.post("/api/applications/", json=app_data)
        assert res.status_code == 200, "Should create application successfully"
        app_id = res.json()["id"]
        print(f"Created Application ID: {app_id}")
        
        # Upload valid ID and Income slips
        id_file = ("pan_card.jpg", BytesIO(b"dummy ID file contents"))
        income_file = ("salary_slip.pdf", BytesIO(b"dummy income contents"))
        
        res = client.post(
            f"/api/applications/{app_id}/documents",
            data={"file_type": "ID_PROOF"},
            files={"file": id_file}
        )
        assert res.status_code == 200, "Should upload ID proof"
        
        res = client.post(
            f"/api/applications/{app_id}/documents",
            data={"file_type": "INCOME_STATEMENT"},
            files={"file": income_file}
        )
        assert res.status_code == 200, "Should upload Income statement"
        
        # Process Application
        res = client.post(f"/api/applications/{app_id}/process")
        assert res.status_code == 200
        
        # Fetch details to check result
        res = client.get(f"/api/applications/{app_id}")
        app_details = res.json()
        print(f"Status: {app_details['status']}")
        print(f"Reasoning: {app_details['decision_reasoning']}")
        assert app_details["status"] == "APPROVED", f"Expected APPROVED but got {app_details['status']}"
        print_success("Perfect Flow Auto-Approval Works!")

        # ----------------------------------------------------
        # TEST CASE 2: Fraud Alert (Auto-Rejection via tampered_salary.pdf)
        # ----------------------------------------------------
        print("\n--- Test Case 2: Fraud Alert (Auto-Rejection) ---")
        app_data = {
            "applicant_name": "Bob Fraudster",
            "applicant_email": "bob@cheat.com",
            "annual_income": 60000.0,
            "loan_amount": 15000.0,
            "loan_purpose": "Auto vehicle loan"
        }
        res = client.post("/api/applications/", json=app_data)
        app_id = res.json()["id"]
        
        # Upload a document that triggers fraud checks
        tampered_file = ("tampered_salary.pdf", BytesIO(b"altered contents"))
        res = client.post(
            f"/api/applications/{app_id}/documents",
            data={"file_type": "INCOME_STATEMENT"},
            files={"file": tampered_file}
        )
        assert res.status_code == 200
        
        # Process
        client.post(f"/api/applications/{app_id}/process")
        
        # Verify Rejection
        res = client.get(f"/api/applications/{app_id}")
        app_details = res.json()
        print(f"Status: {app_details['status']}")
        print(f"Reasoning: {app_details['decision_reasoning']}")
        assert app_details["status"] == "REJECTED", f"Expected REJECTED, got {app_details['status']}"
        
        # Verify Fraud Agent check details
        fraud_assessment = next(a for a in app_details["assessments"] if a["agent_type"] == "FRAUD")
        print("DEBUG FRAUD ASSESSMENT:", fraud_assessment)
        assert fraud_assessment["status"] == "FAILED", "Fraud agent should mark status as FAILED"
        print_success("Fraud Tampering Auto-Rejection Works!")

        # ----------------------------------------------------
        # TEST CASE 3: AML Watchlist hit (Auto-Rejection via PEP_John name)
        # ----------------------------------------------------
        print("\n--- Test Case 3: AML Watchlist Hit (Auto-Rejection) ---")
        app_data = {
            "applicant_name": "PEP_John Smith",
            "applicant_email": "pep.john@gmail.com",
            "annual_income": 95000.0,
            "loan_amount": 20000.0,
            "loan_purpose": "Real estate downpayment"
        }
        res = client.post("/api/applications/", json=app_data)
        app_id = res.json()["id"]
        
        # Process
        client.post(f"/api/applications/{app_id}/process")
        
        # Verify AML rejection
        res = client.get(f"/api/applications/{app_id}")
        app_details = res.json()
        print(f"Status: {app_details['status']}")
        print(f"Reasoning: {app_details['decision_reasoning']}")
        assert app_details["status"] == "REJECTED", f"Expected REJECTED, got {app_details['status']}"
        
        aml_assessment = next(a for a in app_details["assessments"] if a["agent_type"] == "AML")
        assert aml_assessment["status"] == "FAILED", "AML screening agent should have failed"
        print_success("AML Sanctions Screening Auto-Rejection Works!")

        # ----------------------------------------------------
        # TEST CASE 4: Human-in-the-Loop Escalation and Review Override
        # ----------------------------------------------------
        print("\n--- Test Case 4: HITL Escalation & Reviewer Override ---")
        app_data = {
            "applicant_name": "Medium_Credit User",
            "applicant_email": "medium.credit@user.com",
            "annual_income": 40000.0,
            "loan_amount": 25000.0,
            "loan_purpose": "Personal consolidation debt"
        }
        res = client.post("/api/applications/", json=app_data)
        app_id = res.json()["id"]
        
        # Upload valid files
        res = client.post(
            f"/api/applications/{app_id}/documents",
            data={"file_type": "ID_PROOF"},
            files={"file": ("pan_card.jpeg", BytesIO(b"id"))}
        )
        
        # Process -> should trigger DTI/credit score escalation to HITL_REVIEW
        client.post(f"/api/applications/{app_id}/process")
        
        # Verify routed to HITL
        res = client.get(f"/api/applications/{app_id}")
        app_details = res.json()
        print(f"Status: {app_details['status']}")
        print(f"Reasoning: {app_details['decision_reasoning']}")
        assert app_details["status"] == "HITL_REVIEW", f"Expected HITL_REVIEW, got {app_details['status']}"
        
        # Run Reviewer Action (Approve the loan with comments)
        review_payload = {
            "action": "APPROVE",
            "reviewer_name": "ComplianceOfficer_Sarah",
            "reasoning": "DTI is slightly high but customer holds significant collateral. Approved manually."
        }
        res = client.post(f"/api/applications/{app_id}/review", json=review_payload)
        assert res.status_code == 200
        
        # Verify status is updated to APPROVED and audit logged
        app_details = res.json()
        print(f"Override Status: {app_details['status']}")
        print(f"Reasoning: {app_details['decision_reasoning']}")
        assert app_details["status"] == "APPROVED", "Override should update status to APPROVED"
        
        # Verify override audit log is present
        override_log = next(log for log in app_details["audit_logs"] if log["action"] == "HITL_DECISION")
        assert override_log["actor"] == "ComplianceOfficer_Sarah"
        print_success("HITL Queue Routing & Reviewer Override Works!")

        # ----------------------------------------------------
        # TEST CASE 5: Dashboard Analytics & Compliance Metrics
        # ----------------------------------------------------
        print("\n--- Test Case 5: Dashboard Analytics & Compliance Reports ---")
        res = client.get("/api/compliance/report")
        assert res.status_code == 200
        metrics = res.json()
        print(f"Total Applications: {metrics['total_applications']}")
        print(f"Approved count: {metrics['approved_count']}")
        print(f"Rejected count: {metrics['rejected_count']}")
        print(f"Override Rate: {metrics['override_rate']}%")
        
        assert metrics["total_applications"] == 4, "Should log all 4 applications"
        assert metrics["approved_count"] == 2, "Alice Green + Override = 2 Approved"
        assert metrics["rejected_count"] == 2, "Fraudster + AML = 2 Rejected"
        assert metrics["override_rate"] == 25.0, "1 override out of 4 completed (APPROVED + REJECTED) reviews = 25%"
        print(f"Corrected Override rate: {metrics['override_rate']}%")
        
        print_success("Compliance Analytics Reports work perfectly!")
        
        print("\n" + "=" * 60)
        print("ALL VERIFICATION TESTS COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
    except AssertionError as ae:
        print_failure(f"Assertion failed: {str(ae)}")
        sys.exit(1)
    except Exception as e:
        print_failure(f"Unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    run_tests()
