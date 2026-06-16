import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = "sqlite:///./loan_processing.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    applicant_name = Column(String, nullable=False)
    applicant_email = Column(String, nullable=False)
    annual_income = Column(Float, nullable=False)
    loan_amount = Column(Float, nullable=False)
    loan_purpose = Column(String, nullable=False)
    status = Column(String, default="RECEIVED", nullable=False) # RECEIVED, PROCESSING, HITL_REVIEW, APPROVED, REJECTED
    decision_reasoning = Column(String, nullable=True)
    confidence_score = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    documents = relationship("Document", back_populates="application", cascade="all, delete-orphan")
    assessments = relationship("Assessment", back_populates="application", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="application", cascade="all, delete-orphan")

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False) # ID_PROOF, INCOME_STATEMENT, ADDRESS_PROOF, OTHER
    file_path = Column(String, nullable=False)
    extracted_data = Column(JSON, nullable=True) # Mock OCR fields like name, id_number, income
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)

    application = relationship("Application", back_populates="documents")

class Assessment(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    agent_type = Column(String, nullable=False) # GATEKEEPER_IN, OCR, KYC, AML, RISK, FRAUD, DECISION, GATEKEEPER_OUT
    status = Column(String, nullable=False) # PASSED, WARNING, FAILED, ESCALATED
    confidence = Column(Float, default=1.0)
    findings = Column(JSON, nullable=True) # Detailed keys depending on the agent
    run_at = Column(DateTime, default=datetime.datetime.utcnow)

    application = relationship("Application", back_populates="assessments")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=True)
    action = Column(String, nullable=False) # SUBMITTED, AGENT_RUN, HITL_DECISION, STATE_CHANGE
    details = Column(String, nullable=False)
    actor = Column(String, nullable=False) # system, agent_name, reviewer_name
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

    application = relationship("Application", back_populates="audit_logs")

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
