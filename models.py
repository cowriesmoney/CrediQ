from pydantic import BaseModel, Field
from email_validator import validate_email
from typing import Optional, List, Literal
from datetime import datetime

# User models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

# Credit score models
class CreditScoreRequest(BaseModel):
    monthly_income: float = Field(..., ge=0, description="Monthly income in XAF")
    loan_repayment_history: Literal["always_on_time", "occasionally_late", "often_late"] = Field(..., description="Loan repayment pattern")
    mobile_money_usage: Literal["high", "medium", "low"] = Field(..., description="Mobile money usage level")
    utility_bill_consistency: Literal["always", "sometimes", "rarely"] = Field(..., description="Utility bill payment consistency")

class CreditScoreResponse(BaseModel):
    id: int
    score: int
    category: str
    breakdown: dict
    recommendations: list
    created_at: datetime

    class Config:
        from_attributes = True

class CreditScoreHistory(BaseModel):
    scores: List[CreditScoreResponse]
    total_count: int

# Admin models
class AdminUserResponse(BaseModel):
    id: int
    username: str
    email: str
    is_admin: bool
    created_at: datetime
    score_count: int

    class Config:
        from_attributes = True

class AdminScoreResponse(BaseModel):
    id: int
    user_id: int
    username: str
    monthly_income: float
    loan_repayment_history: str
    mobile_money_usage: str
    utility_bill_consistency: str
    score: int
    category: str
    created_at: datetime

    class Config:
        from_attributes = True

class AdminStats(BaseModel):
    total_users: int
    total_scores: int
    average_score: float
    score_distribution: dict
    recent_registrations: int