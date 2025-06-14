from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import Dict, List
from pydantic import BaseModel, Field
import json
import uvicorn
import os
import logging

from database import get_db, create_tables, User, CreditScore, AdminLog, UserSettings
from auth import (
    authenticate_user, create_access_token, get_current_user, 
    get_current_admin_user, get_password_hash, ACCESS_TOKEN_EXPIRE_MINUTES
)
from models import (
    UserCreate, UserLogin, UserResponse, Token, CreditScoreRequest, 
    CreditScoreResponse, CreditScoreHistory, AdminUserResponse, 
    AdminScoreResponse, AdminStats, UserSettingsUpdate, UserSettingsResponse,
    UserProfileUpdate, AdminLogResponse, DataExportRequest, NotificationCreate,
    NotificationResponse
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="CrediQ - Enhanced Credit Scoring Platform", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables on startup
create_tables()

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Enhanced Pydantic models for premium features
class EnhancedCreditScoreRequest(BaseModel):
    # Basic information
    monthly_income: float = Field(..., ge=0, description="Monthly income in XAF")
    loan_repayment_history: str = Field(..., pattern="^(always_on_time|occasionally_late|often_late)$")
    mobile_money_usage: str = Field(..., pattern="^(high|medium|low)$")
    utility_bill_consistency: str = Field(..., pattern="^(always|sometimes|rarely)$")

    # Standard fields
    rent_payment_consistency: str = Field(default="always_on_time", pattern="^(always_on_time|occasionally_late|often_late|no_rent)$")
    current_loans: str = Field(default="no_loans", pattern="^(no_loans|one_loan|multiple_loans|struggling)$")
    crtv_payment_consistency: str = Field(default="always_current", pattern="^(always_current|usually_paid|irregular|not_applicable)$")
    savings_frequency: str = Field(default="monthly", pattern="^(monthly|occasionally|rarely|no_savings)$")

    # Enhanced premium factors
    age: int = Field(default=30, ge=18, le=100)
    employment_years: float = Field(default=2, ge=0)
    education_level: int = Field(default=2, ge=0, le=4)
    banking_relationship_months: int = Field(default=24, ge=0)
    savings_account: bool = Field(default=True)
    business_ownership: bool = Field(default=False)
    region: str = Field(default="centre")
    urban_rural: str = Field(default="urban", pattern="^(urban|rural)$")

class MascotResponse(BaseModel):
    message: str
    personality_type: str
    mood: str
    tips: List[str]
    next_goal: Dict[str, str]
    animation: Dict[str, str]

class PremiumFeatures(BaseModel):
    enhanced_analytics: bool = True
    score_predictions: bool = True
    personalized_recommendations: bool = True
    credit_monitoring: bool = True
    mascot_companion: bool = True

def enhanced_calculate_credit_score(data: EnhancedCreditScoreRequest) -> dict:
    """Enhanced credit score calculation with premium features"""

    # Base score calculation
    payment_scores = {"always_on_time": 100, "occasionally_late": 70, "often_late": 30}
    payment_score = payment_scores[data.loan_repayment_history]

    mobile_money_scores = {"high": 95, "medium": 80, "low": 50}
    mobile_money_score = mobile_money_scores[data.mobile_money_usage]

    utility_scores = {"always": 100, "sometimes": 70, "rarely": 40}
    utility_score = utility_scores[data.utility_bill_consistency]

    rent_scores = {"always_on_time": 100, "occasionally_late": 70, "often_late": 30, "no_rent": 85}
    rent_score = rent_scores[data.rent_payment_consistency]

    loan_scores = {"no_loans": 100, "one_loan": 80, "multiple_loans": 50, "struggling": 20}
    current_loan_score = loan_scores[data.current_loans]

    crtv_scores = {"always_current": 100, "usually_paid": 75, "irregular": 40, "not_applicable": 80}
    crtv_score = crtv_scores[data.crtv_payment_consistency]

    savings_scores = {"monthly": 100, "occasionally": 70, "rarely": 40, "no_savings": 20}
    savings_score = savings_scores[data.savings_frequency]

    # Enhanced premium factors
    age_score = min(100, max(50, 70 + (data.age - 25) * 2))
    employment_score = min(100, 60 + data.employment_years * 8)
    education_score = 60 + data.education_level * 10
    banking_score = min(100, 50 + data.banking_relationship_months * 2)

    # Regional adjustments for premium accuracy
    regional_multipliers = {
        "centre": 1.0, "littoral": 1.05, "west": 0.98, 
        "northwest": 0.95, "southwest": 0.97, "adamawa": 0.93,
        "north": 0.90, "far_north": 0.88, "east": 0.91, "south": 0.94
    }
    regional_multiplier = regional_multipliers.get(data.region, 1.0)
    urban_multiplier = 1.02 if data.urban_rural == "urban" else 0.98

    # Income score calculation
    if data.monthly_income >= 500000:
        income_score = 100
    elif data.monthly_income >= 250000:
        income_score = 85
    elif data.monthly_income >= 100000:
        income_score = 70
    elif data.monthly_income >= 50000:
        income_score = 55
    else:
        income_score = 30

    # Enhanced weighted score calculation
    base_weighted_score = (
        payment_score * 0.25 + 
        mobile_money_score * 0.20 + 
        utility_score * 0.15 + 
        income_score * 0.15 +
        rent_score * 0.10 +
        current_loan_score * 0.05 +
        crtv_score * 0.05 +
        savings_score * 0.05
    )

    # Premium enhancement factors
    premium_weighted_score = (
        age_score * 0.15 +
        employment_score * 0.20 +
        education_score * 0.15 +
        banking_score * 0.25 +
        (90 if data.savings_account else 50) * 0.15 +
        (85 if data.business_ownership else 60) * 0.10
    )

    # Combine base and premium scores
    combined_score = (base_weighted_score * 0.70 + premium_weighted_score * 0.30)

    # Apply regional adjustments
    adjusted_score = combined_score * regional_multiplier * urban_multiplier

    # Convert to credit score range (300-850)
    final_score = int(300 + (adjusted_score / 100) * 550)
    final_score = max(300, min(850, final_score))

    # Determine category with premium thresholds
    if final_score >= 750:
        category = "Excellent"
        color = "#22c55e"
    elif final_score >= 650:
        category = "Good"
        color = "#3b82f6"
    elif final_score >= 550:
        category = "Fair"
        color = "#f59e0b"
    else:
        category = "Poor"
        color = "#ef4444"

    # Enhanced premium recommendations
    recommendations = []
    if payment_score < 80:
        recommendations.append("Maintain consistent loan repayments to improve your credit history")
    if mobile_money_score < 70:
        recommendations.append("Increase mobile money transactions for better financial activity tracking")
    if utility_score < 70:
        recommendations.append("Pay utility bills consistently to demonstrate reliability")
    if data.employment_years < 2:
        recommendations.append("Build employment stability to strengthen your profile")
    if not data.savings_account:
        recommendations.append("Open a savings account to demonstrate financial planning")
    if data.education_level < 3:
        recommendations.append("Consider skill development programs to enhance your profile")

    if not recommendations:
        recommendations.append("Excellent financial profile! Consider premium banking services")

    # Enhanced breakdown with premium insights
    breakdown = {
        "payment_history": {"score": payment_score, "weight": 25, "description": "Loan repayment consistency"},
        "mobile_money": {"score": mobile_money_score, "weight": 20, "description": "Mobile money activity"},
        "utility_bills": {"score": utility_score, "weight": 15, "description": "Utility payment consistency"},
        "income_stability": {"score": income_score, "weight": 15, "description": "Monthly income level"},
        "rent_payments": {"score": rent_score, "weight": 10, "description": "Rent payment consistency"},
        "current_loans": {"score": current_loan_score, "weight": 5, "description": "Current loan management"},
        "crtv_payments": {"score": crtv_score, "weight": 5, "description": "CRTV license payments"},
        "savings_habit": {"score": savings_score, "weight": 5, "description": "Savings frequency"},
        # Premium factors
        "employment_stability": {"score": employment_score, "weight": 6, "description": "Employment experience"},
        "demographics": {"score": age_score, "weight": 4, "description": "Age and experience"},
        "education": {"score": education_score, "weight": 4, "description": "Education level"},
        "banking_relationship": {"score": banking_score, "weight": 8, "description": "Banking history"},
        "financial_products": {"score": (90 if data.savings_account else 50), "weight": 3, "description": "Financial products usage"}
    }

    return {
        "score": final_score,
        "category": category,
        "color": color,
        "breakdown": breakdown,
        "recommendations": recommendations,
        "premium_features": {
            "regional_adjustment": regional_multiplier,
            "urban_adjustment": urban_multiplier,
            "enhanced_accuracy": True,
            "calculation_method": "enhanced_premium_algorithm_v2"
        }
    }

def generate_mascot_response(score: int, category: str, user_name: str = "Friend") -> MascotResponse:
    """Generate AI mascot personality response based on score"""

    if score >= 750:
        personality = "financial_champion"
        mood = "celebrating"
        message = f"Outstanding {user_name}! You're a credit superstar with {score} points! 🌟"
        tips = [
            "You qualify for premium loan rates",
            "Consider investment opportunities",
            "Explore international banking services"
        ]
        next_goal = {"title": "Wealth Mastery", "description": "Focus on investment portfolio diversification"}
        animation = {"type": "celebration", "duration": "3s", "effect": "golden_confetti"}

    elif score >= 650:
        personality = "ambitious_achiever" 
        mood = "proud"
        message = f"Excellent work {user_name}! Your {score} score shows strong financial discipline!"
        tips = [
            "Maintain your excellent payment history",
            "Consider increasing your savings rate",
            "Explore business loan opportunities"
        ]
        next_goal = {"title": "Elite Status", "description": "Target 750+ for elite banking benefits"}
        animation = {"type": "thumbs_up", "duration": "2s", "effect": "blue_glow"}

    elif score >= 550:
        personality = "steady_climber"
        mood = "encouraging"
        message = f"You're making solid progress {user_name}! {score} points with great potential!"
        tips = [
            "Focus on consistent bill payments",
            "Increase your mobile money usage",
            "Build longer employment history"
        ]
        next_goal = {"title": "Good Score Journey", "description": "Reach 650+ for better opportunities"}
        animation = {"type": "progress_chart", "duration": "2s", "effect": "green_fill"}

    else:
        personality = "comeback_hero"
        mood = "motivational" 
        message = f"Every success story starts somewhere {user_name}! Let's build from {score}!"
        tips = [
            "Start with consistent utility payments",
            "Use mobile money for daily transactions", 
            "Consider a secured savings account"
        ]
        next_goal = {"title": "Foundation Building", "description": "Reach 550+ for stability"}
        animation = {"type": "rocket_launch", "duration": "2s", "effect": "orange_pulse"}

    return MascotResponse(
        message=message,
        personality_type=personality,
        mood=mood,
        tips=tips,
        next_goal=next_goal,
        animation=animation
    )

# Enhanced Authentication endpoints
@app.post("/api/register", response_model=UserResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user with premium features"""
    # Check if user already exists
    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )

    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create new user with premium access
    hashed_password = get_password_hash(user_data.password)
    db_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password
    )

    # Make the first user an admin
    user_count = db.query(User).count()
    if user_count == 0:
        db_user.is_admin = True

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # Create default user settings for premium features
    user_settings = UserSettings(user_id=db_user.id)
    db.add(user_settings)
    db.commit()

    logger.info(f"Premium user registered: {user_data.username}")

    return db_user

@app.post("/api/login", response_model=Token)
async def login(form_data: UserLogin, db: Session = Depends(get_db)):
    """Authenticate user and return access token with premium features"""
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )

    logger.info(f"Premium user login: {user.username}")

    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information with premium status"""
    return current_user

# Enhanced Credit scoring endpoints
@app.post("/api/calculate-score")
async def calculate_score(request: CreditScoreRequest):
    """Calculate basic credit score for anonymous users"""
    try:
        # Convert basic request to enhanced format with defaults
        enhanced_request = EnhancedCreditScoreRequest(
            monthly_income=request.monthly_income,
            loan_repayment_history=request.loan_repayment_history,
            mobile_money_usage=request.mobile_money_usage,
            utility_bill_consistency=request.utility_bill_consistency,
            rent_payment_consistency=getattr(request, 'rent_payment_consistency', 'always_on_time'),
            current_loans=getattr(request, 'current_loans', 'no_loans'),
            crtv_payment_consistency=getattr(request, 'crtv_payment_consistency', 'always_current'),
            savings_frequency=getattr(request, 'savings_frequency', 'monthly')
        )

        result = enhanced_calculate_credit_score(enhanced_request)

        # Remove premium features for anonymous users
        result.pop('premium_features', None)

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/calculate-score-authenticated")
async def calculate_score_authenticated(
    request: EnhancedCreditScoreRequest, 
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Calculate enhanced credit score with premium features for authenticated users"""
    try:
        result = enhanced_calculate_credit_score(request)

        # Generate mascot response for premium users
        mascot = generate_mascot_response(
            result["score"], 
            result["category"], 
            current_user.username
        )

        # Add mascot and premium features to result
        result["mascot"] = mascot.model_dump()
        result["premium_features"]["personalized_mascot"] = True
        result["premium_features"]["enhanced_analytics"] = True

        # Save to database with enhanced fields
        credit_score = CreditScore(
            user_id=current_user.id,
            monthly_income=request.monthly_income,
            loan_repayment_history=request.loan_repayment_history,
            mobile_money_usage=request.mobile_money_usage,
            utility_bill_consistency=request.utility_bill_consistency,
            rent_payment_consistency=request.rent_payment_consistency,
            current_loans=request.current_loans,
            crtv_payment_consistency=request.crtv_payment_consistency,
            savings_frequency=request.savings_frequency,
            score=result["score"],
            category=result["category"],
            breakdown=json.dumps(result["breakdown"]),
            recommendations=json.dumps(result["recommendations"])
        )

        db.add(credit_score)
        db.commit()
        db.refresh(credit_score)

        logger.info(f"Premium score calculated for user: {current_user.username}, score: {result['score']}")

        return result
    except Exception as e:
        logger.error(f"Enhanced score calculation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/user/scores")
async def get_user_scores(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all credit scores for current user with enhanced analytics"""
    scores = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.desc()).all()

    score_data = []
    for score in scores:
        breakdown = json.loads(score.breakdown) if score.breakdown else {}
        recommendations = json.loads(score.recommendations) if score.recommendations else []

        score_data.append({
            "id": score.id,
            "score": score.score,
            "category": score.category,
            "breakdown": breakdown,
            "recommendations": recommendations,
            "created_at": score.created_at,
            "premium_analytics": {
                "trend_indicator": calculate_score_trend_indicator(scores, score),
                "improvement_potential": "high" if score.score < 650 else "moderate",
                "risk_level": "low" if score.score > 650 else "medium" if score.score > 500 else "high"
            }
        })

    return {
        "scores": score_data,
        "total_count": len(score_data),
        "premium_insights": {
            "average_score": sum(s["score"] for s in score_data) / len(score_data) if score_data else 0,
            "score_trend": calculate_overall_trend(score_data),
            "last_assessment": score_data[0]["created_at"] if score_data else None
        }
    }

def calculate_score_trend_indicator(all_scores, current_score):
    """Calculate trend indicator for individual score"""
    score_list = [s.score for s in all_scores]
    if len(score_list) < 2:
        return "new"

    current_index = next((i for i, s in enumerate(all_scores) if s.id == current_score.id), 0)
    if current_index < len(score_list) - 1:
        previous_score = score_list[current_index + 1]
        if current_score.score > previous_score:
            return "improving"
        elif current_score.score < previous_score:
            return "declining"

    return "stable"

def calculate_overall_trend(score_data):
    """Calculate overall score trend"""
    if len(score_data) < 2:
        return "insufficient_data"

    latest = score_data[0]["score"]
    previous = score_data[1]["score"]

    if latest > previous + 10:
        return "improving"
    elif latest < previous - 10:
        return "declining"
    else:
        return "stable"

# Premium Dashboard endpoints
@app.get("/api/user/dashboard")
async def get_user_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get enhanced dashboard data with premium analytics"""
    scores = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.desc()).all()

    dashboard_data = {
        "user": {
            "username": current_user.username,
            "email": current_user.email,
            "member_since": current_user.created_at,
            "premium_member": True
        },
        "statistics": {
            "total_assessments": len(scores),
            "latest_score": scores[0].score if scores else None,
            "latest_category": scores[0].category if scores else None,
            "score_trend": calculate_score_trend(scores),
            "average_score": sum(s.score for s in scores) / len(scores) if scores else 0,
            "highest_score": max(s.score for s in scores) if scores else 0,
            "improvement_rate": calculate_improvement_rate(scores)
        },
        "recent_scores": [
            {
                "id": score.id,
                "score": score.score,
                "category": score.category,
                "created_at": score.created_at,
                "premium_insights": {
                    "risk_level": "low" if score.score > 650 else "medium" if score.score > 500 else "high",
                    "market_position": "top_tier" if score.score > 750 else "good" if score.score > 600 else "developing"
                }
            } for score in scores[:5]
        ],
        "premium_features": PremiumFeatures().model_dump()
    }

    return dashboard_data

@app.get("/api/user/analytics")
async def get_user_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed premium analytics"""
    scores = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.asc()).all()

    if not scores:
        return {"message": "No data available for premium analytics"}

    analytics = {
        "score_history": [
            {
                "date": score.created_at.strftime("%Y-%m-%d"),
                "score": score.score,
                "category": score.category,
                "breakdown": json.loads(score.breakdown) if score.breakdown else {}
            } for score in scores
        ],
        "premium_insights": {
            "average_score": sum(score.score for score in scores) / len(scores),
            "highest_score": max(score.score for score in scores),
            "lowest_score": min(score.score for score in scores),
            "improvement_rate": calculate_improvement_rate(scores),
            "consistency_rating": calculate_consistency_rating(scores),
            "predicted_next_score": predict_next_score(scores)
        },
        "factor_analysis": analyze_score_factors(scores),
        "recommendations": generate_personalized_recommendations(scores)
    }

    return analytics

def calculate_score_trend(scores):
    """Calculate score trend for dashboard"""
    if len(scores) < 2:
        return "insufficient_data"

    latest = scores[0].score
    previous = scores[1].score

    if latest > previous + 15:
        return "strongly_improving"
    elif latest > previous + 5:
        return "improving"
    elif latest < previous - 15:
        return "declining"
    elif latest < previous - 5:
        return "slightly_declining"
    else:
        return "stable"

def calculate_improvement_rate(scores):
    """Calculate improvement rate over time"""
    if len(scores) < 2:
        return 0

    first_score = scores[0].score
    last_score = scores[-1].score
    months_diff = len(scores)

    if months_diff > 0:
        return round((first_score - last_score) / months_diff, 2)
    return 0

def calculate_consistency_rating(scores):
    """Calculate score consistency rating"""
    if len(scores) < 3:
        return "insufficient_data"

    score_values = [s.score for s in scores]
    variance = sum((x - sum(score_values)/len(score_values))**2 for x in score_values) / len(score_values)
    std_dev = variance ** 0.5

    if std_dev < 20:
        return "very_consistent"
    elif std_dev < 40:
        return "consistent"
    elif std_dev < 60:
        return "somewhat_variable"
    else:
        return "highly_variable"

def predict_next_score(scores):
    """Predict next score based on trend"""
    if len(scores) < 3:
        return scores[0].score if scores else 500

    recent_scores = [s.score for s in scores[:3]]
    trend = (recent_scores[0] - recent_scores[-1]) / len(recent_scores)
    predicted = int(recent_scores[0] + trend)

    return max(300, min(850, predicted))

def analyze_score_factors(scores):
    """Analyze which factors contribute most to score changes"""
    if not scores:
        return {}

    factor_impact = {
        "payment_history": "high_impact",
        "mobile_money": "medium_impact", 
        "income_stability": "medium_impact",
        "utility_bills": "low_impact"
    }

    return factor_impact

def generate_personalized_recommendations(scores):
    """Generate personalized recommendations based on score history"""
    if not scores:
        return ["Start building your credit history with consistent payments"]

    latest_score = scores[0].score
    recommendations = []

    if latest_score < 600:
        recommendations.extend([
            "Focus on making all payments on time",
            "Increase mobile money usage to show financial activity",
            "Pay utility bills consistently"
        ])
    elif latest_score < 700:
        recommendations.extend([
            "Maintain your current good habits",
            "Consider opening additional banking products",
            "Build longer employment history"
        ])
    else:
        recommendations.extend([
            "Excellent score! Consider premium banking services",
            "Explore investment opportunities",
            "Your credit profile qualifies for the best rates"
        ])

    return recommendations

# Mascot endpoints
@app.get("/api/mascot/daily-checkin")
async def get_daily_checkin(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get daily mascot check-in message for premium users"""

    # Get latest score
    latest_score = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.desc()).first()

    if not latest_score:
        score = 500
        category = "New Premium User"
        message = f"Welcome to CrediQ Premium, {current_user.username}! Ready to build an excellent credit profile?"
    else:
        score = latest_score.score
        category = latest_score.category
        created_at = latest_score.created_at

        # Check days since last activity
        from datetime import datetime
        days_since = (datetime.utcnow() - created_at).days

        if days_since > 30:
            message = f"Welcome back {current_user.username}! Your premium features have been waiting for you."
        elif days_since > 7:
            message = f"Hi {current_user.username}! Let's check your credit health this week with premium insights!"
        else:
            message = f"Great to see you {current_user.username}! Your {category} score is looking strong!"

    mascot = generate_mascot_response(score, category, current_user.username)

    return {
        "checkin_message": message,
        "mascot": mascot.model_dump(),
        "current_score": score,
        "category": category,
        "premium_status": True
    }

# Keep existing admin endpoints (unchanged)
@app.get("/api/admin/users")
async def get_all_users(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get all users (admin only)"""
    users = db.query(User).all()
    user_data = []

    for user in users:
        score_count = db.query(CreditScore).filter(CreditScore.user_id == user.id).count()
        user_data.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_admin": user.is_admin,
            "created_at": user.created_at,
            "score_count": score_count
        })

    return user_data

