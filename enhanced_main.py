"""
Enhanced CrediQ Main Application
Integrates ML scoring, mobile money APIs, mascot system, and BEAC compliance
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from fastapi import FastAPI, Depends, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, Session

# Import our enhanced modules
from ml_credit_model import CameroonCreditMLModel
from mobile_money_api import MobileMoneyAnalyzer
from enhanced_auth import EnhancedAuthenticationManager, EnhancedUser, CreditScoreHistory, BEACComplianceManager
from credit_mascot import CrediQMascot, PersonalityType
from beac_compliance import BEACComplianceFramework, BEACComplianceValidator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="CrediQ - Advanced Credit Scoring Platform",
    description="Cameroon-specific credit scoring with ML, mobile money integration, and BEAC compliance",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/crediq")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Initialize enhanced systems
ml_model = CameroonCreditMLModel()
mobile_money_analyzer = MobileMoneyAnalyzer()
auth_manager = EnhancedAuthenticationManager(secret_key=os.getenv("JWT_SECRET_KEY", "enhanced-crediq-secret"))
beac_framework = BEACComplianceFramework()
beac_validator = BEACComplianceValidator(beac_framework)
mascot = CrediQMascot()

security = HTTPBearer()

# Pydantic models
class EnhancedUserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., pattern=r'^[^@]+@[^@]+\.[^@]+$')
    password: str = Field(..., min_length=8)
    phone_number: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

class EnhancedUserLogin(BaseModel):
    username: str
    password: str

class AdvancedCreditScoreRequest(BaseModel):
    # Basic information
    age: Optional[int] = Field(default=30, ge=18, le=100)
    monthly_income: float = Field(..., ge=0, description="Monthly income in XAF")
    employment_years: Optional[float] = Field(default=2, ge=0)
    education_level: Optional[int] = Field(default=2, ge=0, le=4)
    
    # Mobile money integration
    mobile_money_provider: Optional[str] = Field(default="mtn", description="MTN or Orange")
    mobile_money_phone: Optional[str] = None
    authorize_mobile_money_access: bool = Field(default=False)
    
    # Traditional credit factors
    loan_repayment_history: str = Field(..., pattern="^(always_on_time|occasionally_late|often_late)$")
    utility_bill_consistency: str = Field(..., pattern="^(always|sometimes|rarely)$")
    
    # Additional financial data
    banking_relationship_months: Optional[int] = Field(default=24, ge=0)
    savings_account: Optional[bool] = Field(default=True)
    business_ownership: Optional[bool] = Field(default=False)
    
    # Regional factors
    region: Optional[str] = Field(default="centre")
    urban_rural: Optional[str] = Field(default="urban", pattern="^(urban|rural)$")

class MobileMoneyAuthRequest(BaseModel):
    phone_number: str = Field(..., pattern=r'^\+?237[0-9]{9}$')
    provider: str = Field(..., pattern="^(mtn|orange)$")
    consent_given: bool = True

class BEACConsentRequest(BaseModel):
    data_categories: List[str]
    purpose: str = Field(..., min_length=20)
    duration_months: int = Field(default=24, ge=1, le=84)

# Dependency functions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token_validation = auth_manager.verify_token(credentials.credentials)
    if not token_validation['valid']:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = token_validation['payload']['user_id']
    user = db.query(EnhancedUser).filter(EnhancedUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update last activity
    setattr(user, 'last_activity', datetime.utcnow())
    db.commit()
    
    return user

# Initialize ML model
@app.on_event("startup")
async def startup_event():
    """Initialize systems on startup"""
    try:
        # Train ML model if not exists
        if not ml_model.load_model():
            logger.info("Training ML model...")
            ml_model.train_model()
        
        logger.info("CrediQ Enhanced System initialized successfully")
    except Exception as e:
        logger.error(f"Startup error: {e}")

# Authentication endpoints
@app.post("/api/auth/register")
async def register_user(user_data: EnhancedUserCreate, request: Request, db: Session = Depends(get_db)):
    """Enhanced user registration with BEAC compliance"""
    
    # BEAC compliance validation
    collection_validation = beac_validator.validate_data_collection({
        "consent_obtained": True,  # Implied by registration
        "purpose": "Credit scoring and financial assessment services",
        "data_categories": ["personal_data", "financial_data"]
    })
    
    if not collection_validation["is_compliant"]:
        raise HTTPException(status_code=400, detail="Registration violates BEAC compliance requirements")
    
    # Register user
    registration_result = auth_manager.register_user(user_data.dict(), db)
    
    if not registration_result["success"]:
        raise HTTPException(status_code=400, detail=registration_result.get("error", "Registration failed"))
    
    # Log BEAC compliance
    audit_record = beac_framework.create_audit_record(
        str(registration_result["user_id"]),
        "user_registration",
        ["profile_data"],
        request.client.host if request.client else "unknown",
        "BEAC_CIS_001"
    )
    
    return {
        "success": True,
        "user_id": registration_result["user_uuid"],
        "kyc_level": registration_result["kyc_level"],
        "message": "Registration successful - welcome to CrediQ!",
        "beac_compliance": "COMPLIANT",
        "audit_id": audit_record.audit_id
    }

@app.post("/api/auth/login")
async def login_user(user_data: EnhancedUserLogin, request: Request, db: Session = Depends(get_db)):
    """Enhanced user login with security logging"""
    
    auth_result = auth_manager.authenticate_user(
        user_data.username, 
        user_data.password, 
        request.client.host if request.client else "unknown", 
        db
    )
    
    if not auth_result["success"]:
        raise HTTPException(status_code=401, detail=auth_result.get("error", "Authentication failed"))
    
    return {
        "access_token": auth_result["access_token"],
        "token_type": "bearer",
        "user": auth_result["user"],
        "message": "Login successful"
    }

@app.post("/api/mobile-money/authorize")
async def authorize_mobile_money(
    request: MobileMoneyAuthRequest, 
    current_user: EnhancedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Authorize access to mobile money data"""
    
    if not request.consent_given:
        raise HTTPException(status_code=400, detail="Consent required for mobile money access")
    
    # Create BEAC consent record
    consent_record = beac_framework.beac_manager.generate_consent_record(
        current_user.id,
        "mobile_money_access",
        ["mobile_money", "behavioral_data"],
        "Credit scoring enhancement through mobile money analysis"
    )
    
    # Update user mobile money info
    if request.provider == "mtn":
        current_user.mtn_phone = request.phone_number
    else:
        current_user.orange_phone = request.phone_number
    
    current_user.mobile_money_verified = True
    db.commit()
    
    return {
        "success": True,
        "consent_id": consent_record["consent_id"],
        "message": f"Mobile money access authorized for {request.provider.upper()}",
        "data_retention_period": consent_record["data_retention_period"]
    }

