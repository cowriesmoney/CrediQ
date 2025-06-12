"""
Comprehensive Database Models for Cameroon Credit Scoring System
Simplified schema with string IDs for compatibility
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON, Numeric
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy import create_engine
import uuid
from datetime import datetime
import os

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    phone = Column(String(15), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    
    # Personal information
    date_of_birth = Column(DateTime)
    national_id = Column(String(20), unique=True)
    address = Column(Text)
    occupation = Column(String(100))
    employer = Column(String(100))
    monthly_income = Column(Numeric(12, 2))
    
    # Account status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    consent_given = Column(Boolean, default=False)
    consent_date = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class MobileMoneyAccount(Base):
    __tablename__ = "mobile_money_accounts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    provider = Column(String(20), nullable=False)  # MTN_MOMO, ORANGE_MONEY
    phone_number = Column(String(15), nullable=False)
    account_name = Column(String(100))
    
    # Verification status
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    
    # Account metrics (calculated from transaction history)
    account_age_months = Column(Integer)
    average_monthly_balance = Column(Numeric(12, 2))
    total_transactions_3months = Column(Integer)
    total_volume_3months = Column(Numeric(12, 2))
    consistency_score = Column(Float)  # 0-100
    savings_pattern_score = Column(Float)  # 0-100
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_verified_at = Column(DateTime)

class UtilityPayment(Base):
    __tablename__ = "utility_payments"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    
    provider = Column(String(20), nullable=False)  # ENEO, CAMWATER, CRTV
    account_number = Column(String(50), nullable=False)
    account_holder_name = Column(String(100))
    service_address = Column(Text)
    
    # Payment history metrics
    months_of_history = Column(Integer)
    total_bills_paid = Column(Integer)
    total_amount_paid = Column(Numeric(12, 2))
    on_time_payments = Column(Integer)
    late_payments = Column(Integer)
    missed_payments = Column(Integer)
    average_monthly_bill = Column(Numeric(12, 2))
    payment_consistency_score = Column(Float)  # 0-100
    
    # Account status
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class RentPayment(Base):
    __tablename__ = "rent_payments"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    
    landlord_name = Column(String(100))
    landlord_phone = Column(String(15))
    property_address = Column(Text, nullable=False)
    monthly_rent = Column(Numeric(12, 2), nullable=False)
    lease_start_date = Column(DateTime)
    lease_end_date = Column(DateTime)
    deposit_amount = Column(Numeric(12, 2))
    
    # Payment history metrics
    months_of_history = Column(Integer)
    total_payments_made = Column(Integer)
    on_time_payments = Column(Integer)
    late_payments = Column(Integer)
    missed_payments = Column(Integer)
    average_days_late = Column(Float)
    reliability_score = Column(Float)  # 0-100
    
    # Verification status
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class LoanRecord(Base):
    __tablename__ = "loan_records"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    
    lender_type = Column(String(50), nullable=False)  # BANK, MICROFINANCE, FINTECH, LOCAL_LENDER
    lender_name = Column(String(100), nullable=False)
    loan_type = Column(String(50))  # PERSONAL, BUSINESS, MORTGAGE, MICRO
    
    # Loan details
    principal_amount = Column(Numeric(12, 2), nullable=False)
    interest_rate = Column(Float)
    loan_term_months = Column(Integer)
    monthly_payment = Column(Numeric(12, 2))
    
    # Important dates
    loan_date = Column(DateTime, nullable=False)
    first_payment_date = Column(DateTime)
    final_payment_date = Column(DateTime)
    
    # Payment performance
    total_payments_made = Column(Integer, default=0)
    total_amount_paid = Column(Numeric(12, 2), default=0)
    on_time_payments = Column(Integer, default=0)
    late_payments = Column(Integer, default=0)
    missed_payments = Column(Integer, default=0)
    current_balance = Column(Numeric(12, 2))
    status = Column(String(20), default="ACTIVE")  # ACTIVE, COMPLETED, DEFAULTED, CLOSED
    
    # Performance scoring
    repayment_performance_score = Column(Float)  # 0-100
    
    # Verification
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class SelfReportedData(Base):
    __tablename__ = "self_reported_data"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    
    data_type = Column(String(50), nullable=False)  # INCOME, EXPENSE, ASSET, LIABILITY
    category = Column(String(50))  # SALARY, BUSINESS, RENT, FOOD, etc.
    description = Column(Text)
    amount = Column(Numeric(12, 2))
    frequency = Column(String(20))  # MONTHLY, WEEKLY, YEARLY, ONE_TIME
    
    # Verification status
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    verification_document_path = Column(String(255))
    verification_notes = Column(Text)
    verification_date = Column(DateTime)
    verified_by = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class CreditScore(Base):
    __tablename__ = "credit_scores"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    
    # Main score (300-850 scale)
    overall_score = Column(Integer, nullable=False)
    
    # Component scores (0-100 scale)
    mobile_money_score = Column(Float)
    utility_payment_score = Column(Float)
    rent_payment_score = Column(Float)
    loan_repayment_score = Column(Float)
    income_stability_score = Column(Float)
    data_completeness_score = Column(Float)
    
    # Additional information
    score_breakdown = Column(JSON)
    recommendations = Column(JSON)
    risk_factors = Column(JSON)
    
    # Score metadata
    score_category = Column(String(20))  # EXCELLENT, GOOD, FAIR, POOR
    model_version = Column(String(20))
    calculation_method = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)

class ScoreCalculationLog(Base):
    __tablename__ = "score_calculation_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    credit_score_id = Column(String(36), ForeignKey("credit_scores.id"))
    
    # Calculation details
    calculation_timestamp = Column(DateTime, default=datetime.utcnow)
    model_version = Column(String(20), nullable=False)
    input_data = Column(JSON)  # All input data used for calculation
    intermediate_scores = Column(JSON)  # Component scores before aggregation
    final_score = Column(Integer)
    
    # Data quality metrics
    data_completeness_percentage = Column(Float)
    data_sources_used = Column(JSON)
    data_verification_status = Column(JSON)
    
    # Performance metrics
    calculation_duration_ms = Column(Integer)
    api_calls_made = Column(JSON)
    errors_encountered = Column(JSON)
    
    # Context information
    triggered_by = Column(String(50))  # USER_REQUEST, SCHEDULED, DATA_UPDATE
    ip_address = Column(String(45))
    user_agent = Column(Text)

def get_database_url():
    """Get database URL from environment or default"""
    return os.environ.get("DATABASE_URL", "postgresql://user:password@localhost/crediq")

def create_database_engine():
    """Create database engine"""
    database_url = get_database_url()
    return create_engine(database_url)

def create_tables():
    """Create all database tables"""
    engine = create_database_engine()
    Base.metadata.create_all(engine)
    return engine

def get_session():
    """Get database session"""
    engine = create_database_engine()
    Session = sessionmaker(bind=engine)
    return Session()