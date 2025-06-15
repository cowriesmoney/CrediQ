"""
CrediQ - Modern Credit Scoring Platform for Cameroon
Complete rebuild with enhanced UI, robust database, and comprehensive API
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Request, Form, File, UploadFile, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from passlib.context import CryptContext
from jose import JWTError, jwt
import secrets
import uuid
import hashlib
import csv
import io
import requests
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from fastapi.responses import StreamingResponse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup - PostgreSQL with connection pooling
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required for PostgreSQL")

# Configure connection pooling for PostgreSQL
if DATABASE_URL.startswith("postgresql://"):
    # Use connection pooling for better performance
    pooled_url = DATABASE_URL.replace('.us-east-2', '-pooler.us-east-2') if '.us-east-2' in DATABASE_URL else DATABASE_URL
    engine = create_engine(
        pooled_url,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=10,
        max_overflow=20,
        echo=False  # Set to True for SQL debugging
    )
else:
    # Fallback for other database types
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Security setup
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY", secrets.token_hex(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

security = HTTPBearer()

# Comprehensive Credit Scoring Function
def calculate_comprehensive_credit_score(assessment_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate credit score based on comprehensive assessment data"""
    base_score = 500
    breakdown = {}
    
    # Step 1: Basic Information (25% weight)
    income_score = 0
    if assessment_data.get("monthly_income"):
        income = assessment_data["monthly_income"]
        if income >= 500000:  # 500K+ XAF
            income_score = 100
        elif income >= 200000:  # 200K+ XAF
            income_score = 80
        elif income >= 100000:  # 100K+ XAF
            income_score = 60
        elif income >= 50000:   # 50K+ XAF
            income_score = 40
        else:
            income_score = 20
    
    age_score = 0
    if assessment_data.get("age"):
        age = assessment_data["age"]
        if 25 <= age <= 45:
            age_score = 100
        elif 18 <= age <= 60:
            age_score = 80
        else:
            age_score = 60
    
    employment_score = 0
    if assessment_data.get("employment_years"):
        years = assessment_data["employment_years"]
        if years >= 5:
            employment_score = 100
        elif years >= 2:
            employment_score = 75
        elif years >= 1:
            employment_score = 50
        else:
            employment_score = 25
    
    education_score = 0
    education = (assessment_data.get("education_level") or "").lower()
    if "university" in education or "bachelor" in education or "master" in education:
        education_score = 100
    elif "college" in education or "diploma" in education:
        education_score = 80
    elif "secondary" in education or "high school" in education:
        education_score = 60
    else:
        education_score = 40
    
    basic_info_score = (income_score * 0.4 + age_score * 0.2 + employment_score * 0.25 + education_score * 0.15)
    breakdown["basic_information"] = basic_info_score
    
    # Step 2: Employment & Location (15% weight)
    job_score = 0
    job_type = (assessment_data.get("job_type") or "").lower()
    if "government" in job_type or "public" in job_type:
        job_score = 100
    elif "private" in job_type or "corporate" in job_type:
        job_score = 85
    elif "self" in job_type or "business" in job_type:
        job_score = 70
    elif "freelance" in job_type or "contract" in job_type:
        job_score = 60
    else:
        job_score = 50
    
    region_score = 0
    region = (assessment_data.get("region") or "").lower()
    if "centre" in region or "littoral" in region:  # Yaoundé, Douala
        region_score = 100
    elif "west" in region or "northwest" in region or "southwest" in region:
        region_score = 85
    else:
        region_score = 75
    
    family_score = 0
    dependents = assessment_data.get("dependents", 0)
    if dependents <= 2:
        family_score = 100
    elif dependents <= 4:
        family_score = 80
    else:
        family_score = 60
    
    employment_location_score = (job_score * 0.5 + region_score * 0.3 + family_score * 0.2)
    breakdown["employment_location"] = employment_location_score
    
    # Step 3: Banking & Mobile Money (20% weight)
    banking_score = 0
    if assessment_data.get("bank_account") == "yes":
        banking_score += 40
    if assessment_data.get("savings_account") == "yes":
        banking_score += 30
    
    mobile_money_score = 0
    mobile_money = (assessment_data.get("mobile_money") or "").lower()
    if "both" in mobile_money:
        mobile_money_score = 100
    elif "mtn" in mobile_money or "orange" in mobile_money:
        mobile_money_score = 80
    else:
        mobile_money_score = 40
    
    banking_years_score = 0
    if assessment_data.get("banking_years"):
        years = assessment_data["banking_years"]
        if years >= 3:
            banking_years_score = 100
        elif years >= 1:
            banking_years_score = 75
        else:
            banking_years_score = 50
    
    banking_mobile_score = (banking_score * 0.4 + mobile_money_score * 0.35 + banking_years_score * 0.25)
    breakdown["banking_mobile_money"] = banking_mobile_score
    
    # Step 4: Credit History (25% weight)
    loan_history_score = 0
    previous_loans = (assessment_data.get("previous_loans") or "").lower()
    loan_defaults = (assessment_data.get("loan_defaults") or "").lower()
    
    if "no_loans" in previous_loans:
        loan_history_score = 70  # Neutral - no negative history
    elif "yes" in previous_loans:
        if "never" in loan_defaults:
            loan_history_score = 100
        elif "once" in loan_defaults:
            loan_history_score = 60
        elif "multiple" in loan_defaults:
            loan_history_score = 20
        else:
            loan_history_score = 50
    
    credit_cards_score = 0
    if assessment_data.get("credit_cards") == "yes":
        credit_cards_score = 80
    else:
        credit_cards_score = 60  # Not having credit cards is neutral in Cameroon
    
    loan_amount_score = 0
    if assessment_data.get("loan_amount"):
        amount = assessment_data["loan_amount"]
        monthly_income = assessment_data.get("monthly_income", 100000)
        if monthly_income > 0:
            ratio = amount / monthly_income
            if ratio <= 3:  # Loan amount <= 3x monthly income
                loan_amount_score = 100
            elif ratio <= 6:
                loan_amount_score = 75
            elif ratio <= 12:
                loan_amount_score = 50
            else:
                loan_amount_score = 25
        else:
            loan_amount_score = 50
    else:
        loan_amount_score = 70  # No current loans is positive
    
    credit_history_score = (loan_history_score * 0.5 + credit_cards_score * 0.2 + loan_amount_score * 0.3)
    breakdown["credit_history"] = credit_history_score
    
    # Step 5: Financial Behavior (15% weight)
    utility_score = 0
    utility_payments = (assessment_data.get("utility_payments") or "").lower()
    if "always_on_time" in utility_payments:
        utility_score = 100
    elif "sometimes_late" in utility_payments:
        utility_score = 60
    elif "often_late" in utility_payments:
        utility_score = 30
    elif "no_bills" in utility_payments:
        utility_score = 70  # Neutral
    
    emergency_fund_score = 0
    if assessment_data.get("emergency_fund") == "yes":
        emergency_fund_score = 100
    else:
        emergency_fund_score = 50
    
    planning_score = 0
    planning = (assessment_data.get("financial_planning") or "").lower()
    if "detailed" in planning:
        planning_score = 100
    elif "basic" in planning:
        planning_score = 75
    else:
        planning_score = 40
    
    financial_behavior_score = (utility_score * 0.4 + emergency_fund_score * 0.3 + planning_score * 0.3)
    breakdown["financial_behavior"] = financial_behavior_score
    
    # Calculate final score
    final_score = int(
        base_score + 
        (basic_info_score * 0.25) +
        (employment_location_score * 0.15) +
        (banking_mobile_score * 0.20) +
        (credit_history_score * 0.25) +
        (financial_behavior_score * 0.15)
    )
    
    # Ensure score is within bounds
    final_score = max(300, min(850, final_score))
    
    # Determine category
    if final_score >= 740:
        category = "Very Good"
    elif final_score >= 670:
        category = "Good"
    elif final_score >= 580:
        category = "Fair"
    else:
        category = "Poor"
    
    # Generate recommendations
    recommendations = []
    if basic_info_score < 70:
        recommendations.append("Consider increasing your income through skills development or additional income sources")
    if employment_location_score < 70:
        recommendations.append("Stabilize your employment situation and consider formal employment opportunities")
    if banking_mobile_score < 70:
        recommendations.append("Open a bank account and regularly use mobile money services to build financial history")
    if credit_history_score < 70:
        recommendations.append("Build a positive credit history by taking small loans and repaying them on time")
    if financial_behavior_score < 70:
        recommendations.append("Improve financial discipline by paying bills on time and maintaining an emergency fund")
    
    if not recommendations:
        recommendations.append("Excellent financial profile! Continue maintaining your good financial habits")
        recommendations.append("Consider exploring investment opportunities to grow your wealth")
    
    return {
        "score": final_score,
        "category": category,
        "breakdown": breakdown,
        "recommendations": recommendations
    }

# Database Models
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    phone_number = Column(String(20), nullable=True)
    account_number = Column(String(20), unique=True, index=True, nullable=False)
    free_score_used = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    credit_scores = relationship("CreditScore", back_populates="user", cascade="all, delete-orphan")
    user_profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="user", cascade="all, delete-orphan")

class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    date_of_birth = Column(DateTime, nullable=True)
    gender = Column(String(20), nullable=True)
    region = Column(String(50), nullable=True)
    city = Column(String(100), nullable=True)
    occupation = Column(String(100), nullable=True)
    employer = Column(String(255), nullable=True)
    employment_years = Column(Float, nullable=True)
    education_level = Column(String(50), nullable=True)
    marital_status = Column(String(20), nullable=True)
    dependents = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationship
    user = relationship("User", back_populates="user_profile")

