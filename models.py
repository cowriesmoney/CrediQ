from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Dict, Any
from datetime import datetime

# User models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str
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
    rent_payment_consistency: Literal["always_on_time", "occasionally_late", "often_late", "no_rent"] = Field(..., description="Rent payment consistency")
    current_loans: Literal["no_loans", "one_loan", "multiple_loans", "struggling"] = Field(..., description="Current loan status")
    crtv_payment_consistency: Literal["always_current", "usually_paid", "irregular", "not_applicable"] = Field(..., description="CRTV license payment consistency")
    savings_frequency: Literal["monthly", "occasionally", "rarely", "no_savings"] = Field(..., description="Savings frequency")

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

# Settings and Profile models
class UserSettingsUpdate(BaseModel):
    notifications_enabled: Optional[bool] = None
    email_notifications: Optional[bool] = None
    data_sharing_consent: Optional[bool] = None
    privacy_level: Optional[Literal["standard", "strict", "minimal"]] = None

class UserSettingsResponse(BaseModel):
    id: int
    user_id: int
    notifications_enabled: bool
    email_notifications: bool
    data_sharing_consent: bool
    privacy_level: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class UserProfileUpdate(BaseModel):
    email: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

# Admin Log models
class AdminLogResponse(BaseModel):
    id: int
    action: str
    admin_username: str
    target_username: Optional[str]
    details: Optional[dict]
    timestamp: datetime

    class Config:
        from_attributes = True

# Export models
class DataExportRequest(BaseModel):
    include_scores: bool = True
    include_history: bool = True
    include_settings: bool = True
    format: Literal["pdf", "json"] = "pdf"

# Notification models
class NotificationCreate(BaseModel):
    title: str
    message: str
    type: Literal["info", "warning", "success", "error"] = "info"
    user_id: Optional[int] = None  # None for system-wide notifications

class NotificationResponse(BaseModel):
    id: int
    title: str
    message: str
    type: str
    read: bool
    created_at: datetime

    class Config:
        from_attributes = True

class GrowthSimulationRequest(BaseModel):
    actions: List[str]
    timeframe_months: int = 24

class GrowthSimulationResponse(BaseModel):
    current_score: int
    projected_scores: Dict[str, int]
    total_improvement: int
    selected_actions: List[Dict[str, Any]]
    recommendations: List[Dict[str, str]]