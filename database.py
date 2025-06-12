from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# Database setup - PostgreSQL configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/crediq")

# Configure engine for PostgreSQL
if "postgresql" in DATABASE_URL:
    engine = create_engine(
        DATABASE_URL,
        pool_size=20,
        max_overflow=0,
        pool_pre_ping=True,
        pool_recycle=300
    )
else:
    # Fallback for SQLite in development
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to scores
    scores = relationship("CreditScore", back_populates="user")

class CreditScore(Base):
    __tablename__ = "credit_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Financial data
    monthly_income = Column(Float, nullable=False)
    loan_repayment_history = Column(String, nullable=False)
    mobile_money_usage = Column(String, nullable=False)
    utility_bill_consistency = Column(String, nullable=False)
    rent_payment_consistency = Column(String, nullable=True)
    current_loans = Column(String, nullable=True)
    crtv_payment_consistency = Column(String, nullable=True)
    savings_frequency = Column(String, nullable=True)
    
    # Calculated results
    score = Column(Integer, nullable=False)
    category = Column(String, nullable=False)
    breakdown = Column(String, nullable=False)  # JSON string
    recommendations = Column(String, nullable=False)  # JSON string
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to user
    user = relationship("User", back_populates="scores")

class AdminLog(Base):
    __tablename__ = "admin_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    action = Column(String, nullable=False)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    details = Column(String, nullable=True)  # JSON string for additional data
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    admin = relationship("User", foreign_keys=[admin_id])
    target_user = relationship("User", foreign_keys=[target_user_id])

class UserSettings(Base):
    __tablename__ = "user_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    notifications_enabled = Column(Boolean, default=True)
    email_notifications = Column(Boolean, default=True)
    data_sharing_consent = Column(Boolean, default=False)
    privacy_level = Column(String, default="standard")  # standard, strict, minimal
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to user
    user = relationship("User")

# Create tables
def create_tables():
    Base.metadata.create_all(bind=engine)

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()