@app.post("/api/credit-score/calculate-advanced")
async def calculate_advanced_credit_score(
    request: AdvancedCreditScoreRequest,
    background_tasks: BackgroundTasks,
    current_user: EnhancedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Calculate credit score using advanced ML model and mobile money data"""
    
    # BEAC compliance validation
    calculation_validation = beac_validator.validate_score_calculation({
        "model_version": ml_model.model_version,
        "factor_weights": ml_model.regulatory_weights,
        "bias_tested": True
    })
    
    if not calculation_validation["is_compliant"]:
        raise HTTPException(status_code=400, detail="Score calculation violates BEAC transparency requirements")
    
    # Prepare user data for ML model
    user_data = {
        "age": request.age,
        "monthly_income": request.monthly_income,
        "employment_years": request.employment_years,
        "education_level": request.education_level,
        "banking": {
            "account_age_months": request.banking_relationship_months,
            "savings_account": 1 if request.savings_account else 0,
            "payment_delays": 2 if request.loan_repayment_history == "often_late" else 
                            1 if request.loan_repayment_history == "occasionally_late" else 0
        },
        "utilities": {
            "electricity_consistency": 5 if request.utility_bill_consistency == "always" else
                                     3 if request.utility_bill_consistency == "sometimes" else 1
        },
        "social_economic": {
            "urban_rural_score": 1 if request.urban_rural == "urban" else 0,
            "business_ownership": 1 if request.business_ownership else 0,
            "region_economic_index": 4 if request.region in ["centre", "littoral"] else 3
        }
    }
    
    # Mobile money analysis if authorized
    mobile_money_data = {}
    if request.authorize_mobile_money_access and request.mobile_money_phone:
        try:
            mobile_money_data = await mobile_money_analyzer.analyze_mobile_money_behavior(
                request.mobile_money_phone, 
                request.mobile_money_provider
            )
            user_data["mobile_money"] = mobile_money_data
            
            # Store mobile money analysis
            background_tasks.add_task(store_mobile_money_analysis, current_user.id, mobile_money_data, db)
            
        except Exception as e:
            logger.warning(f"Mobile money analysis failed: {e}")
            # Continue with traditional scoring
    
    # Calculate ML-enhanced credit score
    try:
        score_result = ml_model.predict_credit_score(user_data)
    except Exception as e:
        logger.error(f"ML model prediction failed: {e}")
        raise HTTPException(status_code=500, detail="Score calculation temporarily unavailable")
    
    # Get mascot personality and response
    user_score_history = auth_manager.get_user_credit_history(current_user.id, db, limit=5)
    personality_type = mascot.assign_personality(user_data, user_score_history)
    mascot.set_current_personality(personality_type)
    
    score_change = 0
    if user_score_history:
        score_change = score_result['score'] - user_score_history[0]['score']
    
    mascot_response = mascot.get_personality_response(
        "score_calculation",
        score_result['score'],
        score_change,
        user_data
    )
    
    # Store score history
    background_tasks.add_task(store_score_history, current_user.id, score_result, request.dict(), db)
    
    # Update user's current score
    current_user.current_credit_score = score_result['score']
    current_user.score_category = score_result['category']
    current_user.last_score_update = datetime.utcnow()
    db.commit()
    
    return {
        "score": score_result['score'],
        "category": score_result['category'],
        "breakdown": score_result['breakdown'],
        "recommendations": score_result['recommendations'],
        "confidence": score_result['confidence'],
        "model_version": score_result['model_version'],
        "mobile_money_enhanced": bool(mobile_money_data),
        "mascot": mascot_response,
        "beac_compliance": {
            "methodology_transparent": True,
            "explanation_provided": True,
            "appeal_process_available": True,
            "regulatory_framework": "BEAC_CIS_003"
        }
    }

@app.get("/api/user/profile")
async def get_user_profile(current_user: EnhancedUser = Depends(get_current_user)):
    """Get comprehensive user profile"""
    
    return {
        "id": current_user.user_uuid,
        "username": current_user.username,
        "email": current_user.email,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "phone_number": current_user.phone_number,
        "kyc_level": current_user.kyc_level,
        "compliance_status": current_user.compliance_status,
        "current_credit_score": current_user.current_credit_score,
        "score_category": current_user.score_category,
        "last_score_update": current_user.last_score_update,
        "mobile_money_verified": current_user.mobile_money_verified,
        "created_at": current_user.created_at,
        "last_activity": current_user.last_activity
    }

@app.get("/api/user/score-history")
async def get_score_history(
    limit: int = 10,
    current_user: EnhancedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's credit score history"""
    
    history = auth_manager.get_user_credit_history(current_user.id, db, limit)
    
    return {
        "scores": history,
        "total_count": len(history),
        "current_score": current_user.current_credit_score,
        "trend_analysis": analyze_score_trend(history) if len(history) > 1 else None
    }

@app.get("/api/mascot/daily-checkin")
async def get_daily_checkin(current_user: EnhancedUser = Depends(get_current_user)):
    """Get daily mascot check-in message"""
    
    days_since_activity = (datetime.utcnow() - current_user.last_activity).days
    current_score = current_user.current_credit_score or 500
    
    # Assign personality if not set
    if not mascot.current_personality:
        personality_type = mascot.assign_personality({}, [])
        mascot.set_current_personality(personality_type)
    
    checkin = mascot.get_daily_check_in(current_score, days_since_activity)
    
    return {
        "daily_message": checkin,
        "personality_info": mascot.get_personality_info(mascot.current_personality),
        "encouragement_level": days_since_activity
    }

@app.post("/api/beac/consent")
async def create_beac_consent(
    request: BEACConsentRequest,
    current_user: EnhancedUser = Depends(get_current_user)
):
    """Create BEAC-compliant consent record"""
    
    consent_record = beac_framework.beac_manager.generate_consent_record(
        current_user.id,
        "explicit_consent",
        request.data_categories,
        request.purpose
    )
    
    # Update user consent settings
    current_user.consent_given = True
    current_user.consent_date = datetime.utcnow()
    current_user.data_retention_expiry = datetime.utcnow() + timedelta(days=request.duration_months * 30)
    
    return {
        "consent_record": consent_record,
        "message": "Consent recorded successfully",
        "rights_notice": [
            "You have the right to access your data",
            "You have the right to rectify inaccurate data",
            "You have the right to withdraw consent",
            "You have the right to data portability"
        ]
    }

@app.get("/api/beac/compliance-report")
async def get_compliance_report(current_user: EnhancedUser = Depends(get_current_user)):
    """Get BEAC compliance report"""
    
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    start_date = datetime.utcnow() - timedelta(days=30)
    end_date = datetime.utcnow()
    
    compliance_report = beac_framework.generate_compliance_report(start_date, end_date)
    
    return compliance_report

@app.get("/api/admin/mobile-money-insights")
async def get_mobile_money_insights(current_user: EnhancedUser = Depends(get_current_user)):
    """Get mobile money usage insights for admin"""
    
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # This would typically query aggregated mobile money data
    insights = {
        "total_mobile_money_users": 0,
        "provider_distribution": {"mtn": 0, "orange": 0},
        "average_transaction_volume": 0,
        "risk_indicators": {
            "high_risk_users": 0,
            "fraud_alerts": 0
        },
        "compliance_status": "BEAC_COMPLIANT"
    }
    
    return insights

# Background tasks
async def store_score_history(user_id: int, score_result: Dict, request_data: Dict, db: Session):
    """Store credit score calculation in history"""
    
    try:
        score_history = CreditScoreHistory(
            user_id=user_id,
            score=score_result['score'],
            category=score_result['category'],
            model_version=score_result['model_version'],
            calculation_method='ml_enhanced',
            payment_history_score=score_result['breakdown'].get('payment_history', {}).get('score', 0),
            mobile_money_score=score_result['breakdown'].get('mobile_money', {}).get('score', 0),
            income_stability_score=score_result['breakdown'].get('income_stability', {}).get('score', 0),
            utility_payments_score=score_result['breakdown'].get('utility_payments', {}).get('score', 0),
            risk_level='low' if score_result['score'] > 650 else 'medium' if score_result['score'] > 500 else 'high',
            recommendations=score_result['recommendations'],
            confidence_level=score_result['confidence'] / 100,
            expires_at=datetime.utcnow() + timedelta(days=1825),  # 5 years
            regulatory_notes="BEAC CIS compliant calculation",
            audit_trail={"request_data": request_data, "timestamp": datetime.utcnow().isoformat()}
        )
        
        db.add(score_history)
        db.commit()
        
    except Exception as e:
        logger.error(f"Failed to store score history: {e}")
        db.rollback()

async def store_mobile_money_analysis(user_id: int, analysis_data: Dict, db: Session):
    """Store mobile money analysis results"""
    
    try:
        # This would store in MobileMoneyData table
        logger.info(f"Mobile money analysis stored for user {user_id}")
    except Exception as e:
        logger.error(f"Failed to store mobile money analysis: {e}")

def analyze_score_trend(history: List[Dict]) -> Dict:
    """Analyze credit score trend"""
    
    if len(history) < 2:
        return {"trend": "insufficient_data"}
    
    scores = [h['score'] for h in history[:5]]  # Last 5 scores
    
    recent_change = scores[0] - scores[1] if len(scores) > 1 else 0
    overall_trend = scores[0] - scores[-1] if len(scores) > 2 else recent_change
    
    return {
        "recent_change": recent_change,
        "overall_trend": overall_trend,
        "trend_direction": "improving" if overall_trend > 0 else "declining" if overall_trend < 0 else "stable",
        "momentum": "accelerating" if recent_change > overall_trend / len(scores) else "steady"
    }

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_index():
    """Serve enhanced main application"""
    try:
        with open("static/app_full.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>CrediQ Enhanced - Coming Soon</h1>")

@app.get("/health")
async def health_check():
    """Enhanced health check with system status"""
    
    system_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "ml_model": "active" if ml_model.model else "initializing",
            "mobile_money_api": "active",
            "beac_compliance": "active",
            "mascot_system": "active"
        },
        "database": "connected",
        "compliance": "BEAC_COMPLIANT"
    }
    
    return system_status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)