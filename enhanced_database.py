"""
Enhanced Database Models for Cameroon Credit Scoring System
Implements comprehensive data collection and logging for credible scoring
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON, Numeric
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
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
    
    # Relationships
    mobile_money_accounts = relationship("MobileMoneyAccount", back_populates="user")
    utility_payments = relationship("UtilityPayment", back_populates="user")
    rent_payments = relationship("RentPayment", back_populates="user")
    loan_records = relationship("LoanRecord", back_populates="user")
    self_reported_data = relationship("SelfReportedData", back_populates="user")
    credit_scores = relationship("CreditScore", back_populates="user")
    score_calculations = relationship("ScoreCalculationLog", back_populates="user")

class MobileMoneyAccount(Base):
    __tablename__ = "mobile_money_accounts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    provider = Column(String(20), nullable=False)  # MTN_MOMO, ORANGE_MONEY
    phone_number = Column(String(15), nullable=False)
    account_name = Column(String(100))
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))  # SMS, API, MANUAL
    
    # Account metrics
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
    
    user = relationship("User", back_populates="mobile_money_accounts")
    transactions = relationship("MobileMoneyTransaction", back_populates="account")

class MobileMoneyTransaction(Base):
    __tablename__ = "mobile_money_transactions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String(36), ForeignKey("mobile_money_accounts.id"), nullable=False)
    
    transaction_type = Column(String(20), nullable=False)  # SEND, RECEIVE, DEPOSIT, WITHDRAW, BILL_PAY
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), default="XAF")
    transaction_date = Column(DateTime, nullable=False)
    counterparty = Column(String(100))
    description = Column(Text)
    status = Column(String(20), default="COMPLETED")
    
    # For bill payments
    bill_type = Column(String(50))  # ENEO, CAMWATER, etc.
    bill_reference = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    account = relationship("MobileMoneyAccount", back_populates="transactions")

class UtilityPayment(Base):
    __tablename__ = "utility_payments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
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
    
    user = relationship("User", back_populates="utility_payments")
    bills = relationship("UtilityBill", back_populates="utility_account")

class UtilityBill(Base):
    __tablename__ = "utility_bills"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    utility_account_id = Column(UUID(as_uuid=True), ForeignKey("utility_payments.id"), nullable=False)
    
    bill_date = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False)
    amount_due = Column(Numeric(12, 2), nullable=False)
    amount_paid = Column(Numeric(12, 2))
    payment_date = Column(DateTime)
    payment_method = Column(String(50))
    status = Column(String(20), default="UNPAID")  # PAID, UNPAID, PARTIAL, OVERDUE
    days_late = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    utility_account = relationship("UtilityPayment", back_populates="bills")

class RentPayment(Base):
    __tablename__ = "rent_payments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    landlord_name = Column(String(100))
    landlord_phone = Column(String(15))
    property_address = Column(Text, nullable=False)
    monthly_rent = Column(Numeric(12, 2), nullable=False)
    lease_start_date = Column(DateTime)
    lease_end_date = Column(DateTime)
    deposit_amount = Column(Numeric(12, 2))
    
    # Payment history
    months_of_history = Column(Integer)
    total_payments_made = Column(Integer)
    on_time_payments = Column(Integer)
    late_payments = Column(Integer)
    missed_payments = Column(Integer)
    average_days_late = Column(Float)
    reliability_score = Column(Float)  # 0-100
    
    # Verification
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))  # RECEIPT, LANDLORD_CONFIRM, BANK_STATEMENT
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="rent_payments")
    payments = relationship("RentPaymentRecord", back_populates="rent_account")

class RentPaymentRecord(Base):
    __tablename__ = "rent_payment_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rent_account_id = Column(UUID(as_uuid=True), ForeignKey("rent_payments.id"), nullable=False)
    
    payment_date = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False)
    amount_paid = Column(Numeric(12, 2), nullable=False)
    payment_method = Column(String(50))
    receipt_number = Column(String(100))
    days_late = Column(Integer, default=0)
    status = Column(String(20), default="PAID")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    rent_account = relationship("RentPayment", back_populates="payments")

class LoanRecord(Base):
    __tablename__ = "loan_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    lender_type = Column(String(50), nullable=False)  # BANK, MICROFINANCE, FINTECH, LOCAL_LENDER
    lender_name = Column(String(100), nullable=False)
    loan_type = Column(String(50))  # PERSONAL, BUSINESS, MORTGAGE, MICRO
    
    # Loan details
    principal_amount = Column(Numeric(12, 2), nullable=False)
    interest_rate = Column(Float)
    loan_term_months = Column(Integer)
    monthly_payment = Column(Numeric(12, 2))
    
    # Dates
    loan_date = Column(DateTime, nullable=False)
    first_payment_date = Column(DateTime)
    final_payment_date = Column(DateTime)
    
    # Performance metrics
    total_payments_made = Column(Integer, default=0)
    total_amount_paid = Column(Numeric(12, 2), default=0)
    on_time_payments = Column(Integer, default=0)
    late_payments = Column(Integer, default=0)
    missed_payments = Column(Integer, default=0)
    current_balance = Column(Numeric(12, 2))
    status = Column(String(20), default="ACTIVE")  # ACTIVE, COMPLETED, DEFAULTED, CLOSED
    
    # Scores
    repayment_performance_score = Column(Float)  # 0-100
    
    # Verification
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="loan_records")
    payments = relationship("LoanPaymentRecord", back_populates="loan")

class LoanPaymentRecord(Base):
    __tablename__ = "loan_payment_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_id = Column(UUID(as_uuid=True), ForeignKey("loan_records.id"), nullable=False)
    
    payment_date = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False)
    amount_paid = Column(Numeric(12, 2), nullable=False)
    principal_paid = Column(Numeric(12, 2))
    interest_paid = Column(Numeric(12, 2))
    payment_method = Column(String(50))
    days_late = Column(Integer, default=0)
    status = Column(String(20), default="PAID")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    loan = relationship("LoanRecord", back_populates="payments")

class SelfReportedData(Base):
    __tablename__ = "self_reported_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    data_type = Column(String(50), nullable=False)  # INCOME, EXPENSE, ASSET, LIABILITY
    category = Column(String(50))  # SALARY, BUSINESS, RENT, FOOD, etc.
    description = Column(Text)
    amount = Column(Numeric(12, 2))
    frequency = Column(String(20))  # MONTHLY, WEEKLY, YEARLY, ONE_TIME
    
    # Verification
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))  # RECEIPT, BANK_STATEMENT, PAYSLIP
    verification_document_path = Column(String(255))
    verification_notes = Column(Text)
    verification_date = Column(DateTime)
    verified_by = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="self_reported_data")

class CreditScore(Base):
    __tablename__ = "credit_scores"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Score components
    overall_score = Column(Integer, nullable=False)  # 300-850
    mobile_money_score = Column(Float)
    utility_payment_score = Column(Float)
    rent_payment_score = Column(Float)
    loan_repayment_score = Column(Float)
    income_stability_score = Column(Float)
    data_completeness_score = Column(Float)
    
    # Score breakdown weights
    score_breakdown = Column(JSON)
    recommendations = Column(JSON)
    risk_factors = Column(JSON)
    
    # Score category
    score_category = Column(String(20))  # EXCELLENT, GOOD, FAIR, POOR
    
    # Model information
    model_version = Column(String(20))
    calculation_method = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="credit_scores")

class ScoreCalculationLog(Base):
    __tablename__ = "score_calculation_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    credit_score_id = Column(UUID(as_uuid=True), ForeignKey("credit_scores.id"))
    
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
    
    # Processing information
    calculation_duration_ms = Column(Integer)
    api_calls_made = Column(JSON)
    errors_encountered = Column(JSON)
    
    # Audit trail
    triggered_by = Column(String(50))  # USER_REQUEST, SCHEDULED, DATA_UPDATE
    ip_address = Column(String(45))
    user_agent = Column(Text)
    
    user = relationship("User", back_populates="score_calculations")

class DataVerificationLog(Base):
    __tablename__ = "data_verification_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    data_source = Column(String(50), nullable=False)  # MOBILE_MONEY, UTILITY, RENT, LOAN
    verification_type = Column(String(50), nullable=False)  # API, MANUAL, DOCUMENT
    verification_status = Column(String(20), nullable=False)  # SUCCESS, FAILED, PARTIAL
    verification_details = Column(JSON)
    error_message = Column(Text)
    
    # API integration details
    api_provider = Column(String(100))
    api_endpoint = Column(String(255))
    api_response_time_ms = Column(Integer)
    api_status_code = Column(Integer)
    
    created_at = Column(DateTime, default=datetime.utcnow)

# Database connection setup
def get_database_url():
    return os.getenv("DATABASE_URL", "postgresql://user:password@localhost/crediq")

def create_engine():
    from sqlalchemy import create_engine
    engine = create_engine(get_database_url())
    return engine

def create_tables():
    engine = create_engine()
    Base.metadata.create_all(engine)
    return engine

def get_session():
    engine = create_engine()
    Session = sessionmaker(bind=engine)
    return Session()