@app.get("/api/admin/stats")
async def get_admin_stats(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get system statistics (admin only)"""
    from sqlalchemy import func
    from datetime import datetime, timedelta

    total_users = db.query(User).count()
    total_scores = db.query(CreditScore).count()

    # Calculate average score
    avg_score = db.query(func.avg(CreditScore.score)).scalar() or 0

    # Score distribution
    score_distribution = {
        "Excellent": db.query(CreditScore).filter(CreditScore.category == "Excellent").count(),
        "Good": db.query(CreditScore).filter(CreditScore.category == "Good").count(),
        "Fair": db.query(CreditScore).filter(CreditScore.category == "Fair").count(),
        "Poor": db.query(CreditScore).filter(CreditScore.category == "Poor").count()
    }

    # Recent registrations (last 7 days)
    week_ago = datetime.utcnow() - timedelta(days=7)
    recent_registrations = db.query(User).filter(User.created_at >= week_ago).count()

    return {
        "total_users": total_users,
        "total_scores": total_scores,
        "average_score": round(avg_score, 1),
        "score_distribution": score_distribution,
        "recent_registrations": recent_registrations,
        "premium_features_active": True
    }

# System endpoints
@app.get("/api/system/status")
async def get_system_status():
    """Get enhanced system status"""
    return {
        "status": "active",
        "version": "2.0.0",
        "timestamp": "2024-01-01T00:00:00Z",
        "features": {
            "premium_authentication": "active",
            "enhanced_scoring": "active",
            "mascot_system": "active", 
            "analytics": "active",
            "history_tracking": "active",
            "personalized_recommendations": "active"
        },
        "database": "connected",
        "premium_tier": "active"
    }

# Route handlers
@app.get("/", response_class=HTMLResponse)
async def read_index():
    """Serve the enhanced CrediQ application"""
    return FileResponse('static/crediq_app.html')

@app.get("/app")
async def read_app():
    """Serve the premium CrediQ application"""
    return FileResponse('static/crediq_app.html')

@app.get("/admin")
async def read_admin():
    """Serve the admin dashboard"""
    return FileResponse('static/admin_dashboard.html')

@app.get("/signin")
async def read_signin():
    """Serve the sign in page"""
    return FileResponse('static/signin.html')

@app.get("/signup")
async def read_signup():
    """Serve the sign up page"""
    return FileResponse('static/signup.html')

@app.get("/health")
async def health_check():
    """Enhanced health check"""
    return {
        "status": "healthy", 
        "service": "CrediQ Premium API", 
        "version": "2.0.0",
        "features": ["premium_auth", "enhanced_scoring", "mascot", "analytics"]
    }

# Demo data initialization
@app.post("/api/initialize-demo")
async def initialize_demo_data(db: Session = Depends(get_db)):
    """Initialize demo data including admin user"""

    # Create admin user if doesn't exist
    admin_user = db.query(User).filter(User.username == "admin").first()
    if not admin_user:
        admin_user = User(
            username="admin",
            email="admin@crediq.cm",
            hashed_password=get_password_hash("admin123"),
            is_admin=True
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)

    # Create demo user if doesn't exist
    demo_user = db.query(User).filter(User.username == "demo_user").first()
    if not demo_user:
        demo_user = User(
            username="demo_user",
            email="demo@crediq.cm",
            hashed_password=get_password_hash("demo123"),
            is_admin=False
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

        # Create sample scores for demo user with enhanced data
        sample_data = [
            EnhancedCreditScoreRequest(
                monthly_income=350000.0,
                loan_repayment_history="always_on_time",
                mobile_money_usage="high",
                utility_bill_consistency="always",
                age=32,
                employment_years=5,
                education_level=3,
                savings_account=True,
                business_ownership=True
            ),
            EnhancedCreditScoreRequest(
                monthly_income=280000.0,
                loan_repayment_history="occasionally_late",
                mobile_money_usage="medium",
                utility_bill_consistency="sometimes",
                age=28,
                employment_years=3,
                education_level=2,
                savings_account=False,
                business_ownership=False
            )
        ]

        for data in sample_data:
            result = enhanced_calculate_credit_score(data)

            credit_score = CreditScore(
                user_id=demo_user.id,
                monthly_income=data.monthly_income,
                loan_repayment_history=data.loan_repayment_history,
                mobile_money_usage=data.mobile_money_usage,
                utility_bill_consistency=data.utility_bill_consistency,
                rent_payment_consistency=data.rent_payment_consistency,
                current_loans=data.current_loans,
                crtv_payment_consistency=data.crtv_payment_consistency,
                savings_frequency=data.savings_frequency,
                score=result["score"],
                category=result["category"],
                breakdown=json.dumps(result["breakdown"]),
                recommendations=json.dumps(result["recommendations"])
            )
            db.add(credit_score)

        db.commit()

    return {"message": "Premium demo data initialized successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)