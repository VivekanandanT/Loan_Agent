import os
import sys
# Add current directory to path so uvicorn can find database and agents modules from any working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import shutil
import time
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional

from database import init_db, get_db, Application, Document, Assessment, AuditLog
import schemas
from agents import InputGatekeeper, OutputGatekeeper, OCRAgent, KYCAgent, AMLAgent, RiskAgent, FraudAgent, DecisionAgent

# Initialize upload directory
UPLOAD_DIR = os.path.abspath("uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="Loan Application Processing System API")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    init_db()

# Background Processing Pipeline
def run_agent_pipeline(application_id: int):
    # Setup fresh session for background worker
    from database import SessionLocal
    db = SessionLocal()
    try:
        app_record = db.query(Application).filter(Application.id == application_id).first()
        if not app_record:
            return

        # 1. Update Status to PROCESSING
        app_record.status = "PROCESSING"
        db.add(AuditLog(
            application_id=application_id,
            action="STATE_CHANGE",
            details="Application moved to PROCESSING state. Launching agent pipeline.",
            actor="system"
        ))
        db.commit()

        # Gather documents
        documents = db.query(Document).filter(Document.application_id == application_id).all()
        
        # Simulate processing time for realistic UI updates
        time.sleep(2)

        # 2. OCR Agent
        ocr_agent = OCRAgent()
        ocr_results = []
        
        # We assume the last uploaded file or we merge information.
        # For our rules, we check if we have an ID_PROOF and/or INCOME_STATEMENT.
        id_doc = next((d for d in documents if d.file_type == "ID_PROOF"), None)
        income_doc = next((d for d in documents if d.file_type == "INCOME_STATEMENT"), None)
        
        # If no documents, we simulate defaults
        ocr_income = None
        ocr_id_data = {}
        
        # Process OCR for all documents
        for doc in documents:
            extracted = ocr_agent.run(
                filename=doc.filename,
                file_type=doc.file_type,
                applicant_name=app_record.applicant_name,
                annual_income=app_record.annual_income
            )
            doc.extracted_data = extracted
            db.add(doc)
            ocr_results.append(extracted)
            
            db.add(AuditLog(
                application_id=application_id,
                action="AGENT_RUN",
                details=f"OCR Agent completed extraction for document '{doc.filename}'.",
                actor="OCR_Agent"
            ))
            
            if doc.file_type == "INCOME_STATEMENT":
                ocr_income = extracted.get("extracted_monthly_income")
            if doc.file_type == "ID_PROOF":
                ocr_id_data = extracted
        
        db.commit()
        time.sleep(1)

        # If OCR results are empty, build a default mock result
        if not ocr_results:
            default_ocr = ocr_agent.run(
                filename="default_profile.pdf",
                file_type="ID_PROOF",
                applicant_name=app_record.applicant_name,
                annual_income=app_record.annual_income
            )
            ocr_id_data = default_ocr
            ocr_income = default_ocr.get("extracted_monthly_income")
            ocr_results.append(default_ocr)

        # 3. KYC Agent
        kyc_agent = KYCAgent()
        if not ocr_id_data:
            kyc_res = {
                "status": "FAILED",
                "confidence": 1.0,
                "findings": {
                    "reason": "Missing identity document. No ID proof was uploaded.",
                    "name_match": False,
                    "id_match": False,
                    "id_validated": False
                }
            }
        else:
            kyc_res = kyc_agent.run(app_record.applicant_name, ocr_id_data)
            
        db.add(Assessment(
            application_id=application_id,
            agent_type="KYC",
            status=kyc_res["status"],
            confidence=kyc_res["confidence"],
            findings=kyc_res["findings"]
        ))
        db.add(AuditLog(
            application_id=application_id,
            action="AGENT_RUN",
            details=f"KYC Agent verification finished with status: {kyc_res['status']}.",
            actor="KYC_Agent"
        ))
        db.commit()
        time.sleep(1)

        # 4. AML Agent
        aml_agent = AMLAgent()
        aml_res = aml_agent.run(app_record.applicant_name)
        db.add(Assessment(
            application_id=application_id,
            agent_type="AML",
            status=aml_res["status"],
            confidence=aml_res["confidence"],
            findings=aml_res["findings"]
        ))
        db.add(AuditLog(
            application_id=application_id,
            action="AGENT_RUN",
            details=f"AML Agent screening finished with status: {aml_res['status']}.",
            actor="AML_Agent"
        ))
        db.commit()
        time.sleep(1)

        # 5. Risk Agent
        risk_agent = RiskAgent()
        risk_res = risk_agent.run(
            applicant_name=app_record.applicant_name,
            annual_income=app_record.annual_income,
            loan_amount=app_record.loan_amount,
            ocr_monthly_income=ocr_income
        )
        db.add(Assessment(
            application_id=application_id,
            agent_type="RISK",
            status=risk_res["status"],
            confidence=risk_res["confidence"],
            findings=risk_res["findings"]
        ))
        db.add(AuditLog(
            application_id=application_id,
            action="AGENT_RUN",
            details=f"Risk Agent analysis finished with status: {risk_res['status']}. DTI: {risk_res['findings'].get('dti_ratio'):.2%}",
            actor="Risk_Agent"
        ))
        db.commit()
        time.sleep(1)

        # 6. Fraud Agent
        fraud_agent = FraudAgent()
        fraud_res = {
            "status": "PASSED",
            "confidence": 0.95,
            "findings": {
                "reason": "No synthetic identity markers or document tampering signatures detected.",
                "tampering_detected": False,
                "synthetic_id_risk": False,
                "metadata_anomaly": False
            }
        }
        for ocr_res in ocr_results:
            f_res = fraud_agent.run(app_record.applicant_name, ocr_res)
            if f_res["status"] == "FAILED":
                fraud_res = f_res
                break
            elif f_res["status"] == "WARNING" and fraud_res["status"] != "FAILED":
                fraud_res = f_res
                
        db.add(Assessment(
            application_id=application_id,
            agent_type="FRAUD",
            status=fraud_res["status"],
            confidence=fraud_res["confidence"],
            findings=fraud_res["findings"]
        ))
        db.add(AuditLog(
            application_id=application_id,
            action="AGENT_RUN",
            details=f"Fraud Agent checking finished with status: {fraud_res['status']}.",
            actor="Fraud_Agent"
        ))
        db.commit()
        time.sleep(1)

        # 7. Decision Agent
        assessments_dict = {
            "KYC": kyc_res,
            "AML": aml_res,
            "RISK": risk_res,
            "FRAUD": fraud_res
        }
        decision_agent = DecisionAgent()
        decision_state, confidence, reasoning = decision_agent.run(assessments_dict)
        
        # 8. Output Gatekeeper
        gatekeeper_passed, gatekeeper_reason = OutputGatekeeper.validate_decision(
            decision_state, confidence, reasoning
        )
        
        if not gatekeeper_passed:
            # Override if gatekeeper flags a critical issue (failsafe fallback)
            decision_state = "HITL_REVIEW"
            reasoning = f"Output Gatekeeper Blocked: {gatekeeper_reason}. Decision reassigned to human audit."
            confidence = 0.50

        # Create final assessments
        db.add(Assessment(
            application_id=application_id,
            agent_type="DECISION",
            status="PASSED" if decision_state == "APPROVED" else ("FAILED" if decision_state == "REJECTED" else "WARNING"),
            confidence=confidence,
            findings={"decision": decision_state, "reasoning": reasoning}
        ))
        
        db.add(Assessment(
            application_id=application_id,
            agent_type="GATEKEEPER_OUT",
            status="PASSED" if gatekeeper_passed else "FAILED",
            confidence=1.0,
            findings={"reason": gatekeeper_reason}
        ))

        # Save to Application
        app_record.status = decision_state
        app_record.confidence_score = confidence
        app_record.decision_reasoning = reasoning
        
        db.add(AuditLog(
            application_id=application_id,
            action="STATE_CHANGE",
            details=f"Decision made: {decision_state}. Confidence: {confidence:.2%}. Reason: {reasoning}",
            actor="Decision_Agent"
        ))
        db.commit()

    except Exception as e:
        # Fallback in case of code crashes
        db.rollback()
        app_record = db.query(Application).filter(Application.id == application_id).first()
        if app_record:
            app_record.status = "HITL_REVIEW"
            app_record.decision_reasoning = f"Pipeline execution failed unexpectedly: {str(e)}"
            db.add(AuditLog(
                application_id=application_id,
                action="STATE_CHANGE",
                details=f"Pipeline error: {str(e)}. Routed to HITL.",
                actor="system"
            ))
            db.commit()
    finally:
        db.close()

# FastAPI HTTP Endpoints

@app.post("/api/applications/", response_model=schemas.ApplicationResponse)
def create_application(application: schemas.ApplicationCreate, db: Session = Depends(get_db)):
    app_record = Application(
        applicant_name=application.applicant_name,
        applicant_email=application.applicant_email,
        annual_income=application.annual_income,
        loan_amount=application.loan_amount,
        loan_purpose=application.loan_purpose,
        status="RECEIVED",
        confidence_score=1.0
    )
    db.add(app_record)
    db.commit()
    db.refresh(app_record)
    
    db.add(AuditLog(
        application_id=app_record.id,
        action="SUBMITTED",
        details=f"Application created for {app_record.applicant_name} requesting ${app_record.loan_amount:,.2f}.",
        actor="system"
    ))
    db.commit()
    return app_record

@app.get("/api/applications/", response_model=List[schemas.ApplicationResponse])
def get_all_applications(db: Session = Depends(get_db)):
    return db.query(Application).order_by(Application.created_at.desc()).all()

@app.get("/api/applications/{id}", response_model=schemas.ApplicationResponse)
def get_application_details(id: int, db: Session = Depends(get_db)):
    app_record = db.query(Application).filter(Application.id == id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found.")
    return app_record

@app.post("/api/applications/{id}/documents", response_model=schemas.DocumentResponse)
def upload_document(
    id: int, 
    file_type: str = Form(...), 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    app_record = db.query(Application).filter(Application.id == id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found.")

    # Run input gatekeeper
    passed, reason = InputGatekeeper.validate_file(file.filename, file.content_type)
    if not passed:
        db.add(AuditLog(
            application_id=id,
            action="STATE_CHANGE",
            details=f"File upload rejected by Gatekeeper: {reason}",
            actor="Input_Gatekeeper"
        ))
        db.commit()
        raise HTTPException(status_code=400, detail=reason)

    # Save file to uploads directory
    safe_filename = f"{id}_{int(time.time())}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Create Document record
    doc_record = Document(
        application_id=id,
        filename=file.filename,
        file_type=file_type,
        file_path=file_path
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)

    db.add(AuditLog(
        application_id=id,
        action="STATE_CHANGE",
        details=f"Document uploaded: {file.filename} as {file_type}.",
        actor="system"
    ))
    db.commit()
    
    return doc_record

@app.post("/api/applications/{id}/process")
def process_loan_application(id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    app_record = db.query(Application).filter(Application.id == id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found.")
    
    if app_record.status == "PROCESSING":
         raise HTTPException(status_code=400, detail="Application is already being processed.")

    # Trigger background agent pipeline
    background_tasks.add_task(run_agent_pipeline, id)
    
    return {"message": "Agent processing pipeline started in background."}

@app.post("/api/applications/{id}/review", response_model=schemas.ApplicationResponse)
def review_application(id: int, review: schemas.ReviewRequest, db: Session = Depends(get_db)):
    app_record = db.query(Application).filter(Application.id == id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found.")
    
    if app_record.status != "HITL_REVIEW":
        raise HTTPException(status_code=400, detail=f"Application status is {app_record.status}, only HITL_REVIEW applications can be manually updated.")

    old_status = app_record.status
    new_status = "APPROVED" if review.action == "APPROVE" else "REJECTED"
    app_record.status = new_status
    app_record.decision_reasoning = f"Reviewer Override by {review.reviewer_name}: {review.reasoning} (Previous assessment: {app_record.decision_reasoning})"
    app_record.confidence_score = 1.0
    
    # Audit log
    db.add(AuditLog(
        application_id=id,
        action="HITL_DECISION",
        details=f"Manual review override: status changed from {old_status} to {new_status} by {review.reviewer_name}. Reason: {review.reasoning}",
        actor=review.reviewer_name
    ))
    db.commit()
    db.refresh(app_record)
    return app_record

@app.get("/api/compliance/report", response_model=schemas.ComplianceReport)
def get_compliance_report(db: Session = Depends(get_db)):
    applications = db.query(Application).all()
    total = len(applications)
    approved = sum(1 for a in applications if a.status == "APPROVED")
    rejected = sum(1 for a in applications if a.status == "REJECTED")
    pending = sum(1 for a in applications if a.status == "HITL_REVIEW")
    
    app_rate = (approved / total * 100) if total > 0 else 0.0
    
    # Override rate: applications that are currently APPROVED/REJECTED but had a HITL_DECISION log
    override_count = db.query(AuditLog).filter(AuditLog.action == "HITL_DECISION").count()
    completed_count = approved + rejected
    override_rate = (override_count / completed_count * 100) if completed_count > 0 else 0.0

    # Agent Performance metrics
    agents = ["KYC", "AML", "RISK", "FRAUD"]
    perf_metrics = []
    
    for agent in agents:
        assessments = db.query(Assessment).filter(Assessment.agent_type == agent).all()
        passed = sum(1 for a in assessments if a.status == "PASSED")
        warning = sum(1 for a in assessments if a.status == "WARNING")
        failed = sum(1 for a in assessments if a.status == "FAILED")
        
        avg_conf = (sum(a.confidence for a in assessments) / len(assessments)) if len(assessments) > 0 else 1.0
        
        perf_metrics.append(schemas.AgentPerformanceMetrics(
            agent_type=agent,
            passed_count=passed,
            warning_count=warning,
            failed_count=failed,
            average_confidence=round(avg_conf, 2)
        ))

    recent_logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(15).all()

    return schemas.ComplianceReport(
        total_applications=total,
        approved_count=approved,
        rejected_count=rejected,
        pending_review_count=pending,
        approval_rate=round(app_rate, 2),
        override_rate=round(override_rate, 2),
        agent_performance=perf_metrics,
        recent_logs=recent_logs
    )

@app.get("/api/audit/logs", response_model=List[schemas.AuditLogResponse])
def get_audit_logs(db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).all()
