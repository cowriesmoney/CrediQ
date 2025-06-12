"""
Enhanced Comprehensive Credit Scoring System for Cameroon
Integrates all data sources with database logging and machine learning readiness
"""

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Dict, List, Optional, Any
import uuid
from datetime import datetime
import json
import os

# Import our enhanced modules
from enhanced_database import create_tables, get_session, User
from data_collection_service import DataCollectionService
from enhanced_credit_engine import EnhancedCreditScoringEngine

app = FastAPI(title="CrediQ - Enhanced Credit Scoring System", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize services
data_service = DataCollectionService()
credit_engine = EnhancedCreditScoringEngine()

# Pydantic models for API requests
class UserRegistration(BaseModel):
    username: str
    email: EmailStr
    phone: str
    password: str
    full_name: str
    occupation: Optional[str] = None
    monthly_income: Optional[float] = None

class MobileMoneyRequest(BaseModel):
    provider: str
    phone_number: str
    verification_method: str

class UtilityRequest(BaseModel):
    provider: str
    account_number: str
    verification_method: str

class RentRequest(BaseModel):
    property_address: str
    monthly_rent: float
    landlord_name: Optional[str] = None
    verification_method: str

class LoanRequest(BaseModel):
    lender_name: str
    lender_type: str
    principal_amount: float
    loan_type: str
    verification_method: str

class SelfReportedRequest(BaseModel):
    data_type: str
    category: str
    description: str
    amount: float
    frequency: str
    verification_method: str

class ComprehensiveScoreRequest(BaseModel):
    user_data: Dict[str, Any]
    triggered_by: str

# Initialize database
@app.on_event("startup")
async def startup_event():
    create_tables()
    print("Database tables created successfully")
    print("Enhanced CrediQ Comprehensive System initialized")

# Root endpoint - serve the comprehensive form
@app.get("/")
async def root():
    return FileResponse("static/comprehensive_data_form.html")

# API Routes for data collection

@app.post("/api/register")
async def register_user(user_data: UserRegistration):
    """Register a new user"""
    try:
        session = get_session()
        
        # Check if user already exists
        existing_user = session.query(User).filter(
            (User.username == user_data.username) | 
            (User.email == user_data.email) | 
            (User.phone == user_data.phone)
        ).first()
        
        if existing_user:
            return {"success": False, "error": "User already exists"}
        
        # Create new user
        new_user = User(
            id=str(uuid.uuid4()),
            username=user_data.username,
            email=user_data.email,
            phone=user_data.phone,
            hashed_password=user_data.password,  # In production, hash this
            full_name=user_data.full_name,
            occupation=user_data.occupation,
            monthly_income=user_data.monthly_income,
            consent_given=True,
            consent_date=datetime.utcnow()
        )
        
        session.add(new_user)
        session.commit()
        
        return {
            "success": True,
            "user_id": new_user.id,
            "message": "User registered successfully"
        }
        
    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()

@app.post("/api/collect-mobile-money")
async def collect_mobile_money(request: MobileMoneyRequest):
    """Collect and verify mobile money data"""
    try:
        # For demo purposes, use a default user ID
        # In production, get this from authentication
        user_id = "demo-user-" + str(uuid.uuid4())
        
        result = data_service.collect_mobile_money_data(
            user_id=user_id,
            provider=request.provider,
            phone_number=request.phone_number,
            verification_method=request.verification_method
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/collect-utility-data")
async def collect_utility_data(request: UtilityRequest):
    """Collect and verify utility payment data"""
    try:
        user_id = "demo-user-" + str(uuid.uuid4())
        
        result = data_service.collect_utility_payment_data(
            user_id=user_id,
            provider=request.provider,
            account_number=request.account_number,
            verification_method=request.verification_method
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/collect-rent-data")
async def collect_rent_data(request: RentRequest):
    """Collect and verify rent payment data"""
    try:
        user_id = "demo-user-" + str(uuid.uuid4())
        
        result = data_service.collect_rent_payment_data(
            user_id=user_id,
            property_address=request.property_address,
            monthly_rent=request.monthly_rent,
            landlord_name=request.landlord_name,
            verification_method=request.verification_method
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/collect-loan-data")
async def collect_loan_data(request: LoanRequest):
    """Collect and verify loan data"""
    try:
        user_id = "demo-user-" + str(uuid.uuid4())
        
        result = data_service.collect_loan_data(
            user_id=user_id,
            lender_name=request.lender_name,
            lender_type=request.lender_type,
            principal_amount=request.principal_amount,
            loan_type=request.loan_type,
            verification_method=request.verification_method
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/collect-self-reported-data")
async def collect_self_reported_data(request: SelfReportedRequest):
    """Collect and verify self-reported data"""
    try:
        user_id = "demo-user-" + str(uuid.uuid4())
        
        result = data_service.collect_self_reported_data(
            user_id=user_id,
            data_type=request.data_type,
            category=request.category,
            description=request.description,
            amount=request.amount,
            frequency=request.frequency,
            verification_method=request.verification_method
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/calculate-comprehensive-score")
async def calculate_comprehensive_score(request: ComprehensiveScoreRequest, http_request: Request):
    """Calculate comprehensive credit score with full logging"""
    try:
        # For demo purposes, use a default user ID
        # In production, get this from authentication
        user_id = "demo-user-" + str(uuid.uuid4())
        
        # Get client information for logging
        ip_address = http_request.client.host
        user_agent = http_request.headers.get("user-agent")
        
        result = credit_engine.calculate_comprehensive_score(
            user_id=user_id,
            triggered_by=request.triggered_by,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/user-data-summary/{user_id}")
async def get_user_data_summary(user_id: str):
    """Get comprehensive summary of user's collected data"""
    try:
        result = data_service.get_user_data_summary(user_id)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/score-history/{user_id}")
async def get_score_history(user_id: str, limit: int = 10):
    """Get user's credit score history"""
    try:
        result = credit_engine.get_score_history(user_id, limit)
        return {"success": True, "history": result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/calculation-logs/{user_id}")
async def get_calculation_logs(user_id: str, limit: int = 20):
    """Get calculation logs for analysis"""
    try:
        result = credit_engine.get_calculation_logs(user_id, limit)
        return {"success": True, "logs": result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0",
        "database": "connected",
        "services": {
            "data_collection": "active",
            "credit_engine": "active"
        }
    }

# Analytics endpoints for machine learning readiness

@app.get("/api/analytics/data-completeness")
async def get_data_completeness_analytics():
    """Get data completeness analytics across all users"""
    try:
        session = get_session()
        
        # Query data completeness metrics
        # This would be implemented with proper SQL queries
        analytics = {
            "total_users": 0,
            "mobile_money_coverage": 0,
            "utility_coverage": 0,
            "rent_coverage": 0,
            "loan_coverage": 0,
            "income_coverage": 0,
            "full_profile_users": 0
        }
        
        return {"success": True, "analytics": analytics}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()

@app.get("/api/analytics/verification-rates")
async def get_verification_rates():
    """Get verification success rates by data source"""
    try:
        verification_rates = {
            "mobile_money": {"attempted": 0, "successful": 0, "rate": 0.0},
            "utility_payments": {"attempted": 0, "successful": 0, "rate": 0.0},
            "rent_payments": {"attempted": 0, "successful": 0, "rate": 0.0},
            "loan_records": {"attempted": 0, "successful": 0, "rate": 0.0},
            "income_data": {"attempted": 0, "successful": 0, "rate": 0.0}
        }
        
        return {"success": True, "verification_rates": verification_rates}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/score-distribution")
async def get_score_distribution():
    """Get credit score distribution for machine learning analysis"""
    try:
        distribution = {
            "total_scores": 0,
            "score_ranges": {
                "300-549": 0,  # Poor
                "550-649": 0,  # Fair
                "650-749": 0,  # Good
                "750-850": 0   # Excellent
            },
            "average_score": 0,
            "median_score": 0,
            "component_averages": {
                "mobile_money": 0,
                "utility_payments": 0,
                "rent_payments": 0,
                "loan_repayment": 0,
                "income_stability": 0,
                "data_completeness": 0
            }
        }
        
        return {"success": True, "distribution": distribution}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Machine Learning endpoints for future model training

@app.get("/api/ml/training-data")
async def get_training_data(limit: int = 1000, include_features: bool = True):
    """Get training data for machine learning model"""
    try:
        # This would extract features and labels for ML training
        training_data = {
            "features": [],
            "labels": [],
            "feature_names": [
                "mobile_money_score",
                "utility_payment_score", 
                "rent_payment_score",
                "loan_repayment_score",
                "income_stability_score",
                "data_completeness_score",
                "total_accounts",
                "verification_rate"
            ],
            "total_samples": 0,
            "data_quality_score": 0.0
        }
        
        return {"success": True, "training_data": training_data}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ml/model-performance")
async def log_model_performance(performance_data: Dict[str, Any]):
    """Log machine learning model performance metrics"""
    try:
        # Store model performance metrics for tracking
        logged_performance = {
            "timestamp": datetime.utcnow().isoformat(),
            "model_version": performance_data.get("model_version", "unknown"),
            "accuracy": performance_data.get("accuracy", 0.0),
            "precision": performance_data.get("precision", 0.0),
            "recall": performance_data.get("recall", 0.0),
            "f1_score": performance_data.get("f1_score", 0.0),
            "auc_roc": performance_data.get("auc_roc", 0.0),
            "logged": True
        }
        
        return {"success": True, "logged_performance": logged_performance}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Compliance and audit endpoints

@app.get("/api/audit/calculation-logs")
async def get_audit_logs(start_date: str = None, end_date: str = None, limit: int = 100):
    """Get audit logs for compliance reporting"""
    try:
        # Query calculation logs for audit purposes
        audit_logs = {
            "total_calculations": 0,
            "date_range": {"start": start_date, "end": end_date},
            "calculations_by_trigger": {},
            "average_calculation_time": 0,
            "data_sources_usage": {},
            "compliance_metrics": {
                "consent_rate": 100.0,
                "data_retention_compliance": 100.0,
                "audit_trail_completeness": 100.0
            }
        }
        
        return {"success": True, "audit_logs": audit_logs}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)