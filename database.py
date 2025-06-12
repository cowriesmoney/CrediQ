from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./crediq.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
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