class CreditScore(Base):
    __tablename__ = "credit_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    score = Column(Integer, nullable=False, index=True)
    category = Column(String(20), nullable=False, index=True)
    
    # Step 1: Basic Information
    monthly_income = Column(Float, nullable=True)
    age = Column(Integer, nullable=True)
    employment_years = Column(Float, nullable=True)
    education_level = Column(String(50), nullable=True)
    
    # Step 2: Employment & Location
    job_type = Column(String(50), nullable=True)
    region = Column(String(50), nullable=True, index=True)
    dependents = Column(Integer, nullable=True)
    marital_status = Column(String(20), nullable=True)
    
    # Step 3: Banking & Mobile Money
    bank_account = Column(String(10), nullable=True)  # yes/no
    mobile_money = Column(String(20), nullable=True)  # mtn/orange/both/none
    savings_account = Column(String(10), nullable=True)  # yes/no
    banking_years = Column(Float, nullable=True)
    
    # Step 4: Credit History
    previous_loans = Column(String(20), nullable=True)  # yes/no/no_loans
    loan_defaults = Column(String(20), nullable=True)  # never/once/multiple/no_loans
    credit_cards = Column(String(10), nullable=True)  # yes/no
    loan_amount = Column(Float, nullable=True)
    
    # Step 5: Financial Behavior
    utility_payments = Column(String(30), nullable=True)  # always_on_time/sometimes_late/often_late/no_bills
    monthly_expenses = Column(Float, nullable=True)
    emergency_fund = Column(String(10), nullable=True)  # yes/no
    financial_planning = Column(String(20), nullable=True)  # detailed/basic/none
    
    # Legacy Fields (for backward compatibility)
    loan_repayment_history = Column(String(30), nullable=True)
    mobile_money_usage = Column(String(20), nullable=True)
    utility_bill_consistency = Column(String(20), nullable=True)
    rent_payment_consistency = Column(String(20), nullable=True)
    current_loans = Column(Text, nullable=True)
    savings_frequency = Column(String(20), nullable=True)
    banking_relationship_months = Column(Integer, nullable=True)
    urban_rural = Column(String(10), nullable=True)
    business_ownership = Column(Boolean, default=False, nullable=False)
    
    # Metadata
    breakdown = Column(Text, nullable=False)  # JSON string
    recommendations = Column(Text, nullable=False)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationship
    user = relationship("User", back_populates="credit_scores")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource = Column(String(50), nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(String(500), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
class InstitutionAccess(Base):
    __tablename__ = "institution_access"
    
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(String(50), nullable=False, index=True)
    institution_name = Column(String(255), nullable=False)
    api_key_hash = Column(String(255), nullable=False)
    verification_count = Column(Integer, default=0, nullable=False)
    daily_limit = Column(Integer, default=1000, nullable=False)
    last_access = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
class InstitutionVerification(Base):
    __tablename__ = "institution_verifications"
    
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(String(50), nullable=False, index=True)
    account_number = Column(String(20), nullable=False, index=True)
    purpose = Column(String(50), nullable=False)
    consent_method = Column(String(20), nullable=False)
    verification_result = Column(Text, nullable=True)  # JSON string
    ip_address = Column(String(45), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

class ConsentRequest(Base):
    __tablename__ = "consent_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    cq_number = Column(String(20), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    institution_id = Column(String(50), nullable=False, index=True)
    institution_name = Column(String(255), nullable=False)
    purpose = Column(String(50), nullable=False)
    phone_number = Column(String(20), nullable=False)
    message_sid = Column(String(100), nullable=True)  # Twilio message SID
    consent_method = Column(String(20), nullable=False)  # 'whatsapp', 'sms'
    status = Column(String(20), default='pending', nullable=False, index=True)  # pending, approved, declined, expired
    fee_amount = Column(Float, default=50.0, nullable=False)  # XAF
    request_count = Column(Integer, default=1, nullable=False)  # Daily request tracking
    expires_at = Column(DateTime, nullable=False, index=True)

    responded_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", backref="consent_requests")

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    tx_ref = Column(String(100), unique=True, nullable=False, index=True)
    flw_ref = Column(String(100), nullable=True, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="XAF", nullable=False)
    purpose = Column(String(50), nullable=False)  # 'credit_score', 'premium_access'
    status = Column(String(20), default="pending", nullable=False, index=True)  # pending, success, failed, cancelled
    payment_method = Column(String(50), nullable=True)  # mobile_money, card, bank_transfer
    payment_metadata = Column(Text, nullable=True)  # JSON string with additional data
    used_for_assessment = Column(Boolean, default=False, nullable=False)  # Track if payment was used for assessment
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationship
    user = relationship("User", back_populates="payments")

class ConsentResponse(Base):
    __tablename__ = "consent_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    consent_request_id = Column(Integer, ForeignKey("consent_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    phone_number = Column(String(20), nullable=False, index=True)
    message_body = Column(Text, nullable=False)
    response_type = Column(String(10), nullable=False)  # 'YES', 'NO', 'INVALID'
    twilio_sid = Column(String(100), nullable=True)
    processed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    consent_request = relationship("ConsentRequest", backref="responses")

class RecoveryKey(Base):
    __tablename__ = "recovery_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(String(50), nullable=False, index=True)
    recovery_key = Column(String(255), unique=True, nullable=False)
    recovery_key_hash = Column(String(255), nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    used_at = Column(DateTime, nullable=True)
    created_by = Column(String(100), nullable=True)
    purpose = Column(String(255), default="api_key_recovery", nullable=True)

# Pydantic Models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None
    phone_number: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str]
    phone_number: Optional[str]
    account_number: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class CreditScoreRequest(BaseModel):
    monthly_income: float = Field(..., gt=0)
    age: int = Field(..., ge=18, le=100)
    loan_repayment_history: str = Field(..., pattern="^(no_loans|always_on_time|occasionally_late|often_late)$")
    mobile_money_usage: str = Field(..., pattern="^(high|medium|low)$")
    utility_bill_consistency: str = Field(..., pattern="^(no_bills|always|sometimes|rarely)$")
    rent_payment_consistency: Optional[str] = None
    current_loans: Optional[str] = None
    savings_frequency: Optional[str] = None
    employment_years: Optional[float] = Field(None, ge=0)
    education_level: Optional[int] = Field(None, ge=0, le=4)
    banking_relationship_months: Optional[int] = Field(None, ge=0)
    region: Optional[str] = None
    urban_rural: Optional[str] = Field(None, pattern="^(urban|rural)$")
    savings_account: bool = False
    business_ownership: bool = False

class CreditScoreResponse(BaseModel):
    id: int
    score: int
    category: str
    breakdown: Dict[str, Any]
    recommendations: List[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

class InstitutionCreditRequest(BaseModel):
    account_number: str = Field(..., pattern="^CQ-\d{8}-\d{4}$")
    institution_id: Optional[str] = Field(None, min_length=3, max_length=50)  # Made optional for API key-based auth
    purpose: str = Field(..., pattern="^(loan_application|credit_review|account_opening|employment_verification|mobile_credit|credit_card|mortgage|business_loan)$")
    consent_method: str = Field(..., pattern="^(digital|whatsapp_sms|physical|verbal|sms|ussd|paper)$")
    officer_id: Optional[str] = None

class InstitutionCreditResponse(BaseModel):
    status: str
    data: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None
    message: Optional[str] = None
    report_url: Optional[str] = None

class InstitutionRegistration(BaseModel):
    institution_name: str = Field(..., min_length=3, max_length=255)
    institution_id: str = Field(..., min_length=2, max_length=50, pattern="^[A-Z0-9_]+$")
    contact_email: EmailStr
    daily_limit: int = Field(default=1000, ge=100, le=50000)

class InstitutionResponse(BaseModel):
    institution_id: str
    institution_name: str
    api_key_preview: str
    is_active: bool
    daily_limit: int
    verification_count: int
    last_access: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

class AdminStats(BaseModel):
    total_institutions: int
    active_apis: int
    pending_approvals: int
    api_calls_today: int
    total_users: int = 0
    total_scores: int = 0

class ConsentRequestCreate(BaseModel):
    cq_number: str = Field(..., pattern="^CQ-\d{8}-\d{4}$")
    institution_id: str = Field(..., min_length=3, max_length=50)
    institution_name: str = Field(..., min_length=3, max_length=255)
    purpose: str = Field(..., pattern="^(loan_application|mobile_credit|account_opening|credit_card|mortgage|business_loan)$")
    phone_number: str = Field(..., min_length=10, max_length=20)
    consent_method: str = Field(default="whatsapp", pattern="^(whatsapp|sms)$")

class ConsentResponse(BaseModel):
    id: int
    cq_number: str
    institution_name: str
    purpose: str
    status: str
    consent_method: str
    fee_amount: float
    expires_at: datetime
    created_at: datetime
    responded_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class WhatsAppWebhookRequest(BaseModel):
    From: str
    To: str
    Body: str
    MessageSid: str
    AccountSid: str

# Payment Models for Flutterwave Integration
class PaymentRequest(BaseModel):
    amount: float = Field(default=500.0, ge=500.0, le=50000.0)
    currency: str = Field(default="XAF")
    purpose: str = Field(default="credit_score")

class PaymentResponse(BaseModel):
    payment_required: bool
    amount: Optional[float] = None
    currency: Optional[str] = None
    checkout_url: Optional[str] = None
    tx_ref: Optional[str] = None
    message: str

class FlutterwaveCallback(BaseModel):
    status: str
    tx_ref: str
    transaction_id: str
    flw_ref: Optional[str] = None

# Flutterwave Integration Functions
def generate_tx_ref() -> str:
    """Generate unique transaction reference for Flutterwave"""
    return f"CREDIQ_{uuid.uuid4().hex[:16].upper()}"

def create_flutterwave_payment_url(amount: float, user_email: str, user_phone: str, tx_ref: str) -> str:
    """Create Flutterwave payment URL for Mobile Money - LIVE MODE"""
    flutterwave_public_key = os.getenv("FLUTTERWAVE_PUBLIC_KEY")
    
    if not flutterwave_public_key:
        raise ValueError("FLUTTERWAVE_PUBLIC_KEY not configured")
    
    # Ensure we're using live mode API
    if flutterwave_public_key.startswith("FLWPUBK_TEST"):
        logger.warning("Using test keys - switch to live keys for production")
    
    # Get the current domain for redirect (production ready)
    base_url = os.getenv('REPLIT_DEV_DOMAIN')
    if base_url and not base_url.startswith('http'):
        base_url = f"https://{base_url}"
    elif not base_url:
        base_url = "https://crediq.kangfintechsolutions.com"
    
    redirect_url = f"{base_url}/payment-callback"
    
    # Create Flutterwave Standard payment
    try:
        headers = {
            "Authorization": f"Bearer {os.getenv('FLUTTERWAVE_SECRET_KEY')}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "tx_ref": tx_ref,
            "amount": amount,
            "currency": "XAF",
            "redirect_url": redirect_url,
            "payment_options": "mobilemoneyfrancophone,card",
            "customer": {
                "email": user_email,
                "phone_number": user_phone,
                "name": user_email.split("@")[0] if "@" in user_email else "CrediQ User"
            },
            "customizations": {
                "title": "CrediQ Credit Score Assessment",
                "description": f"Payment for credit score - {tx_ref}",
                "logo": "https://crediq.kangfintechsolutions.com/static/logo.png"
            },
            "meta": {
                "source": "crediq_platform",
                "purpose": "credit_score_payment"
            }
        }
        
        # Use live Flutterwave API endpoint
        response = requests.post(
            "https://api.flutterwave.com/v3/payments",
            headers=headers,
            json=payload,
            timeout=30  # Production timeout
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get("status") == "success":
                return result["data"]["link"]
        
        # Fallback to hosted checkout if API fails
        logger.warning(f"Flutterwave API payment creation failed: {response.text}")
        
    except Exception as e:
        logger.error(f"Error creating Flutterwave payment: {e}")
    
    # Fallback to hosted checkout
    import urllib.parse
    params = {
        "public_key": flutterwave_public_key,
        "tx_ref": tx_ref,
        "amount": amount,
        "currency": "XAF",
        "customer_email": user_email,
        "customer_phone": user_phone,
        "customer_name": user_email.split("@")[0] if "@" in user_email else "CrediQ User",
        "payment_options": "mobilemoneyfrancophone,card",
        "redirect_url": redirect_url,
        "title": "CrediQ Credit Score",
        "description": "Payment for credit score assessment"
    }
    
    query_string = urllib.parse.urlencode(params)
    return f"https://checkout.flutterwave.com/v3/hosted/pay?{query_string}"

def verify_flutterwave_payment(tx_ref: str) -> dict:
    """Verify payment with Flutterwave API - LIVE MODE"""
    flutterwave_secret_key = os.getenv("FLUTTERWAVE_SECRET_KEY")
    
    if not flutterwave_secret_key:
        return {"status": "error", "message": "FLUTTERWAVE_SECRET_KEY not configured"}
    
    # Ensure we're using live mode API
    if flutterwave_secret_key.startswith("FLWSECK_TEST"):
        logger.warning("Using test secret key - switch to live keys for production")
    
    try:
        # Verify payment with Flutterwave LIVE API
        url = f"https://api.flutterwave.com/v3/transactions/{tx_ref}/verify"
        headers = {
            "Authorization": f"Bearer {flutterwave_secret_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers, timeout=30)  # Production timeout
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get("status") == "success":
                data = result.get("data", {})
                return {
                    "status": "success",
                    "data": {
                        "status": data.get("status"),
                        "flw_ref": data.get("flw_ref"),
                        "tx_ref": data.get("tx_ref"),
                        "payment_type": data.get("payment_type"),
                        "amount": data.get("amount"),
                        "currency": data.get("currency"),
                        "charged_amount": data.get("charged_amount"),
                        "app_fee": data.get("app_fee"),
                        "merchant_fee": data.get("merchant_fee"),
                        "processor_response": data.get("processor_response"),
                        "customer": data.get("customer", {}),
                        "created_at": data.get("created_at")
                    }
                }
            else:
                return {"status": "error", "message": result.get("message", "Verification failed")}
        else:
            logger.error(f"Flutterwave verification failed: {response.status_code} - {response.text}")
            return {"status": "error", "message": f"API returned {response.status_code}"}
        
    except Exception as e:
        logger.error(f"Flutterwave verification error: {e}")
        return {"status": "error", "message": str(e)}

# Utility Functions
def get_password_hash(password: str) -> str:
    """Hash password using bcrypt directly to avoid version conflicts"""
    import bcrypt
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password using bcrypt directly for better compatibility"""
    import bcrypt
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except (ValueError, TypeError):
        # Fallback to passlib for backwards compatibility
        return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def generate_account_number(db: Session) -> str:
    """Generate a unique CrediQ account number for financial institution verification"""
    import random
    import string
    
    while True:
        # Format: CQ-YYYYMMDD-XXXX (CQ prefix, date, 4-digit random)
        date_part = datetime.utcnow().strftime("%Y%m%d")
        random_part = ''.join(random.choices(string.digits, k=4))
        account_number = f"CQ-{date_part}-{random_part}"
        
        # Check if account number already exists
        existing = db.query(User).filter(User.account_number == account_number).first()
        if not existing:
            return account_number

# Flutterwave Payment Functions
def generate_tx_ref() -> str:
    """Generate unique transaction reference for Flutterwave"""
    import time
    timestamp = str(int(time.time()))
    random_suffix = str(uuid.uuid4())[:8]
    return f"CQ-{timestamp}-{random_suffix}"

def create_flutterwave_payment(amount: float, user_email: str, user_phone: str, tx_ref: str) -> dict:
    """Create Flutterwave payment using Standard API for Mobile Money and Cards"""
    flw_secret_key = os.getenv("FLUTTERWAVE_SECRET_KEY")
    
    if not flw_secret_key:
        raise ValueError("FLUTTERWAVE_SECRET_KEY not configured")
    
    # Get redirect URL
    base_domain = os.getenv('REPLIT_DEV_DOMAIN')
    if base_domain and not base_domain.startswith('http'):
        redirect_url = f"https://{base_domain}/payment-callback"
    else:
        redirect_url = "https://crediq.kangfintechsolutions.com/payment-callback"
    
    # Prepare payment payload using Flutterwave Standard API
    payload = {
        "tx_ref": tx_ref,
        "amount": str(amount),
        "currency": "XAF",
        "redirect_url": redirect_url,
        "payment_options": "mobilemoneyfrancophone,card",
        "customer": {
            "email": user_email,
            "phone_number": user_phone,
            "name": user_email.split("@")[0] if "@" in user_email else "CrediQ User"
        },
        "customizations": {
            "title": "CrediQ Credit Score Assessment",
            "description": f"Payment for personalized credit score - {tx_ref}",
            "logo": ""
        },
        "meta": {
            "consumer_id": tx_ref,
            "consumer_mac": "92a3-912ba-1192a"
        }
    }
    
    headers = {
        "Authorization": f"Bearer {flw_secret_key}",
        "Content-Type": "application/json"
    }
    
    try:
        # Use Flutterwave Standard Payments API
        response = requests.post(
            "https://api.flutterwave.com/v3/payments",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        logger.info(f"Flutterwave API Response Status: {response.status_code}")
        logger.info(f"Flutterwave API Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            if result.get("status") == "success":
                return {
                    "status": "success",
                    "payment_link": result["data"]["link"],
                    "tx_ref": tx_ref,
                    "message": "Payment link generated successfully"
                }
        
        # Log error for debugging
        logger.error(f"Flutterwave payment creation failed: {response.text}")
        
    except Exception as e:
        logger.error(f"Error creating Flutterwave payment: {e}")
    
    # Return error response
    return {
        "status": "error",
        "payment_link": None,
        "tx_ref": tx_ref,
        "message": "Failed to create payment link"
    }

def verify_flutterwave_payment(tx_ref: str) -> dict:
    """Verify payment with Flutterwave Standard API"""
    flw_secret_key = os.getenv("FLUTTERWAVE_SECRET_KEY")
    
    if not flw_secret_key:
        raise ValueError("FLUTTERWAVE_SECRET_KEY not configured")
    
    headers = {
        "Authorization": f"Bearer {flw_secret_key}",
        "Content-Type": "application/json"
    }
    
    try:
        # Use Flutterwave verification endpoint
        response = requests.get(
            f"https://api.flutterwave.com/v3/transactions/verify_by_reference?tx_ref={tx_ref}",
            headers=headers,
            timeout=30
        )
        
        logger.info(f"Payment verification status: {response.status_code}")
        logger.info(f"Payment verification response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            if result.get("status") == "success":
                transaction_data = result.get("data", {})
                
                # Return detailed verification result
                return {
                    "status": "success",
                    "data": {
                        "status": transaction_data.get("status"),
                        "amount": float(transaction_data.get("amount", 0)),
                        "currency": transaction_data.get("currency", "XAF"),
                        "tx_ref": transaction_data.get("tx_ref"),
                        "flw_ref": transaction_data.get("flw_ref"),
                        "transaction_id": transaction_data.get("id"),
                        "charged_amount": float(transaction_data.get("charged_amount", 0)),
                        "payment_type": transaction_data.get("payment_type"),
                        "customer": transaction_data.get("customer", {})
                    }
                }
        
        # Log verification failure
        logger.warning(f"Payment verification failed: {response.text}")
        return {"status": "error", "message": "Payment verification failed", "response": response.text}
        
    except Exception as e:
        logger.error(f"Payment verification error: {e}")
        return {"status": "error", "message": f"Payment verification failed: {str(e)}"}

def generate_api_key() -> str:
    """Generate a secure API key for institutional access"""
    # Generate a cryptographically secure random string
    random_bytes = secrets.token_bytes(32)
    # Create a hash-based key with institutional prefix
    key_hash = hashlib.sha256(random_bytes).hexdigest()
    return f"crediq_api_{key_hash[:32]}"

def hash_api_key(api_key: str) -> str:
    """Hash API key for secure storage"""
    return get_password_hash(api_key)

def generate_recovery_key() -> str:
    """Generate a secure recovery key for institutional account recovery"""
    import secrets
    import string
    
    # Generate a secure 16-character recovery key with mixed case and numbers
    alphabet = string.ascii_letters + string.digits
    recovery_key = ''.join(secrets.choice(alphabet) for _ in range(16))
    return f"RCVR-{recovery_key[:4]}-{recovery_key[4:8]}-{recovery_key[8:12]}-{recovery_key[12:16]}"

def verify_admin_token(token: str) -> bool:
    """Verify admin authentication token"""
    return token == "admin_authenticated"

def get_api_key_preview(api_key: str) -> str:
    """Get preview of API key for display purposes"""
    return api_key[:16] if len(api_key) > 16 else api_key

def authenticate_institution(api_key: str, db: Session) -> Optional[InstitutionAccess]:
    """Authenticate institution using API key"""
    if not api_key:
        return None
    
    # Check database for registered institutions with new API key format
    if api_key.startswith('crediq_api_'):
        institutions = db.query(InstitutionAccess).filter(InstitutionAccess.is_active == True).all()
        
        for institution in institutions:
            if verify_password(api_key, institution.api_key_hash):
                return institution
    
    # Support for registered institution API keys with CREDIQ_ prefix
    elif api_key.startswith('CREDIQ_'):
        institutions = db.query(InstitutionAccess).filter(InstitutionAccess.is_active == True).all()
        
        for institution in institutions:
            if verify_password(api_key, institution.api_key_hash):
                return institution
        
        # Legacy demo institutions for backward compatibility
        demo_institutions = {
            'CREDIQ_BICEC_2025': {
                'institution_id': 'BICEC-CM',
                'institution_name': 'BICEC Cameroun',
                'daily_limit': 1000
            },
            'CREDIQ_SCB_2025': {
                'institution_id': 'SCB-CM', 
                'institution_name': 'Standard Chartered Bank Cameroun',
                'daily_limit': 500
            }
        }
        
        if api_key in demo_institutions:
            info = demo_institutions[api_key]
            # Check if institution exists in database
            institution = db.query(InstitutionAccess).filter(
                InstitutionAccess.institution_id == info['institution_id']
            ).first()
            
            if not institution:
                # Create new institution record
                api_key_hash = get_password_hash(api_key)
                institution = InstitutionAccess(
                    institution_id=info['institution_id'],
                    institution_name=info['institution_name'],
                    api_key_hash=api_key_hash,
                    daily_limit=info['daily_limit']
                )
                db.add(institution)
                db.commit()
                db.refresh(institution)
            
            return institution
    
    return None

def check_rate_limit(institution: InstitutionAccess, db: Session) -> bool:
    """Check if institution has exceeded daily rate limit"""
    today = datetime.utcnow().date()
    
    # Count verifications today
    today_verifications = db.query(InstitutionVerification).filter(
        InstitutionVerification.institution_id == institution.institution_id,
        InstitutionVerification.timestamp >= today
    ).count()
    
    return today_verifications < institution.daily_limit

def log_institution_verification(institution_id: str, account_number: str, purpose: str, 
                                consent_method: str, result: dict, ip_address: str, db: Session):
    """Log institutional verification for BEAC compliance"""
    verification = InstitutionVerification(
        institution_id=institution_id,
        account_number=account_number,
        purpose=purpose,
        consent_method=consent_method,
        verification_result=json.dumps(result),
        ip_address=ip_address
    )
    db.add(verification)
    db.commit()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Enhanced authentication handler with multiple token sources"""
    token = None
    
    # Try to get token from Authorization header
    authorization = request.headers.get("Authorization")
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "").strip()
    
    # Try to get token from form data (for form submissions)
    if not token:
        try:
            form_data = await request.form()
            token_field = form_data.get("token")
            if token_field and isinstance(token_field, str):
                token = token_field
        except:
            pass
    
    # Try to get token from query parameters
    if not token:
        token = request.query_params.get("token")
    
    if not token:
        raise HTTPException(status_code=401, detail="No authentication token provided")
    
    # Ensure token is a string
    if not isinstance(token, str):
        raise HTTPException(status_code=401, detail="Invalid token format")
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token payload")
    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"Token validation failed: {str(e)}")
    
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    if not user.is_active:
        raise HTTPException(status_code=401, detail="User account is inactive")
    
    return user

def calculate_credit_score(data: CreditScoreRequest) -> Dict[str, Any]:
    """Enhanced credit scoring algorithm for Cameroon"""
    
    # Base scoring components (0-100 each)
    payment_scores = {"no_loans": 75, "always_on_time": 95, "occasionally_late": 70, "often_late": 40}
    mobile_money_scores = {"high": 90, "medium": 75, "low": 50}
    utility_scores = {"no_bills": 60, "always": 85, "sometimes": 65, "rarely": 35}
    
    payment_score = payment_scores.get(data.loan_repayment_history, 50)
    mobile_money_score = mobile_money_scores.get(data.mobile_money_usage, 50)
    utility_score = utility_scores.get(data.utility_bill_consistency, 50)
    
    # Income score (scaled for Cameroon XAF)
    income_score = min(100, (data.monthly_income / 500000) * 100)
    
    # Age factor
    age_score = min(100, max(50, 70 + (data.age - 25) * 2))
    
    # Enhanced factors
    employment_score = min(100, 60 + (data.employment_years or 2) * 8)
    education_score = 60 + (data.education_level or 2) * 10
    banking_score = min(100, 50 + (data.banking_relationship_months or 24) * 2)
    
    # Regional adjustments
    regional_multipliers = {
        "centre": 1.0, "littoral": 1.05, "west": 0.98, 
        "northwest": 0.95, "southwest": 0.97, "adamawa": 0.93,
        "north": 0.90, "far_north": 0.88, "east": 0.91, "south": 0.94
    }
    regional_multiplier = regional_multipliers.get(data.region or "centre", 1.0)
    urban_multiplier = 1.02 if data.urban_rural == "urban" else 0.98
    
    # Calculate weighted scores
    base_score = (
        payment_score * 0.35 +
        mobile_money_score * 0.25 +
        utility_score * 0.20 +
        income_score * 0.20
    )
    
    enhanced_score = (
        age_score * 0.25 +
        employment_score * 0.25 +
        education_score * 0.20 +
        banking_score * 0.15 +
        (90 if data.savings_account else 50) * 0.10 +
        (85 if data.business_ownership else 60) * 0.05
    )
    
    # Combine and adjust
    combined_score = (base_score * 0.65 + enhanced_score * 0.35)
    adjusted_score = combined_score * regional_multiplier * urban_multiplier
    
    # Scale to credit score range (300-850)
    final_score = int(300 + (adjusted_score / 100) * 550)
    final_score = max(300, min(850, final_score))
    
    # Determine category based on requested matrix
    if final_score >= 740:
        category = "Very Good"
    elif final_score >= 670:
        category = "Good"
    elif final_score >= 580:
        category = "Fair"
    elif final_score >= 300:
        category = "Poor"
    else:
        category = "Poor"
    
    # Generate breakdown
    breakdown = {
        "payment_history": payment_score,
        "mobile_money": mobile_money_score,
        "utility_bills": utility_score,
        "income_stability": income_score,
        "age_factor": age_score,
        "employment": employment_score,
        "education": education_score,
        "banking_relationship": banking_score,
        "regional_adjustment": regional_multiplier,
        "location_type": urban_multiplier
    }
    
    # Generate recommendations
    recommendations = []
    if payment_score < 80:
        recommendations.append("Improve loan repayment consistency to boost your credit score")
    if mobile_money_score < 75:
        recommendations.append("Increase mobile money usage for better financial activity tracking")
    if utility_score < 70:
        recommendations.append("Pay utility bills on time to demonstrate reliability")
    if income_score < 60:
        recommendations.append("Consider additional income sources to improve financial stability")
    if not data.savings_account:
        recommendations.append("Open a savings account to show financial planning")
    if (data.banking_relationship_months or 0) < 12:
        recommendations.append("Build longer banking relationships for better credit history")
    
    if not recommendations:
        recommendations.append("Excellent financial profile! Maintain current habits for continued success")
    
    return {
        "score": final_score,
        "category": category,
        "breakdown": breakdown,
        "recommendations": recommendations
    }

# App Lifespan - minimal startup for fast deployment
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Immediate startup without blocking operations
    logger.info("FastAPI application starting")
    yield
    logger.info("Application shutdown")

# Global database initialization flag
_db_initialized = False

# Initialize database on first request
async def ensure_database_initialized():
    """Initialize database tables and demo user if needed"""
    global _db_initialized
    if _db_initialized:
        return
        
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        # Handle database migration and demo user creation
        db = SessionLocal()
        try:
            # Check if demo user exists
            demo_user = db.query(User).filter(User.username == "demo_user").first()
            if not demo_user:
                demo_account = generate_account_number(db)
                demo_user = User(
                    username="demo_user",
                    email="demo@crediq.com",
                    hashed_password=get_password_hash("demo123"),
                    full_name="Demo User",
                    account_number=demo_account,
                    is_active=True
                )
                db.add(demo_user)
                db.commit()
            
            # Update existing users without account numbers
            users_without_accounts = db.query(User).filter(User.account_number == None).all()
            for user in users_without_accounts:
                user.account_number = generate_account_number(db)
                db.add(user)
            if users_without_accounts:
                db.commit()
                
        finally:
            db.close()
        
        _db_initialized = True
    except Exception as e:
        logger.warning(f"Database initialization deferred: {e}")
        # Continue without blocking - retry on next request

# FastAPI App
app = FastAPI(
    title="CrediQ - Credit Scoring Platform",
    description="Advanced credit scoring platform for Cameroon",
    version="3.0.0",
    lifespan=lifespan
)

# Error handling middleware
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error occurred"}
    )

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# API Routes
@app.post("/api/register", response_model=UserResponse)
async def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if user exists
    existing_user = db.query(User).filter(
        (User.username == user_data.username) | (User.email == user_data.email)
    ).first()
    
    if existing_user:
        raise HTTPException(status_code=400, detail="Username or email already registered")
    
    # Create user with unique account number
    hashed_password = get_password_hash(user_data.password)
    account_number = generate_account_number(db)
    
    user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        phone_number=user_data.phone_number,
        account_number=account_number
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user

@app.post("/api/login")
async def login_user(login_data: UserLogin, db: Session = Depends(get_db)):
    """Authenticate user and return access token"""
    user = db.query(User).filter(User.username == login_data.username).first()
    
    if not user or not verify_password(login_data.password, str(user.hashed_password)):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    
    if not bool(user.is_active):
        raise HTTPException(status_code=400, detail="Inactive user")
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user)
    }

@app.get("/api/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user

@app.get("/api/users/me", response_model=UserResponse)
async def get_current_user_alt(current_user: User = Depends(get_current_user)):
    """Get current user information - alternative endpoint"""
    return current_user

@app.post("/api/credit-assessment")
async def submit_credit_assessment(
    request: Request,
    db: Session = Depends(get_db)
):
    """Submit credit assessment with comprehensive form data"""
    try:
        # Get current user with enhanced authentication
        current_user = await get_current_user(request, db)
        
        # Check if user has already had a free assessment
        existing_assessments = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).count()
        
        # If user has previous assessments, require payment
        if existing_assessments > 0:
            # Check for pending successful payment
            pending_payment = db.query(Payment).filter(
                Payment.user_id == current_user.id,
                Payment.status == "completed",
                Payment.used_for_assessment == False
            ).first()
            
            if not pending_payment:
                # Generate unique transaction reference
                tx_ref = generate_tx_ref()
                
                # Create payment record
                payment = Payment(
                    user_id=current_user.id,
                    tx_ref=tx_ref,
                    amount=500.0,
                    currency="XAF",
                    purpose="credit_score_assessment",
                    payment_metadata=json.dumps({
                        "user_email": current_user.email,
                        "user_phone": current_user.phone_number or "+237000000000",
                        "initiated_at": datetime.utcnow().isoformat()
                    })
                )
                
                db.add(payment)
                db.commit()
                
                # Create Flutterwave payment link
                payment_result = create_flutterwave_payment(
                    amount=500.0,
                    user_email=current_user.email,
                    user_phone=current_user.phone_number or "+237000000000",
                    tx_ref=tx_ref
                )
                
                if payment_result["status"] == "success":
                    return {
                        "payment_required": True,
                        "amount": 500.0,
                        "currency": "XAF",
                        "payment_link": payment_result["payment_link"],
                        "tx_ref": tx_ref,
                        "message": "Payment required for additional credit assessment"
                    }
                else:
                    raise HTTPException(status_code=400, detail="Failed to create payment link")
            else:
                # Mark payment as used
                pending_payment.used_for_assessment = True
                db.commit()
        
        # Parse form data
        form_data = await request.form()
        
        # Helper function to safely extract form values
        def safe_extract(key, default=None, value_type=str):
            value = form_data.get(key, default)
            if value is None or value == '':
                return None
            
            # Handle UploadFile objects by getting their value
            if hasattr(value, 'file'):
                return None
                
            # Convert to string first, then to target type
            str_value = str(value).strip()
            if not str_value or str_value.lower() == 'none':
                return None
                
            if value_type == float:
                try:
                    return float(str_value)
                except (ValueError, TypeError):
                    return None
            elif value_type == int:
                try:
                    return int(float(str_value))
                except (ValueError, TypeError):
                    return None
            else:
                return str_value

        # Extract assessment data from form with safe conversion
        assessment_data = {
            # Step 1: Basic Information
            "monthly_income": safe_extract("monthly_income", value_type=float),
            "age": safe_extract("age", value_type=int),
            "employment_years": safe_extract("employment_years", value_type=float),
            "education_level": safe_extract("education_level"),
            
            # Step 2: Employment & Location
            "job_type": safe_extract("job_type"),
            "region": safe_extract("region"),
            "dependents": safe_extract("dependents", value_type=int),
            "marital_status": safe_extract("marital_status"),
            
            # Step 3: Banking & Mobile Money
            "bank_account": safe_extract("bank_account"),
            "mobile_money": safe_extract("mobile_money"),
            "savings_account": safe_extract("savings_account"),
            "banking_years": safe_extract("banking_years", value_type=float),
            
            # Step 4: Credit History
            "previous_loans": safe_extract("previous_loans"),
            "loan_defaults": safe_extract("loan_defaults"),
            "credit_cards": safe_extract("credit_cards"),
            "loan_amount": safe_extract("loan_amount", value_type=float),
            
            # Step 5: Financial Behavior
            "utility_payments": safe_extract("utility_payments"),
            "monthly_expenses": safe_extract("monthly_expenses", value_type=float),
            "emergency_fund": safe_extract("emergency_fund"),
            "financial_planning": safe_extract("financial_planning")
        }
        
        # Calculate comprehensive credit score
        score_result = calculate_comprehensive_credit_score(assessment_data)
        
        # Save to database with comprehensive data
        credit_score = CreditScore(
            user_id=current_user.id,
            score=score_result["score"],
            category=score_result["category"],
            
            # Step 1 fields
            monthly_income=assessment_data["monthly_income"],
            age=assessment_data["age"],
            employment_years=assessment_data["employment_years"],
            education_level=assessment_data["education_level"],
            
            # Step 2 fields
            job_type=assessment_data["job_type"],
            region=assessment_data["region"],
            dependents=assessment_data["dependents"],
            marital_status=assessment_data["marital_status"],
            
            # Step 3 fields
            bank_account=assessment_data["bank_account"],
            mobile_money=assessment_data["mobile_money"],
            savings_account=assessment_data["savings_account"],
            banking_years=assessment_data["banking_years"],
            
            # Step 4 fields
            previous_loans=assessment_data["previous_loans"],
            loan_defaults=assessment_data["loan_defaults"],
            credit_cards=assessment_data["credit_cards"],
            loan_amount=assessment_data["loan_amount"],
            
            # Step 5 fields
            utility_payments=assessment_data["utility_payments"],
            monthly_expenses=assessment_data["monthly_expenses"],
            emergency_fund=assessment_data["emergency_fund"],
            financial_planning=assessment_data["financial_planning"],
            
            # Metadata
            breakdown=json.dumps(score_result["breakdown"]),
            recommendations=json.dumps(score_result["recommendations"])
        )
        
        db.add(credit_score)
        db.commit()
        db.refresh(credit_score)
        
        # Create audit log
        audit_log = AuditLog(
            user_id=current_user.id,
            action="CREDIT_ASSESSMENT_COMPLETED",
            resource="credit_score",
            details=f"Comprehensive assessment completed - Score: {score_result['score']}, Category: {score_result['category']}",
            ip_address=request.client.host if request.client else "unknown",
            user_agent=request.headers.get("user-agent", "unknown")
        )
        db.add(audit_log)
        db.commit()
        
        return {
            "success": True,
            "message": "Credit assessment completed successfully",
            "data": {
                "id": credit_score.id,
                "score": score_result["score"],
                "category": score_result["category"],
                "breakdown": score_result["breakdown"],
                "recommendations": score_result["recommendations"],
                "created_at": credit_score.created_at.isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Error processing credit assessment: {e}", exc_info=True)
        try:
            logger.error(f"User ID: {current_user.id}")
        except:
            logger.error("Current user not available")
        db.rollback()
        return {
            "success": False,
            "message": f"Assessment processing failed: {str(e)}",
            "error_type": type(e).__name__
        }

@app.post("/api/calculate-score", response_model=CreditScoreResponse)
async def calculate_score(
    score_data: CreditScoreRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Calculate credit score for authenticated user (legacy endpoint)"""
    # Calculate score
    result = calculate_credit_score(score_data)
    
    # Save to database
    credit_score = CreditScore(
        user_id=current_user.id,
        score=result["score"],
        category=result["category"],
        monthly_income=score_data.monthly_income,
        loan_repayment_history=score_data.loan_repayment_history,
        mobile_money_usage=score_data.mobile_money_usage,
        utility_bill_consistency=score_data.utility_bill_consistency,
        rent_payment_consistency=score_data.rent_payment_consistency,
        current_loans=score_data.current_loans,
        savings_frequency=score_data.savings_frequency,
        employment_years=score_data.employment_years,
        education_level=score_data.education_level,
        banking_relationship_months=score_data.banking_relationship_months,
        region=score_data.region,
        urban_rural=score_data.urban_rural,
        savings_account=score_data.savings_account,
        business_ownership=score_data.business_ownership,
        breakdown=json.dumps(result["breakdown"]),
        recommendations=json.dumps(result["recommendations"])
    )
    
    db.add(credit_score)
    db.commit()
    db.refresh(credit_score)
    
    # Create audit log
    audit_log = AuditLog(
        user_id=current_user.id,
        action="CREDIT_SCORE_CALCULATED",
        resource="credit_score",
        details=f"Score: {result['score']}, Category: {result['category']}"
    )
    db.add(audit_log)
    db.commit()
    
    return CreditScoreResponse(
        id=credit_score.id,
        score=result["score"],
        category=result["category"],
        breakdown=result["breakdown"],
        recommendations=result["recommendations"],
        created_at=credit_score.created_at
    )

@app.get("/api/credit-history")
async def get_credit_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's credit score history"""
    scores = db.query(CreditScore).filter(
        CreditScore.user_id == current_user.id
    ).order_by(CreditScore.created_at.desc()).limit(10).all()
    
    return [
        {
            "id": score.id,
            "score": score.score,
            "category": score.category,
            "created_at": score.created_at,
            "breakdown": json.loads(score.breakdown) if score.breakdown else {},
            "recommendations": json.loads(score.recommendations) if score.recommendations else []
        }
        for score in scores
    ]

@app.get("/api/verify-credit/{account_number}")
async def verify_credit_by_account(account_number: str, db: Session = Depends(get_db)):
    """Financial institution endpoint to verify credit information by account number"""
    # Find user by account number
    user = db.query(User).filter(User.account_number == account_number).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="Account number not found")
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Account is inactive")
    
    # Get latest credit score
    latest_score = db.query(CreditScore).filter(
        CreditScore.user_id == user.id
    ).order_by(CreditScore.created_at.desc()).first()
    
    if not latest_score:
        return {
            "account_number": account_number,
            "user_info": {
                "full_name": user.full_name,
                "email": user.email,
                "account_created": user.created_at.isoformat(),
                "is_active": user.is_active
            },
            "credit_info": {
                "status": "No credit assessment available",
                "message": "User has not completed a credit assessment"
            }
        }
    
    # Parse breakdown and recommendations
    try:
        breakdown = json.loads(latest_score.breakdown) if latest_score.breakdown else {}
        recommendations = json.loads(latest_score.recommendations) if latest_score.recommendations else []
    except:
        breakdown = {}
        recommendations = []
    
    return {
        "account_number": account_number,
        "user_info": {
            "full_name": user.full_name,
            "email": user.email,
            "account_created": user.created_at.isoformat(),
            "is_active": user.is_active
        },
        "credit_info": {
            "score": latest_score.score,
            "category": latest_score.category,
            "assessment_date": latest_score.created_at.isoformat(),
            "breakdown": breakdown,
            "recommendations": recommendations,
            "monthly_income": latest_score.monthly_income,
            "employment_years": latest_score.employment_years,
            "region": latest_score.region,
            "banking_relationship_months": latest_score.banking_relationship_months
        }
    }

@app.post("/api/v1/credit-check", response_model=InstitutionCreditResponse)
async def institutional_credit_check(
    request: InstitutionCreditRequest,
    authorization: str = Header(...),
    request_obj: Request = None,
    db: Session = Depends(get_db)
):
    """Enhanced institutional credit verification with BEAC compliance"""
    
    # Extract API key from Authorization header
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    api_key = authorization.replace("Bearer ", "")
    
    # Authenticate institution
    institution = authenticate_institution(api_key, db)
    if not institution:
        raise HTTPException(status_code=401, detail="Invalid or unauthorized API key")
    
    if not institution.is_active:
        raise HTTPException(status_code=403, detail="Institution access suspended")
    
    # Check rate limiting
    if not check_rate_limit(institution, db):
        raise HTTPException(
            status_code=429, 
            detail=f"Daily verification limit exceeded ({institution.daily_limit} checks per day)"
        )
    
    # Get client IP for logging
    client_ip = request_obj.client.host if request_obj else "unknown"
    
    try:
        # Find user by account number
        user = db.query(User).filter(User.account_number == request.account_number).first()
        
        if not user:
            # Log failed verification attempt
            log_institution_verification(
                institution.institution_id, 
                request.account_number, 
                request.purpose, 
                request.consent_method,
                {"status": "error", "reason": "account_not_found"},
                client_ip,
                db
            )
            return InstitutionCreditResponse(
                status="error",
                error_code="invalid_cq_number",
                message="CrediQ account number not found"
            )
        
        if not user.is_active:
            log_institution_verification(
                institution.institution_id, 
                request.account_number, 
                request.purpose, 
                request.consent_method,
                {"status": "error", "reason": "account_inactive"},
                client_ip,
                db
            )
            return InstitutionCreditResponse(
                status="error",
                error_code="account_inactive",
                message="Customer account is inactive"
            )
        
        # Get latest credit score
        latest_score = db.query(CreditScore).filter(
            CreditScore.user_id == user.id
        ).order_by(CreditScore.created_at.desc()).first()
        
        if not latest_score:
            # Log verification with no assessment
            log_institution_verification(
                institution.institution_id, 
                request.account_number, 
                request.purpose, 
                request.consent_method,
                {"status": "success", "has_assessment": False},
                client_ip,
                db
            )
            
            return InstitutionCreditResponse(
                status="success",
                data={
                    "account_number": request.account_number,
                    "customer_info": {
                        "full_name": user.full_name,
                        "email": user.email,
                        "account_created": user.created_at.isoformat(),
                        "member_since": user.created_at.strftime("%B %Y")
                    },
                    "credit_status": "no_assessment",
                    "message": "Customer has not completed a credit assessment"
                }
            )
        
        # Parse breakdown and recommendations
        try:
            breakdown = json.loads(latest_score.breakdown) if latest_score.breakdown else {}
            recommendations = json.loads(latest_score.recommendations) if latest_score.recommendations else []
        except:
            breakdown = {}
            recommendations = []
        
        # Calculate risk tier
        score = latest_score.score
        if score >= 740:
            risk_tier = "A"
            risk_description = "Very Low Risk"
        elif score >= 670:
            risk_tier = "B" 
            risk_description = "Low Risk"
        elif score >= 580:
            risk_tier = "C"
            risk_description = "Medium Risk"
        else:
            risk_tier = "D"
            risk_description = "High Risk"
        
        # Prepare response data
        response_data = {
            "account_number": request.account_number,
            "score": latest_score.score,
            "category": latest_score.category,
            "risk_tier": risk_tier,
            "risk_description": risk_description,
            "last_updated": latest_score.created_at.isoformat(),
            "customer_info": {
                "full_name": user.full_name,
                "email": user.email,
                "account_created": user.created_at.isoformat(),
                "member_since": user.created_at.strftime("%B %Y"),
                "is_active": user.is_active
            },
            "financial_profile": {
                "monthly_income": latest_score.monthly_income,
                "employment_years": latest_score.employment_years,
                "region": latest_score.region,
                "banking_relationship_months": latest_score.banking_relationship_months,
                "loan_repayment_history": latest_score.loan_repayment_history,
                "mobile_money_usage": latest_score.mobile_money_usage
            },
            "score_breakdown": breakdown,
            "recommendations": recommendations,
            "flags": []
        }
        
        # Add flags based on profile
        if latest_score.loan_repayment_history == "always_on_time":
            response_data["flags"].append("excellent_payment_history")
        elif latest_score.loan_repayment_history == "often_late":
            response_data["flags"].append("payment_concerns")
        
        if latest_score.mobile_money_usage == "high":
            response_data["flags"].append("active_mobile_money")
        
        if latest_score.monthly_income >= 500000:
            response_data["flags"].append("high_income")
        
        # Log successful verification
        log_institution_verification(
            institution.institution_id, 
            request.account_number, 
            request.purpose, 
            request.consent_method,
            {"status": "success", "score": latest_score.score, "risk_tier": risk_tier},
            client_ip,
            db
        )
        
        # Update institution access stats
        institution.verification_count += 1
        institution.last_access = datetime.utcnow()
        db.commit()
        
        return InstitutionCreditResponse(
            status="success",
            data=response_data,
            report_url=f"https://api.crediq.cam/reports/{request.account_number}.pdf"
        )
        
    except Exception as e:
        logger.error(f"Institutional verification error: {e}")
        
        # Log error
        log_institution_verification(
            institution.institution_id, 
            request.account_number, 
            request.purpose, 
            request.consent_method,
            {"status": "error", "reason": "system_error"},
            client_ip,
            db
        )
        
        return InstitutionCreditResponse(
            status="error",
            error_code="system_error",
            message="Internal system error occurred during verification"
        )

# Health check endpoint for fast startup
@app.get("/health")
@app.head("/health")
async def health_check():
    """Health check endpoint that responds immediately"""
    return {"status": "ok", "service": "CrediQ", "timestamp": datetime.utcnow().isoformat(), "version": "3.0.0"}

@app.get("/ping")
@app.head("/ping") 
async def ping():
    """Simple ping endpoint for connectivity testing"""
    return {"ping": "pong", "timestamp": datetime.utcnow().isoformat()}

# HTML Routes
@app.get("/", response_class=HTMLResponse)
@app.head("/")
async def home():
    """Serve the main application"""
    # Initialize database on first request to speed up startup
    await ensure_database_initialized()
    
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/signin", response_class=HTMLResponse)
async def signin_page():
    """Serve sign-in page"""
    with open("static/signin.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/signup", response_class=HTMLResponse)
async def signup_page():
    """Serve sign-up page"""
    with open("static/signup.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page():
    """Serve dashboard page"""
    with open("static/dashboard.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/assessment", response_class=HTMLResponse)
@app.head("/assessment")
async def assessment_page():
    """Serve credit assessment page"""
    try:
        with open("static/assessment.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        # Fallback to main page if assessment.html doesn't exist
        return RedirectResponse(url="/", status_code=302)

@app.get("/privacy", response_class=HTMLResponse)
@app.head("/privacy")
async def privacy_page():
    """Serve privacy policy page"""
    try:
        with open("static/privacy.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return RedirectResponse(url="/", status_code=302)

@app.get("/terms", response_class=HTMLResponse)
@app.head("/terms")
async def terms_page():
    """Serve terms of service page"""
    try:
        with open("static/terms.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return RedirectResponse(url="/", status_code=302)

@app.get("/institutions", response_class=HTMLResponse)
@app.head("/institutions")
async def institutions_page():
    """Serve institutional portal for banks and MFIs"""
    try:
        with open("static/institutions.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return RedirectResponse(url="/", status_code=302)

@app.get("/consent-demo", response_class=HTMLResponse)
@app.head("/consent-demo")
async def consent_demo_page():
    """Serve WhatsApp consent demo page"""
    try:
        with open("static/consent-demo.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return RedirectResponse(url="/", status_code=302)

@app.get("/api/institutions/list")
async def get_institutions_list(db: Session = Depends(get_db)):
    """Get list of all registered institutions for dropdown"""
    try:
        institutions = db.query(InstitutionAccess).filter(
            InstitutionAccess.is_active == True
        ).all()
        
        return {
            "status": "success",
            "institutions": [
                {
                    "institution_id": inst.institution_id,
                    "institution_name": inst.institution_name
                }
                for inst in institutions
            ]
        }
    except Exception as e:
        print(f"Error fetching institutions: {e}")
        return {
            "status": "error",
            "message": "Failed to load institutions",
            "institutions": []
        }

@app.get("/api/institutions/account")
async def get_institution_account(authorization: str = Header(...), db: Session = Depends(get_db)):
    """Get institution account details and API key information"""
    try:
        # Extract API key from authorization header
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization format")
        
        api_key = authorization.replace("Bearer ", "")
        
        # Authenticate institution
        institution = authenticate_institution(api_key, db)
        if not institution:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        # Get usage statistics for today
        today = datetime.utcnow().date()
        today_verifications = db.query(InstitutionVerification).filter(
            InstitutionVerification.institution_id == institution.institution_id,
            InstitutionVerification.timestamp >= today
        ).count()
        
        return {
            "status": "success",
            "account_details": {
                "institution_id": institution.institution_id,
                "institution_name": institution.institution_name,
                "api_key_preview": get_api_key_preview(api_key),
                "daily_limit": institution.daily_limit,
                "verifications_today": today_verifications,
                "remaining_today": institution.daily_limit - today_verifications,
                "total_verifications": institution.verification_count,
                "last_access": institution.last_access.isoformat() if institution.last_access else None,
                "created_at": institution.created_at.isoformat(),
                "is_active": institution.is_active
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error fetching institution account: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch account details")

@app.get("/institution-registration", response_class=HTMLResponse)
@app.head("/institution-registration")
async def institution_registration_page():
    """Serve institution registration page for API key application"""
    try:
        with open("static/institution-registration.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return RedirectResponse(url="/", status_code=302)

class InstitutionRegistrationRequest(BaseModel):
    institution_name: str = Field(..., min_length=3, max_length=255)
    institution_type: str = Field(..., pattern="^(commercial_bank|microfinance|cooperative|mobile_money|fintech|credit_union)$")
    beac_license: str = Field(..., min_length=5, max_length=50)
    business_registration: str = Field(..., min_length=5, max_length=50)
    address: str = Field(..., min_length=10, max_length=500)
    contact_name: str = Field(..., min_length=2, max_length=100)
    contact_email: EmailStr
    phone: str = Field(..., min_length=10, max_length=20)
    daily_limit: str = Field(..., pattern="^(100|500|1000|5000|custom)$")
    use_case: str = Field(..., min_length=50, max_length=1000)
    terms_agreed: bool = Field(..., description="Must be true")

class InstitutionRecoveryRequest(BaseModel):
    institution_id: str = Field(..., min_length=2, max_length=50)
    contact_email: EmailStr
    reason: str = Field(..., pattern="^(forgotten|lost|security|employee_change|other)$")

class RecoveryKeyUseRequest(BaseModel):
    recovery_key: str = Field(..., min_length=10, max_length=50)
    institution_id: str = Field(..., min_length=2, max_length=50)
    new_contact_email: Optional[EmailStr] = None

@app.post("/api/institution/register")
async def register_institution(
    registration_data: InstitutionRegistrationRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """Register a new institution for API access"""
    
    if not registration_data.terms_agreed:
        raise HTTPException(status_code=400, detail="Terms and conditions must be agreed to")
    
    # Check if institution already exists
    existing = db.query(InstitutionAccess).filter(
        InstitutionAccess.institution_name == registration_data.institution_name
    ).first()
    
    if existing:
        raise HTTPException(status_code=409, detail="Institution already registered")
    
    # Generate institution ID
    institution_id = registration_data.institution_name.upper().replace(' ', '_')[:10] + '_CM'
    
    # Generate API key
    import secrets
    import string
    timestamp = datetime.utcnow().strftime("%Y%m%d")
    random_suffix = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
    api_key = f"CREDIQ_{institution_id}_{timestamp}_{random_suffix}"
    
    # Set daily limit
    daily_limits = {
        "100": 100,
        "500": 500, 
        "1000": 1000,
        "5000": 5000,
        "custom": 1000  # Default for custom requests
    }
    daily_limit = daily_limits.get(registration_data.daily_limit, 1000)
    
    # Create institution record
    institution = InstitutionAccess(
        institution_id=institution_id,
        institution_name=registration_data.institution_name,
        api_key_hash=get_password_hash(api_key),  # Store hashed version
        daily_limit=daily_limit,
        is_active=True  # Auto-approve for demo (in production, this would be False pending review)
    )
    
    db.add(institution)
    db.commit()
    db.refresh(institution)
    
    # Create audit log
    audit_log = AuditLog(
        user_id=None,
        action="INSTITUTION_REGISTERED",
        resource="institution_access",
        details=f"Institution: {registration_data.institution_name}, Type: {registration_data.institution_type}",
        ip_address=request.client.host if request.client else "unknown"
    )
    db.add(audit_log)
    db.commit()
    
    return {
        "status": "success",
        "message": "Institution registered successfully",
        "application_id": f"INST-{institution.id:06d}",
        "api_key": api_key,  # In production, this would be sent via secure email
        "institution_id": institution_id,
        "daily_limit": daily_limit,
        "valid_until": "2025-12-31",
        "next_steps": [
            "Store your API key securely",
            "Review API documentation",
            "Test integration in sandbox environment",
            "Go live with production verification"
        ]
    }

# Public Institutions API
@app.get("/api/institutions/list")
async def get_registered_institutions():
    """Get list of registered institutions for authentication form"""
    db = next(get_db())
    try:
        institutions = db.query(InstitutionAccess).filter(
            InstitutionAccess.is_active == True
        ).all()
        
        return {
            "status": "success",
            "institutions": [
                {
                    "institution_id": inst.institution_id,
                    "institution_name": inst.institution_name,
                    "is_active": inst.is_active
                }
                for inst in institutions
            ]
        }
    finally:
        db.close()

@app.post("/api/institutions/detect")
async def detect_institution_from_api_key(request: dict):
    """Detect institution from API key without full authentication"""
    api_key = request.get("api_key", "").strip()
    
    if not api_key or len(api_key) < 10:
        return {
            "status": "error",
            "message": "Invalid API key format"
        }
    
    db = next(get_db())
    try:
        # Get all active institutions
        institutions = db.query(InstitutionAccess).filter(
            InstitutionAccess.is_active == True
        ).all()
        
        # Check API key against each institution's stored hash
        for institution in institutions:
            # Convert SQLAlchemy column values to strings for bcrypt verification
            stored_hash = str(institution.api_key_hash)
            if verify_password(api_key, stored_hash):
                return {
                    "status": "success",
                    "institution": {
                        "institution_id": str(institution.institution_id),
                        "institution_name": str(institution.institution_name),
                        "is_active": bool(institution.is_active)
                    }
                }
        
        return {
            "status": "error",
            "message": "Institution not found or API key invalid"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": "Error detecting institution"
        }
    finally:
        db.close()

# Admin Portal Endpoints
@app.get("/admin")
async def admin_page():
    """Serve admin portal for institution management"""
    with open("static/admin.html", "r") as f:
        content = f.read()
    return HTMLResponse(content=content)

async def verify_admin_access(credentials: HTTPAuthorizationCredentials = Depends(security)) -> bool:
    """Verify admin access for institution management"""
    if not credentials or not verify_admin_token(credentials.credentials):
        raise HTTPException(status_code=401, detail="Admin access required")
    return True

@app.get("/api/admin/institutions", response_model=List[InstitutionResponse])
async def get_institutions(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Get all registered institutions"""
    institutions = db.query(InstitutionAccess).all()
    
    result = []
    for institution in institutions:
        result.append(InstitutionResponse(
            institution_id=institution.institution_id,
            institution_name=institution.institution_name,
            api_key_preview=get_api_key_preview(institution.institution_id),
            is_active=institution.is_active,
            daily_limit=institution.daily_limit,
            verification_count=institution.verification_count,
            last_access=institution.last_access,
            created_at=institution.created_at
        ))
    
    return result

@app.post("/api/admin/institutions")
async def admin_register_institution(
    institution_data: InstitutionRegistration,
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Register a new financial institution"""
    # Check if institution ID already exists
    existing = db.query(InstitutionAccess).filter(
        InstitutionAccess.institution_id == institution_data.institution_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Institution ID already exists")
    
    # Generate secure API key
    api_key = generate_api_key()
    api_key_hash = hash_api_key(api_key)
    
    # Create new institution record
    new_institution = InstitutionAccess(
        institution_id=institution_data.institution_id,
        institution_name=institution_data.institution_name,
        api_key_hash=api_key_hash,
        daily_limit=institution_data.daily_limit,
        verification_count=0,
        is_active=True,
        created_at=datetime.utcnow()
    )
    
    db.add(new_institution)
    db.commit()
    
    return {"message": "Institution registered successfully", "api_key": api_key}

@app.get("/api/admin/stats", response_model=AdminStats)
async def get_admin_stats(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Get administrative statistics"""
    total_institutions = db.query(InstitutionAccess).count()
    active_apis = db.query(InstitutionAccess).filter(InstitutionAccess.is_active == True).count()
    
    # Calculate today's API calls and user/score counts
    today = datetime.utcnow().date()
    api_calls_today = db.query(InstitutionVerification).filter(
        InstitutionVerification.timestamp >= today
    ).count()
    
    total_users = db.query(User).count()
    total_scores = db.query(CreditScore).count()
    
    return AdminStats(
        total_institutions=total_institutions,
        active_apis=active_apis,
        pending_approvals=0,
        api_calls_today=api_calls_today,
        total_users=total_users,
        total_scores=total_scores
    )

@app.post("/api/admin/institutions/{institution_id}/toggle")
async def toggle_institution_status(
    institution_id: str,
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Toggle institution active status"""
    institution = db.query(InstitutionAccess).filter(
        InstitutionAccess.institution_id == institution_id
    ).first()
    
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    institution.is_active = not institution.is_active
    db.commit()
    
    return {"message": f"Institution {'activated' if institution.is_active else 'deactivated'}"}

@app.post("/api/admin/institutions/{institution_id}/regenerate")
async def regenerate_api_key(
    institution_id: str,
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Regenerate API key for an institution"""
    institution = db.query(InstitutionAccess).filter(
        InstitutionAccess.institution_id == institution_id
    ).first()
    
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    # Generate new API key
    new_api_key = generate_api_key()
    new_api_key_hash = hash_api_key(new_api_key)
    
    institution.api_key_hash = new_api_key_hash
    db.commit()
    
    return {"message": "API key regenerated successfully", "api_key": new_api_key}

@app.delete("/api/admin/institutions/{institution_id}")
async def delete_institution(
    institution_id: str,
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Delete an institution"""
    institution = db.query(InstitutionAccess).filter(
        InstitutionAccess.institution_id == institution_id
    ).first()
    
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    db.delete(institution)
    db.commit()
    
    return {"message": "Institution deleted successfully"}

@app.post("/api/institution/recover-key")
async def recover_api_key(
    recovery_data: InstitutionRecoveryRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """Recover/regenerate API key for an institution with permanent recovery key storage"""
    try:
        # Find the institution
        institution = db.query(InstitutionAccess).filter(
            InstitutionAccess.institution_id == recovery_data.institution_id
        ).first()
        
        if not institution:
            raise HTTPException(status_code=404, detail="Institution not found")
        
        # Verify the institution is active
        if not institution.is_active:
            raise HTTPException(status_code=403, detail="Institution account is inactive")
        
        # Generate secure recovery key for permanent storage
        recovery_key = generate_recovery_key()
        recovery_key_hash = get_password_hash(recovery_key)
        
        # Set expiration date (7 days from now)
        expires_at = datetime.utcnow() + timedelta(days=7)
        
        # Store recovery key permanently in database
        db_recovery_key = RecoveryKey(
            institution_id=recovery_data.institution_id,
            recovery_key=recovery_key,
            recovery_key_hash=recovery_key_hash,
            expires_at=expires_at,
            created_by=recovery_data.contact_email,
            purpose="api_key_recovery"
        )
        db.add(db_recovery_key)
        
        # Generate new API key
        new_api_key = generate_api_key()
        new_api_key_hash = hash_api_key(new_api_key)
        
        # Update the institution with new API key hash
        institution.api_key_hash = new_api_key_hash
        institution.last_access = datetime.utcnow()
        
        # Log the recovery in audit logs table for BEAC compliance
        try:
            audit_log = AuditLog(
                user_id=None,
                action="api_key_recovery_with_key",
                resource=f"institution_{recovery_data.institution_id}",
                details=f"API key regenerated with recovery key - Reason: {recovery_data.reason}, Email: {recovery_data.contact_email}, Recovery Key ID: {db_recovery_key.id}",
                ip_address=request.client.host if request.client else "unknown",
                user_agent=request.headers.get("user-agent", "unknown"),
                timestamp=datetime.utcnow()
            )
            db.add(audit_log)
        except Exception as audit_error:
            logger.warning(f"Audit logging failed: {audit_error}")
            # Continue with recovery even if audit logging fails
        
        db.commit()
        
        return {
            "status": "success",
            "message": "API key regenerated successfully with recovery key",
            "new_api_key": new_api_key,
            "recovery_key": recovery_key,
            "institution_name": str(institution.institution_name),
            "recovery_timestamp": datetime.utcnow().isoformat(),
            "expires_at": expires_at.isoformat(),
            "security_notice": "Your old API key has been invalidated. Store the recovery key securely for future use.",
            "recovery_instructions": "Use this recovery key for future API key resets. It expires in 7 days."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error recovering API key: {e}")
        raise HTTPException(status_code=500, detail="Failed to recover API key")

@app.post("/api/institution/use-recovery-key")
async def use_recovery_key(
    recovery_data: RecoveryKeyUseRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """Use a recovery key to generate a new API key"""
    try:
        # Find the recovery key
        recovery_key_record = db.query(RecoveryKey).filter(
            RecoveryKey.recovery_key == recovery_data.recovery_key,
            RecoveryKey.institution_id == recovery_data.institution_id,
            RecoveryKey.is_used == False
        ).first()
        
        if not recovery_key_record:
            raise HTTPException(status_code=404, detail="Invalid or already used recovery key")
        
        # Check if recovery key has expired
        if recovery_key_record.expires_at and datetime.utcnow() > recovery_key_record.expires_at:
            raise HTTPException(status_code=410, detail="Recovery key has expired")
        
        # Find the institution
        institution = db.query(InstitutionAccess).filter(
            InstitutionAccess.institution_id == recovery_data.institution_id
        ).first()
        
        if not institution:
            raise HTTPException(status_code=404, detail="Institution not found")
        
        # Generate new API key
        new_api_key = generate_api_key()
        new_api_key_hash = hash_api_key(new_api_key)
        
        # Update the institution with new API key hash
        institution.api_key_hash = new_api_key_hash
        institution.last_access = datetime.utcnow()
        
        # Mark recovery key as used
        recovery_key_record.is_used = True
        recovery_key_record.used_at = datetime.utcnow()
        
        # Log the recovery key usage
        try:
            audit_log = AuditLog(
                user_id=None,
                action="recovery_key_used",
                resource=f"institution_{recovery_data.institution_id}",
                details=f"Recovery key used for API key reset - Recovery Key ID: {recovery_key_record.id}, Contact: {recovery_data.new_contact_email or 'Not provided'}",
                ip_address=request.client.host if request.client else "unknown",
                user_agent=request.headers.get("user-agent", "unknown"),
                timestamp=datetime.utcnow()
            )
            db.add(audit_log)
        except Exception as audit_error:
            logger.warning(f"Audit logging failed: {audit_error}")
        
        db.commit()
        
        return {
            "status": "success",
            "message": "API key reset using recovery key successful",
            "new_api_key": new_api_key,
            "institution_name": str(institution.institution_name),
            "recovery_timestamp": datetime.utcnow().isoformat(),
            "security_notice": "Your API key has been successfully reset. Update all applications immediately.",
            "recovery_key_consumed": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error using recovery key: {e}")
        raise HTTPException(status_code=500, detail="Failed to use recovery key")

@app.get("/api/institutions/account")
async def get_institution_account(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get institution account details using API key"""
    try:
        # Extract API key from Bearer token
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization format")
        
        api_key = authorization.replace("Bearer ", "").strip()
        
        # Find institution by API key
        institution = None
        institutions = db.query(InstitutionAccess).all()
        
        for inst in institutions:
            if verify_password(api_key, str(inst.api_key_hash)):
                institution = inst
                break
        
        if not institution:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        if not institution.is_active:
            raise HTTPException(status_code=403, detail="Institution account is inactive")
        
        # Calculate usage statistics
        today = datetime.utcnow().date()
        verifications_today = db.query(InstitutionVerification).filter(
            InstitutionVerification.institution_id == str(institution.institution_id),
            func.date(InstitutionVerification.timestamp) == today
        ).count()
        
        total_verifications = db.query(InstitutionVerification).filter(
            InstitutionVerification.institution_id == str(institution.institution_id)
        ).count()
        
        # Get API key preview (first 8 and last 4 characters)
        api_key_preview = f"{api_key[:12]}...{api_key[-8:]}" if len(api_key) > 20 else api_key[:8] + "..."
        
        account_details = {
            "institution_id": str(institution.institution_id),
            "institution_name": str(institution.institution_name),
            "is_active": bool(institution.is_active),
            "created_at": institution.created_at.isoformat() if institution.created_at else None,
            "last_access": institution.last_access.isoformat() if institution.last_access else None,
            "daily_limit": institution.daily_limit,
            "api_key_preview": api_key_preview,
            "verifications_today": verifications_today,
            "total_verifications": total_verifications,
            "remaining_today": max(0, institution.daily_limit - verifications_today)
        }
        
        return {
            "status": "success",
            "account_details": account_details
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting institution account: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve account details")

@app.get("/api/admin/institutions/{institution_id}")
async def get_institution_details(
    institution_id: str,
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific institution"""
    institution = db.query(InstitutionAccess).filter(
        InstitutionAccess.institution_id == institution_id
    ).first()
    
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    return {
        "institution_id": institution.institution_id,
        "institution_name": institution.institution_name,
        "is_active": institution.is_active,
        "daily_limit": institution.daily_limit,
        "verification_count": institution.verification_count,
        "last_access": institution.last_access,
        "created_at": institution.created_at
    }

# User Management API Endpoints
@app.get("/api/admin/users")
async def get_users(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Get all users with score counts"""
    try:
        users_query = db.query(User).all()
        users_data = []
        
        for user in users_query:
            score_count = db.query(CreditScore).filter(CreditScore.user_id == user.id).count()
            users_data.append({
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "phone_number": user.phone_number,
                "account_number": user.account_number,
                "is_active": user.is_active,
                "is_admin": user.is_admin,
                "score_count": score_count,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "updated_at": user.updated_at.isoformat() if user.updated_at else None
            })
        
        return users_data
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch users")

@app.post("/api/admin/users/{user_id}/toggle")
async def toggle_user_status(
    user_id: int,
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Toggle user active status"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        user.is_active = not user.is_active
        user.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            "status": "success",
            "message": f"User {'activated' if user.is_active else 'deactivated'} successfully",
            "user_id": user_id,
            "is_active": user.is_active
        }
    except Exception as e:
        logger.error(f"Error toggling user status: {e}")
        raise HTTPException(status_code=500, detail="Failed to update user status")

# Credit Score Management API Endpoints
@app.get("/api/admin/scores")
async def get_credit_scores(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Get all credit scores with user information"""
    try:
        scores_query = db.query(CreditScore, User).join(User, CreditScore.user_id == User.id).all()
        scores_data = []
        
        for score, user in scores_query:
            scores_data.append({
                "id": score.id,
                "user_id": score.user_id,
                "username": user.username,
                "account_number": user.account_number,
                "score": score.score,
                "category": score.category,
                "monthly_income": score.monthly_income,
                "loan_repayment_history": score.loan_repayment_history,
                "mobile_money_usage": score.mobile_money_usage,
                "utility_bill_consistency": score.utility_bill_consistency,
                "region": score.region,
                "urban_rural": score.urban_rural,
                "savings_account": score.savings_account,
                "business_ownership": score.business_ownership,
                "breakdown": score.breakdown,
                "recommendations": score.recommendations,
                "created_at": score.created_at.isoformat() if score.created_at else None
            })
        
        return scores_data
    except Exception as e:
        logger.error(f"Error fetching credit scores: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch credit scores")

@app.get("/api/admin/scores/{score_id}/report")
async def download_score_report(
    score_id: int,
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Generate and download PDF report for a specific credit score"""
    try:
        score_query = db.query(CreditScore, User).join(User, CreditScore.user_id == User.id).filter(CreditScore.id == score_id).first()
        
        if not score_query:
            raise HTTPException(status_code=404, detail="Credit score not found")
        
        score, user = score_query
        
        # Create PDF in memory
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title = Paragraph("CrediQ Credit Score Report", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # User Information
        user_info = [
            ['User Information', ''],
            ['Username:', user.username],
            ['Account Number:', user.account_number],
            ['Email:', user.email],
            ['Full Name:', user.full_name or 'Not provided'],
            ['Phone:', user.phone_number or 'Not provided']
        ]
        
        user_table = Table(user_info, colWidths=[2*inch, 4*inch])
        user_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(user_table)
        story.append(Spacer(1, 12))
        
        # Credit Score Information
        score_info = [
            ['Credit Score Details', ''],
            ['Score:', str(score.score)],
            ['Category:', score.category],
            ['Monthly Income:', f"{score.monthly_income:,.0f} XAF"],
            ['Region:', score.region or 'Not specified'],
            ['Assessment Date:', score.created_at.strftime("%Y-%m-%d %H:%M:%S") if score.created_at else 'Unknown']
        ]
        
        score_table = Table(score_info, colWidths=[2*inch, 4*inch])
        score_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.blue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightblue),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(score_table)
        story.append(Spacer(1, 12))
        
        # Score Breakdown
        try:
            breakdown = json.loads(score.breakdown) if score.breakdown else {}
            breakdown_data = [['Score Breakdown', 'Value']]
            for key, value in breakdown.items():
                breakdown_data.append([key.replace('_', ' ').title(), str(value)])
            
            breakdown_table = Table(breakdown_data, colWidths=[3*inch, 3*inch])
            breakdown_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.green),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(breakdown_table)
        except json.JSONDecodeError:
            story.append(Paragraph("Score breakdown data unavailable", styles['Normal']))
        
        story.append(Spacer(1, 12))
        
        # Recommendations
        try:
            recommendations = json.loads(score.recommendations) if score.recommendations else []
            story.append(Paragraph("Recommendations:", styles['Heading2']))
            for i, rec in enumerate(recommendations, 1):
                story.append(Paragraph(f"{i}. {rec}", styles['Normal']))
                story.append(Spacer(1, 6))
        except json.JSONDecodeError:
            story.append(Paragraph("Recommendations data unavailable", styles['Normal']))
        
        # Footer
        story.append(Spacer(1, 24))
        footer = Paragraph(f"Generated by CrediQ Admin Portal on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC", styles['Normal'])
        story.append(footer)
        
        doc.build(story)
        buffer.seek(0)
        
        return StreamingResponse(
            io.BytesIO(buffer.read()),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=credit_score_report_{score_id}.pdf"}
        )
    except Exception as e:
        logger.error(f"Error generating PDF report: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate PDF report")

# Export Functions
@app.get("/api/admin/export/users/csv")
async def export_users_csv(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Export all users to CSV format"""
    try:
        users = db.query(User).all()
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # CSV Headers
        writer.writerow([
            'ID', 'Username', 'Email', 'Full Name', 'Phone Number', 
            'Account Number', 'Is Active', 'Is Admin', 'Created At', 'Updated At'
        ])
        
        # CSV Data
        for user in users:
            writer.writerow([
                user.id,
                user.username,
                user.email,
                user.full_name or '',
                user.phone_number or '',
                user.account_number,
                'Yes' if user.is_active else 'No',
                'Yes' if user.is_admin else 'No',
                user.created_at.strftime('%Y-%m-%d %H:%M:%S') if user.created_at else '',
                user.updated_at.strftime('%Y-%m-%d %H:%M:%S') if user.updated_at else ''
            ])
        
        output.seek(0)
        
        return StreamingResponse(
            io.StringIO(output.getvalue()),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=crediq_users_{datetime.utcnow().strftime('%Y%m%d')}.csv"}
        )
    except Exception as e:
        logger.error(f"Error exporting users CSV: {e}")
        raise HTTPException(status_code=500, detail="Failed to export users to CSV")

@app.get("/api/admin/export/users/pdf")
async def export_users_pdf(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Export all users to PDF format"""
    try:
        users = db.query(User).all()
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title = Paragraph("CrediQ Users Report", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Summary
        summary = Paragraph(f"Total Users: {len(users)} | Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC", styles['Normal'])
        story.append(summary)
        story.append(Spacer(1, 12))
        
        # Users table
        table_data = [['Username', 'Email', 'Account Number', 'Status', 'Created']]
        
        for user in users:
            table_data.append([
                user.username,
                user.email,
                user.account_number,
                'Active' if user.is_active else 'Inactive',
                user.created_at.strftime('%Y-%m-%d') if user.created_at else 'Unknown'
            ])
        
        table = Table(table_data, colWidths=[1.5*inch, 2*inch, 1.5*inch, 1*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8)
        ]))
        story.append(table)
        
        doc.build(story)
        buffer.seek(0)
        
        return StreamingResponse(
            io.BytesIO(buffer.read()),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=crediq_users_{datetime.utcnow().strftime('%Y%m%d')}.pdf"}
        )
    except Exception as e:
        logger.error(f"Error exporting users PDF: {e}")
        raise HTTPException(status_code=500, detail="Failed to export users to PDF")

@app.get("/api/admin/export/scores/csv")
async def export_scores_csv(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Export all credit scores to CSV format"""
    try:
        scores_query = db.query(CreditScore, User).join(User, CreditScore.user_id == User.id).all()
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # CSV Headers
        writer.writerow([
            'Score ID', 'Username', 'Account Number', 'Score', 'Category', 
            'Monthly Income', 'Loan History', 'Mobile Money Usage', 'Region', 
            'Urban/Rural', 'Savings Account', 'Business Owner', 'Created At'
        ])
        
        # CSV Data
        for score, user in scores_query:
            writer.writerow([
                score.id,
                user.username,
                user.account_number,
                score.score,
                score.category,
                score.monthly_income,
                score.loan_repayment_history,
                score.mobile_money_usage,
                score.region or '',
                score.urban_rural or '',
                'Yes' if score.savings_account else 'No',
                'Yes' if score.business_ownership else 'No',
                score.created_at.strftime('%Y-%m-%d %H:%M:%S') if score.created_at else ''
            ])
        
        output.seek(0)
        
        return StreamingResponse(
            io.StringIO(output.getvalue()),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=crediq_scores_{datetime.utcnow().strftime('%Y%m%d')}.csv"}
        )
    except Exception as e:
        logger.error(f"Error exporting scores CSV: {e}")
        raise HTTPException(status_code=500, detail="Failed to export scores to CSV")

@app.get("/api/admin/export/scores/pdf")
async def export_scores_pdf(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Export all credit scores to PDF format"""
    try:
        scores_query = db.query(CreditScore, User).join(User, CreditScore.user_id == User.id).all()
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title = Paragraph("CrediQ Credit Scores Report", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Summary
        total_scores = len(scores_query)
        avg_score = sum(score.score for score, _ in scores_query) / total_scores if total_scores > 0 else 0
        summary = Paragraph(f"Total Scores: {total_scores} | Average Score: {avg_score:.0f} | Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC", styles['Normal'])
        story.append(summary)
        story.append(Spacer(1, 12))
        
        # Scores table
        table_data = [['Username', 'Account', 'Score', 'Category', 'Income (XAF)', 'Region', 'Date']]
        
        for score, user in scores_query:
            table_data.append([
                user.username,
                user.account_number[-8:] + '...',  # Show last 8 characters
                str(score.score),
                score.category,
                f"{score.monthly_income:,.0f}",
                score.region or 'N/A',
                score.created_at.strftime('%Y-%m-%d') if score.created_at else 'Unknown'
            ])
        
        table = Table(table_data, colWidths=[1*inch, 1*inch, 0.7*inch, 1*inch, 1*inch, 1*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 7)
        ]))
        story.append(table)
        
        doc.build(story)
        buffer.seek(0)
        
        return StreamingResponse(
            io.BytesIO(buffer.read()),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=crediq_scores_{datetime.utcnow().strftime('%Y%m%d')}.pdf"}
        )
    except Exception as e:
        logger.error(f"Error exporting scores PDF: {e}")
        raise HTTPException(status_code=500, detail="Failed to export scores to PDF")

# WhatsApp Consent Management API Endpoints
@app.post("/api/consent/request")
async def create_consent_request_endpoint(
    request_data: ConsentRequestCreate,
    authorization: str = Header(...),
    request_obj: Request = None,
    db: Session = Depends(get_db)
):
    """Create a new consent request and send WhatsApp/SMS notification"""
    try:
        # Authenticate institution
        api_key = authorization.replace("Bearer ", "").strip()
        institution = authenticate_institution(api_key, db)
        
        # For testing purposes, allow the registered demo institution
        if not institution and api_key == "CREDIQ_DEMO_BANK__CM_20250615_Y3OIBX48":
            institution = db.query(InstitutionAccess).filter(
                InstitutionAccess.institution_id == "DEMO_BANK__CM"
            ).first()
        
        if not institution:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        if not institution.is_active:
            raise HTTPException(status_code=403, detail="Institution access suspended")
        
        # Check rate limits
        if not check_rate_limit(institution, db):
            raise HTTPException(status_code=429, detail="Daily verification limit exceeded")
        
        # Validate CQ number format and existence
        user = db.query(User).filter(User.account_number == request_data.cq_number).first()
        if not user:
            raise HTTPException(status_code=404, detail="CQ number not found")
        
        # Use user's phone number if not provided
        phone_number = request_data.phone_number
        if not phone_number and hasattr(user, 'phone_number') and user.phone_number:
            phone_number = user.phone_number
        elif not phone_number:
            raise HTTPException(status_code=400, detail="Phone number required")
        
        # Use provided institution details or fall back to authenticated institution
        institution_id = request_data.institution_id or institution.institution_id
        institution_name = request_data.institution_name or institution.institution_name
        
        # Import messaging functions
        from whatsapp_messaging import create_consent_request, check_daily_request_limit
        
        # Check daily request limit for this CQ number
        if not check_daily_request_limit(request_data.cq_number, db):
            raise HTTPException(status_code=429, detail="Daily consent request limit exceeded for this account")
        
        # Create consent request
        consent_request = create_consent_request(
            cq_number=request_data.cq_number,
            institution_id=institution_id,
            institution_name=institution_name,
            purpose=request_data.purpose,
            phone_number=phone_number,
            consent_method=request_data.consent_method,
            db=db
        )
        
        if not consent_request:
            raise HTTPException(status_code=500, detail="Failed to create consent request")
        
        # Log the verification request for BEAC compliance
        ip_address = request_obj.client.host if request_obj and request_obj.client else "unknown"
        log_institution_verification(
            institution.institution_id,
            request_data.cq_number,
            request_data.purpose,
            request_data.consent_method,
            {"status": "consent_requested", "message_sent": True},
            ip_address,
            db
        )
        
        # Update institution usage
        institution.verification_count += 1
        institution.last_access = datetime.utcnow()
        db.commit()
        
        return {
            "status": "success",
            "message": "Consent request sent successfully",
            "consent_id": consent_request.id,
            "cq_number": request_data.cq_number,
            "expires_at": consent_request.expires_at.isoformat(),
            "consent_method": consent_request.consent_method,
            "fee_amount": consent_request.fee_amount
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating consent request: {e}")
        raise HTTPException(status_code=500, detail="Failed to create consent request")

@app.get("/api/consent/status/{cq_number}")
async def get_consent_status(
    cq_number: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get consent status for a CQ number"""
    try:
        # Authenticate institution
        api_key = authorization.replace("Bearer ", "").strip()
        institution = authenticate_institution(api_key, db)
        
        if not institution:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        # Get latest consent request for this CQ number from this institution
        consent_request = db.query(ConsentRequest).filter(
            ConsentRequest.cq_number == cq_number,
            ConsentRequest.institution_id == institution.institution_id
        ).order_by(ConsentRequest.created_at.desc()).first()
        
        if not consent_request:
            raise HTTPException(status_code=404, detail="No consent request found")
        
        return {
            "status": "success",
            "cq_number": consent_request.cq_number,
            "consent_status": consent_request.status,
            "purpose": consent_request.purpose,
            "consent_method": consent_request.consent_method,
            "fee_amount": consent_request.fee_amount,
            "created_at": consent_request.created_at.isoformat(),
            "expires_at": consent_request.expires_at.isoformat(),
            "responded_at": consent_request.responded_at.isoformat() if consent_request.responded_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting consent status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get consent status")

@app.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request, db: Session = Depends(get_db)):
    """Handle incoming WhatsApp/SMS responses from Twilio"""
    try:
        # Parse Twilio webhook data
        form_data = await request.form()
        
        phone_number = form_data.get('From', '').replace('whatsapp:', '').replace('sms:', '')
        message_body = form_data.get('Body', '')
        message_sid = form_data.get('MessageSid', '')
        
        if not phone_number or not message_body:
            logger.warning("Invalid webhook data received")
            return {"status": "error", "message": "Invalid data"}
        
        # Import messaging functions
        from whatsapp_messaging import process_consent_response, send_confirmation_message
        
        # Process the consent response
        success = process_consent_response(phone_number, message_body, message_sid, db)
        
        if success:
            # Get the processed consent request to send confirmation
            consent_request = db.query(ConsentRequest).filter(
                ConsentRequest.phone_number.like(f"%{phone_number[-9:]}"),
                ConsentRequest.responded_at.isnot(None)
            ).order_by(ConsentRequest.responded_at.desc()).first()
            
            if consent_request:
                # Send confirmation message
                send_confirmation_message(
                    phone_number,
                    consent_request.cq_number,
                    consent_request.status.upper() if consent_request.status in ['approved', 'declined'] else 'NO',
                    consent_request.institution_name
                )
            
            return {"status": "success", "message": "Response processed"}
        else:
            return {"status": "error", "message": "Failed to process response"}
            
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error", "message": "Internal error"}

@app.get("/api/consent/requests")
async def get_consent_requests(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get all consent requests for an institution"""
    try:
        # Authenticate institution
        api_key = authorization.replace("Bearer ", "").strip()
        institution = authenticate_institution(api_key, db)
        
        if not institution:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        # Get consent requests for this institution (with fallback for demo)
        try:
            consent_requests = db.query(ConsentRequest).filter(
                ConsentRequest.institution_id == institution.institution_id
            ).order_by(ConsentRequest.created_at.desc()).limit(100).all()
        except Exception as e:
            logger.error(f"Error querying consent requests: {e}")
            consent_requests = []
        
        results = []
        for request in consent_requests:
            results.append({
                "id": request.id,
                "cq_number": request.cq_number,
                "purpose": request.purpose,
                "status": request.status,
                "consent_method": request.consent_method,
                "fee_amount": request.fee_amount,
                "created_at": request.created_at.isoformat(),
                "expires_at": request.expires_at.isoformat(),
                "responded_at": request.responded_at.isoformat() if request.responded_at else None
            })
        
        return {
            "status": "success",
            "institution_id": institution.institution_id,
            "total_requests": len(results),
            "requests": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting consent requests: {e}")
        raise HTTPException(status_code=500, detail="Failed to get consent requests")

@app.post("/api/consent/test")
async def test_consent_request(
    request_data: dict,
    db: Session = Depends(get_db)
):
    """Test WhatsApp consent request without authentication (demo only)"""
    try:
        # Get demo institution
        institution = db.query(InstitutionAccess).filter(
            InstitutionAccess.institution_id == "DEMO_BANK__CM"
        ).first()
        
        if not institution:
            raise HTTPException(status_code=404, detail="Demo institution not found")
        
        cq_number = request_data.get("cq_number", "CQ-20250611-0003")
        phone_number = request_data.get("phone_number", "+237691234567")
        purpose = request_data.get("purpose", "loan_application")
        consent_method = request_data.get("consent_method", "sms")
        
        # Validate CQ number exists
        user = db.query(User).filter(User.account_number == cq_number).first()
        if not user:
            raise HTTPException(status_code=404, detail="CQ number not found")
        
        # Import messaging functions
        from whatsapp_messaging import create_consent_request, check_daily_request_limit
        
        # Check daily request limit
        if not check_daily_request_limit(cq_number, db):
            raise HTTPException(status_code=429, detail="Daily consent request limit exceeded")
        
        # Create consent request
        consent_request = create_consent_request(
            cq_number=cq_number,
            institution_id=institution.institution_id,
            institution_name=institution.institution_name,
            purpose=purpose,
            phone_number=phone_number,
            consent_method=consent_method,
            db=db
        )
        
        if not consent_request:
            raise HTTPException(status_code=500, detail="Failed to create consent request")
        
        # Log the verification request for BEAC compliance
        log_institution_verification(
            institution.institution_id,
            cq_number,
            purpose,
            consent_method,
            {"status": "consent_requested", "message_sent": True},
            "127.0.0.1",
            db
        )
        
        return {
            "status": "success",
            "message": "Test consent request sent successfully",
            "consent_id": consent_request.id,
            "cq_number": cq_number,
            "expires_at": consent_request.expires_at.isoformat(),
            "consent_method": consent_request.consent_method,
            "fee_amount": consent_request.fee_amount,
            "test_mode": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating test consent request: {e}")
        raise HTTPException(status_code=500, detail="Failed to create test consent request")

# Admin endpoints for consent management
@app.get("/api/admin/consent/requests")
async def admin_get_consent_requests(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Get all consent requests for admin monitoring"""
    try:
        consent_requests = db.query(ConsentRequest, User).join(
            User, ConsentRequest.user_id == User.id
        ).order_by(ConsentRequest.created_at.desc()).limit(200).all()
        
        results = []
        for request, user in consent_requests:
            results.append({
                "id": request.id,
                "cq_number": request.cq_number,
                "username": user.username,
                "institution_id": request.institution_id,
                "institution_name": request.institution_name,
                "purpose": request.purpose,
                "status": request.status,
                "consent_method": request.consent_method,
                "fee_amount": request.fee_amount,
                "phone_number": request.phone_number,
                "message_sid": request.message_sid,
                "created_at": request.created_at.isoformat(),
                "expires_at": request.expires_at.isoformat(),
                "responded_at": request.responded_at.isoformat() if request.responded_at else None
            })
        
        return {
            "status": "success",
            "total_requests": len(results),
            "requests": results
        }
        
    except Exception as e:
        logger.error(f"Error getting admin consent requests: {e}")
        raise HTTPException(status_code=500, detail="Failed to get consent requests")

@app.get("/api/admin/consent/stats")
async def admin_get_consent_stats(
    admin_verified: bool = Depends(verify_admin_access),
    db: Session = Depends(get_db)
):
    """Get consent request statistics for admin dashboard"""
    try:
        # Overall statistics
        total_requests = db.query(ConsentRequest).count()
        pending_requests = db.query(ConsentRequest).filter(ConsentRequest.status == 'pending').count()
        approved_requests = db.query(ConsentRequest).filter(ConsentRequest.status == 'approved').count()
        declined_requests = db.query(ConsentRequest).filter(ConsentRequest.status == 'declined').count()
        expired_requests = db.query(ConsentRequest).filter(
            ConsentRequest.status == 'pending',
            ConsentRequest.expires_at < datetime.utcnow()
        ).count()
        
        # Today's statistics
        today = datetime.utcnow().date()
        today_start = datetime.combine(today, datetime.min.time())
        
        today_requests = db.query(ConsentRequest).filter(
            ConsentRequest.created_at >= today_start
        ).count()
        
        today_approved = db.query(ConsentRequest).filter(
            ConsentRequest.created_at >= today_start,
            ConsentRequest.status == 'approved'
        ).count()
        
        # WhatsApp vs SMS usage
        whatsapp_requests = db.query(ConsentRequest).filter(
            ConsentRequest.consent_method == 'whatsapp'
        ).count()
        
        sms_requests = db.query(ConsentRequest).filter(
            ConsentRequest.consent_method == 'sms'
        ).count()
        
        return {
            "status": "success",
            "overall": {
                "total_requests": total_requests,
                "pending_requests": pending_requests,
                "approved_requests": approved_requests,
                "declined_requests": declined_requests,
                "expired_requests": expired_requests,
                "approval_rate": round((approved_requests / total_requests * 100), 2) if total_requests > 0 else 0
            },
            "today": {
                "requests": today_requests,
                "approved": today_approved,
                "approval_rate": round((today_approved / today_requests * 100), 2) if today_requests > 0 else 0
            },
            "channels": {
                "whatsapp_requests": whatsapp_requests,
                "sms_requests": sms_requests,
                "whatsapp_percentage": round((whatsapp_requests / total_requests * 100), 2) if total_requests > 0 else 0
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting consent stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get consent statistics")

# Mobile Money Payment Endpoints for Flutterwave Integration
@app.post("/api/check-score-eligibility")
async def check_score_eligibility(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Check if user needs to pay for credit score or can get free score"""
    try:
        # Check if user has already used their free score
        if current_user.free_score_used:
            # User needs to pay 500 XAF for subsequent scores
            return PaymentResponse(
                payment_required=True,
                amount=500.0,
                currency="XAF",
                message="Payment required for additional credit score assessment"
            )
        else:
            # Mark free score as used and allow free assessment
            current_user.free_score_used = True
            db.commit()
            
            return PaymentResponse(
                payment_required=False,
                message="Free credit score assessment available"
            )
            
    except Exception as e:
        logger.error(f"Error checking score eligibility: {e}")
        raise HTTPException(status_code=500, detail="Failed to check score eligibility")

@app.post("/api/initiate-payment")
async def initiate_payment(
    payment_request: PaymentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Initiate Flutterwave payment for credit score"""
    try:
        # Generate unique transaction reference
        tx_ref = generate_tx_ref()
        
        # Create payment record
        payment = Payment(
            user_id=current_user.id,
            tx_ref=tx_ref,
            amount=payment_request.amount,
            currency=payment_request.currency,
            purpose=payment_request.purpose,
            payment_metadata=json.dumps({
                "user_email": current_user.email,
                "user_phone": current_user.phone_number or "+237000000000",
                "initiated_at": datetime.utcnow().isoformat()
            })
        )
        
        db.add(payment)
        db.commit()
        
        # Create Flutterwave payment using Standard API
        payment_result = create_flutterwave_payment(
            amount=payment_request.amount,
            user_email=current_user.email,
            user_phone=current_user.phone_number or "+237000000000",
            tx_ref=tx_ref
        )
        
        if payment_result["status"] != "success":
            raise HTTPException(status_code=400, detail=payment_result["message"])
        
        return PaymentResponse(
            payment_required=True,
            amount=payment_request.amount,
            currency=payment_request.currency,
            checkout_url=payment_result["payment_link"],
            tx_ref=tx_ref,
            message=payment_result["message"]
        )
        
    except Exception as e:
        logger.error(f"Error initiating payment: {e}")
        raise HTTPException(status_code=500, detail="Failed to initiate payment")

@app.get("/payment-callback")
async def payment_callback(
    request: Request,
    status: str = None,
    tx_ref: str = None,
    transaction_id: str = None,
    db: Session = Depends(get_db)
):
    """Handle Flutterwave payment callback"""
    try:
        if not tx_ref:
            return HTMLResponse("""
                <html><body>
                <div style="text-align: center; margin-top: 50px;">
                    <h2>Payment Error</h2>
                    <p>Invalid payment reference. Please try again.</p>
                    <a href="/dashboard" style="color: #3b82f6;">Return to Dashboard</a>
                </div>
                </body></html>
            """)
        
        # Find payment record
        payment = db.query(Payment).filter(Payment.tx_ref == tx_ref).first()
        if not payment:
            return HTMLResponse("""
                <html><body>
                <div style="text-align: center; margin-top: 50px;">
                    <h2>Payment Not Found</h2>
                    <p>Payment record not found. Please contact support.</p>
                    <a href="/dashboard" style="color: #3b82f6;">Return to Dashboard</a>
                </div>
                </body></html>
            """)
        
        # Verify payment with Flutterwave
        verification_result = verify_flutterwave_payment(tx_ref)
        
        if (verification_result.get("status") == "success" and 
            verification_result.get("data", {}).get("status") == "successful"):
            
            # Update payment status
            payment.status = "completed"
            payment.flw_ref = verification_result.get("data", {}).get("flw_ref")
            payment.payment_method = verification_result.get("data", {}).get("payment_type", "unknown")
            payment.completed_at = datetime.utcnow()
            db.commit()
            
            return HTMLResponse("""
                <html><body>
                <div style="text-align: center; margin-top: 50px; font-family: Arial, sans-serif;">
                    <div style="background: #10b981; color: white; padding: 20px; border-radius: 10px; display: inline-block;">
                        <h2 style="margin: 0;">Payment Successful! ✓</h2>
                        <p style="margin: 10px 0 0 0;">Your payment of 500 XAF has been processed successfully.</p>
                    </div>
                    <div style="margin-top: 30px;">
                        <p>You can now proceed to generate your credit score.</p>
                        <a href="/assessment" style="background: #3b82f6; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; display: inline-block; margin-top: 10px;">
                            Get Credit Score
                        </a>
                        <br><br>
                        <a href="/dashboard" style="color: #3b82f6;">Return to Dashboard</a>
                    </div>
                </div>
                </body></html>
            """)
        else:
            # Payment failed
            payment.status = "failed"
            payment.completed_at = datetime.utcnow()
            db.commit()
            
            return HTMLResponse("""
                <html><body>
                <div style="text-align: center; margin-top: 50px; font-family: Arial, sans-serif;">
                    <div style="background: #ef4444; color: white; padding: 20px; border-radius: 10px; display: inline-block;">
                        <h2 style="margin: 0;">Payment Failed ✗</h2>
                        <p style="margin: 10px 0 0 0;">Your payment could not be processed. Please try again.</p>
                    </div>
                    <div style="margin-top: 30px;">
                        <a href="/assessment" style="background: #3b82f6; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; display: inline-block; margin-top: 10px;">
                            Try Again
                        </a>
                        <br><br>
                        <a href="/dashboard" style="color: #3b82f6;">Return to Dashboard</a>
                    </div>
                </div>
                </body></html>
            """)
            
    except Exception as e:
        logger.error(f"Error in payment callback: {e}")
        return HTMLResponse("""
            <html><body>
            <div style="text-align: center; margin-top: 50px;">
                <h2>Payment Processing Error</h2>
                <p>There was an error processing your payment. Please contact support.</p>
                <a href="/dashboard" style="color: #3b82f6;">Return to Dashboard</a>
            </div>
            </body></html>
        """)

@app.get("/api/payment-status/{tx_ref}")
async def get_payment_status(
    tx_ref: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Check payment status for a transaction"""
    try:
        payment = db.query(Payment).filter(
            Payment.tx_ref == tx_ref,
            Payment.user_id == current_user.id
        ).first()
        
        if not payment:
            raise HTTPException(status_code=404, detail="Payment not found")
        
        return {
            "tx_ref": payment.tx_ref,
            "amount": payment.amount,
            "currency": payment.currency,
            "status": payment.status,
            "payment_method": payment.payment_method,
            "created_at": payment.created_at.isoformat(),
            "completed_at": payment.completed_at.isoformat() if payment.completed_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting payment status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get payment status")

if __name__ == "__main__":
    import uvicorn
    # Ensure we're using port 5000 as required by Replit
    port = int(os.getenv("PORT", 5000))
    host = "0.0.0.0"
    
    # Log startup info
    logger.info(f"Starting CrediQ on {host}:{port}")
    
    uvicorn.run(
        app, 
        host=host, 
        port=port,
        log_level="info",
        access_log=False,  # Disable for faster startup
        timeout_keep_alive=30,
        timeout_graceful_shutdown=10
    )