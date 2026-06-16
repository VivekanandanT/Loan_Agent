from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime

# Base Schemas
class AuditLogBase(BaseModel):
    action: str
    details: str
    actor: str

class AuditLogResponse(AuditLogBase):
    id: int
    application_id: Optional[int]
    timestamp: datetime
    model_config = ConfigDict(from_attributes=True)

class DocumentBase(BaseModel):
    filename: str
    file_type: str

class DocumentResponse(DocumentBase):
    id: int
    application_id: int
    file_path: str
    extracted_data: Optional[Dict[str, Any]] = None
    uploaded_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AssessmentBase(BaseModel):
    agent_type: str
    status: str
    confidence: float
    findings: Optional[Dict[str, Any]] = None

class AssessmentResponse(AssessmentBase):
    id: int
    application_id: int
    run_at: datetime
    model_config = ConfigDict(from_attributes=True)

# Application Schemas
class ApplicationCreate(BaseModel):
    applicant_name: str = Field(..., min_length=2, max_length=100)
    applicant_email: EmailStr
    annual_income: float = Field(..., gt=0)
    loan_amount: float = Field(..., gt=0)
    loan_purpose: str = Field(..., min_length=5)

class ApplicationResponse(BaseModel):
    id: int
    applicant_name: str
    applicant_email: str
    annual_income: float
    loan_amount: float
    loan_purpose: str
    status: str
    decision_reasoning: Optional[str] = None
    confidence_score: float
    created_at: datetime
    updated_at: datetime
    documents: List[DocumentResponse] = []
    assessments: List[AssessmentResponse] = []
    audit_logs: List[AuditLogResponse] = []
    model_config = ConfigDict(from_attributes=True)

# Review Request for HITL
class ReviewRequest(BaseModel):
    action: str = Field(..., pattern="^(APPROVE|REJECT)$")
    reviewer_name: str = Field(..., min_length=2)
    reasoning: str = Field(..., min_length=5)

# Metrics & Summary Schemas for Dashboard
class AgentPerformanceMetrics(BaseModel):
    agent_type: str
    passed_count: int
    warning_count: int
    failed_count: int
    average_confidence: float

class ComplianceReport(BaseModel):
    total_applications: int
    approved_count: int
    rejected_count: int
    pending_review_count: int
    approval_rate: float
    override_rate: float
    agent_performance: List[AgentPerformanceMetrics]
    recent_logs: List[AuditLogResponse]
