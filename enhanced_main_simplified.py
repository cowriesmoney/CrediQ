"""
Simplified Enhanced CrediQ Main Application
Core enhanced features without complex dependency issues
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

# Import basic modules
from database import get_db, User, CreditScore
from auth import get_current_user
from models import CreditScoreRequest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="CrediQ - Enhanced Credit Scoring Platform",
    description="Cameroon-specific credit scoring with enhanced features",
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

security = HTTPBearer()

# Enhanced Pydantic models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str
    password: str = Field(..., min_length=6)
    phone: Optional[str] = None
    marketing_consent: Optional[bool] = False

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
class EnhancedCreditScoreRequest(BaseModel):
    # Basic information
    monthly_income: float = Field(..., ge=0, description="Monthly income in XAF")
    loan_repayment_history: str = Field(..., pattern="^(always_on_time|occasionally_late|often_late)$")
    mobile_money_usage: str = Field(..., pattern="^(high|medium|low)$")
    utility_bill_consistency: str = Field(..., pattern="^(always|sometimes|rarely)$")
    
    # Enhanced factors
    age: Optional[int] = Field(default=30, ge=18, le=100)
    employment_years: Optional[float] = Field(default=2, ge=0)
    education_level: Optional[int] = Field(default=2, ge=0, le=4)
    banking_relationship_months: Optional[int] = Field(default=24, ge=0)
    savings_account: Optional[bool] = Field(default=True)
    business_ownership: Optional[bool] = Field(default=False)
    region: Optional[str] = Field(default="centre")
    urban_rural: Optional[str] = Field(default="urban", pattern="^(urban|rural)$")

class MascotResponse(BaseModel):
    message: str
    personality_type: str
    mood: str
    tips: List[str]
    next_goal: Dict[str, str]
    animation: Dict[str, str]

def enhanced_calculate_credit_score(data: EnhancedCreditScoreRequest) -> dict:
    """Enhanced credit score calculation with additional factors"""
    
    # Base score calculation (same as original)
    payment_scores = {"always_on_time": 100, "occasionally_late": 70, "often_late": 30}
    payment_score = payment_scores[data.loan_repayment_history]
    
    mobile_money_scores = {"high": 95, "medium": 80, "low": 50}
    mobile_money_score = mobile_money_scores[data.mobile_money_usage]
    
    utility_scores = {"always": 100, "sometimes": 70, "rarely": 40}
    utility_score = utility_scores[data.utility_bill_consistency]
    
    # Enhanced factors
    age_score = min(100, max(50, 70 + (data.age - 25) * 2)) if data.age else 70
    employment_score = min(100, 60 + data.employment_years * 8) if data.employment_years else 68
    education_score = 60 + data.education_level * 10 if data.education_level else 80
    banking_score = min(100, 50 + data.banking_relationship_months * 2) if data.banking_relationship_months else 98
    
    # Regional adjustments
    regional_multipliers = {
        "centre": 1.0, "littoral": 1.05, "west": 0.98, 
        "northwest": 0.95, "southwest": 0.97, "adamawa": 0.93,
        "north": 0.90, "far_north": 0.88, "east": 0.91, "south": 0.94
    }
    regional_multiplier = regional_multipliers.get(data.region or "centre", 1.0)
    
    urban_multiplier = 1.02 if data.urban_rural == "urban" else 0.98
    
    # Calculate income score properly (adjusted for Cameroon XAF values)
    income_score = min(100, (data.monthly_income / 500000) * 100)  # 500k XAF = 100 points
    
    # Calculate weighted base score components
    base_score = (
        payment_score * 0.35 +
        mobile_money_score * 0.25 +
        utility_score * 0.20 +
        income_score * 0.20
    )
    
    # Calculate enhanced score components
    enhanced_score = (
        age_score * 0.25 +
        employment_score * 0.25 +
        education_score * 0.20 +
        banking_score * 0.15 +
        (90 if data.savings_account else 50) * 0.10 +
        (85 if data.business_ownership else 60) * 0.05
    )
    
    # Combine scores with proper weighting
    combined_score = (base_score * 0.65 + enhanced_score * 0.35)
    
    # Apply regional and urban adjustments
    adjusted_score = combined_score * regional_multiplier * urban_multiplier
    
    # Debug logging
    logger.info(f"Debug: base_score={base_score:.2f}, enhanced_score={enhanced_score:.2f}, combined={combined_score:.2f}, adjusted={adjusted_score:.2f}")
    
    # Scale to realistic credit score range (300-850)
    # Convert percentage score to credit score range properly
    final_score = int(300 + (adjusted_score / 100) * 550)
    final_score = max(300, min(850, final_score))
    
    # Determine category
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
    
    # Enhanced recommendations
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
    
    if not recommendations:
        recommendations.append("Excellent financial profile! Consider premium banking services")
    
    # Enhanced breakdown
    breakdown = {
        "payment_history": {"score": payment_score, "weight": 25, "description": "Loan repayment consistency"},
        "mobile_money": {"score": mobile_money_score, "weight": 18, "description": "Mobile money activity"},
        "utility_bills": {"score": utility_score, "weight": 14, "description": "Utility payment consistency"},
        "income_stability": {"score": min(100, data.monthly_income / 5000), "weight": 13, "description": "Monthly income level"},
        "employment": {"score": employment_score, "weight": 8, "description": "Employment stability"},
        "demographics": {"score": age_score, "weight": 8, "description": "Age and experience"},
        "education": {"score": education_score, "weight": 6, "description": "Education level"},
        "banking": {"score": banking_score, "weight": 5, "description": "Banking relationship"},
        "financial_products": {"score": (90 if data.savings_account else 50), "weight": 3, "description": "Financial products usage"}
    }
    
    return {
        "score": final_score,
        "category": category,
        "color": color,
        "breakdown": breakdown,
        "recommendations": recommendations,
        "regional_factor": regional_multiplier,
        "urban_factor": urban_multiplier
    }

def generate_mascot_response(score: int, category: str, user_name: str = "Friend") -> MascotResponse:
    """Generate mascot personality response based on score"""
    
    if score >= 750:
        personality = "financial_ninja"
        mood = "celebrating"
        message = f"Wow {user_name}! You're a credit champion with {score} points! 🎉"
        tips = [
            "Consider premium investment opportunities",
            "You qualify for the best loan rates",
            "Explore international banking services"
        ]
        next_goal = {"title": "Wealth Building", "description": "Focus on investment diversification"}
        animation = {"type": "celebration", "duration": "3s", "effect": "confetti"}
        
    elif score >= 650:
        personality = "ambitious_builder" 
        mood = "proud"
        message = f"Great work {user_name}! Your {score} score shows solid financial management!"
        tips = [
            "Maintain your excellent payment history",
            "Consider increasing your savings rate",
            "Explore business loan opportunities"
        ]
        next_goal = {"title": "Excellence Journey", "description": "Aim for 750+ score"}
        animation = {"type": "thumbs_up", "duration": "2s", "effect": "glow"}
        
    elif score >= 550:
        personality = "balanced_achiever"
        mood = "encouraging"
        message = f"You're on the right track {user_name}! {score} points with room to grow!"
        tips = [
            "Focus on consistent bill payments",
            "Increase your mobile money usage",
            "Build longer employment history"
        ]
        next_goal = {"title": "Good Score Goal", "description": "Target 650+ points"}
        animation = {"type": "progress_bar", "duration": "2s", "effect": "fill"}
        
    else:
        personality = "recovery_hero"
        mood = "motivational" 
        message = f"Every financial journey starts somewhere {user_name}! Let's improve from {score}!"
        tips = [
            "Start with consistent utility payments",
            "Use mobile money for daily transactions", 
            "Consider a secured savings account"
        ]
        next_goal = {"title": "Foundation Building", "description": "Reach 550+ score"}
        animation = {"type": "upward_arrow", "duration": "2s", "effect": "pulse"}
    
    return MascotResponse(
        message=message,
        personality_type=personality,
        mood=mood,
        tips=tips,
        next_goal=next_goal,
        animation=animation
    )

# Enhanced API endpoints
@app.post("/api/enhanced/calculate-score")
async def enhanced_calculate_score(
    request: EnhancedCreditScoreRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Enhanced credit score calculation with ML and mascot features"""
    try:
        result = enhanced_calculate_credit_score(request)
        
        # Generate mascot response
        mascot = generate_mascot_response(
            result["score"], 
            result["category"], 
            current_user.username if hasattr(current_user, 'username') else "Friend"
        )
        
        # Save enhanced score to database
        credit_score = CreditScore(
            user_id=current_user.id,
            monthly_income=request.monthly_income,
            loan_repayment_history=request.loan_repayment_history,
            mobile_money_usage=request.mobile_money_usage,
            utility_bill_consistency=request.utility_bill_consistency,
            score=result["score"],
            category=result["category"],
            breakdown=json.dumps(result["breakdown"]),
            recommendations=json.dumps(result["recommendations"])
        )
        
        db.add(credit_score)
        db.commit()
        db.refresh(credit_score)
        
        # Add mascot data to result
        result["mascot"] = mascot.model_dump()
        result["enhanced_features"] = {
            "regional_adjustment": result.pop("regional_factor", 1.0),
            "urban_adjustment": result.pop("urban_factor", 1.0),
            "calculation_method": "enhanced_algorithm_v2"
        }
        
        return result
        
    except Exception as e:
        logger.error(f"Enhanced score calculation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/enhanced/score-trends/{user_id}")
async def get_score_trends(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get credit score trends and analysis"""
    
    # Check access permissions
    user_id_val = getattr(current_user, 'id', None)
    is_admin_val = getattr(current_user, 'is_admin', False)
    
    if user_id_val != user_id and not is_admin_val:
        raise HTTPException(status_code=403, detail="Access denied")
    
    scores = db.query(CreditScore).filter(CreditScore.user_id == user_id).order_by(CreditScore.created_at.desc()).limit(12).all()
    
    if not scores:
        return {"trend": "no_data", "scores": []}
    
    score_data = []
    for score in scores:
        breakdown_str = getattr(score, 'breakdown', '{}')
        breakdown_data = json.loads(breakdown_str) if breakdown_str else {}
        
        score_data.append({
            "score": getattr(score, 'score', 0),
            "category": getattr(score, 'category', 'Unknown'),
            "date": getattr(score, 'created_at', datetime.utcnow()).isoformat(),
            "breakdown": breakdown_data
        })
    
    # Calculate trend
    if len(score_data) >= 2:
        recent_avg = sum(s["score"] for s in score_data[:3]) / min(3, len(score_data))
        older_avg = sum(s["score"] for s in score_data[-3:]) / min(3, len(score_data))
        trend = "improving" if recent_avg > older_avg else "declining" if recent_avg < older_avg else "stable"
    else:
        trend = "insufficient_data"
    
    return {
        "trend": trend,
        "scores": score_data,
        "analysis": {
            "total_scores": len(score_data),
            "highest_score": max(s["score"] for s in score_data),
            "latest_score": score_data[0]["score"] if score_data else 0,
            "average_score": int(sum(s["score"] for s in score_data) / len(score_data)) if score_data else 0
        }
    }

@app.get("/api/enhanced/mascot/daily-checkin")
async def daily_mascot_checkin(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get daily mascot check-in message"""
    
    # Get current user data safely
    user_id_val = getattr(current_user, 'id', None)
    username_val = getattr(current_user, 'username', 'Friend')
    
    # Get latest score
    latest_score = db.query(CreditScore).filter(CreditScore.user_id == user_id_val).order_by(CreditScore.created_at.desc()).first()
    
    if not latest_score:
        score = 500
        category = "New User"
        message = f"Hello {username_val}! Ready to start your credit journey?"
    else:
        score = getattr(latest_score, 'score', 500)
        category = getattr(latest_score, 'category', 'New User')
        created_at = getattr(latest_score, 'created_at', datetime.utcnow())
        
        # Check days since last activity
        days_since = (datetime.utcnow() - created_at).days
        
        if days_since > 30:
            message = f"Welcome back {username_val}! It's been a while. Ready to check your credit health?"
        elif days_since > 7:
            message = f"Hi {username_val}! Let's see how your financial habits are doing this week!"
        else:
            message = f"Great to see you again {username_val}! Your {category} score is looking good!"
    
    mascot = generate_mascot_response(score, category, username_val)
    
    return {
        "checkin_message": message,
        "mascot": mascot.model_dump(),
        "current_score": score,
        "category": category
    }

@app.get("/api/enhanced/system-status")
async def get_enhanced_system_status():
    """Get enhanced system status"""
    return {
        "status": "active",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "features": {
            "enhanced_scoring": "active",
            "mascot_system": "active", 
            "trend_analysis": "active",
            "regional_adjustments": "active"
        },
        "database": "connected",
        "compliance": "BEAC_COMPATIBLE"
    }

# Authentication endpoints
@app.post("/api/enhanced/register", response_model=dict)
async def register_enhanced_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register new user for enhanced features"""
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(
            (User.username == user_data.username) | (User.email == user_data.email)
        ).first()
        
        if existing_user:
            raise HTTPException(status_code=400, detail="User already exists")
        
        # Create new user (using the existing User model from database.py)
        from auth import get_password_hash
        hashed_password = get_password_hash(user_data.password)
        
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hashed_password
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f"Enhanced user registered: {user_data.username}")
        
        return {
            "success": True,
            "message": "User registered successfully",
            "user_id": new_user.id
        }
        
    except Exception as e:
        logger.error(f"Enhanced registration error: {e}")
        raise HTTPException(status_code=500, detail="Registration failed")

@app.post("/api/enhanced/login", response_model=Token)
async def login_enhanced_user(user_credentials: UserLogin, db: Session = Depends(get_db)):
    """Authenticate user for enhanced features"""
    try:
        from auth import authenticate_user, create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
        from datetime import timedelta
        
        user = authenticate_user(db, user_credentials.username, user_credentials.password)
        if not user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid credentials"
            )
        
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )
        
        logger.info(f"Enhanced user login: {user.username}")
        
        return {
            "access_token": access_token,
            "token_type": "bearer"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Enhanced login error: {e}")
        raise HTTPException(status_code=500, detail="Login failed")

@app.get("/api/enhanced/profile")
async def get_enhanced_user_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile with enhanced features"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "is_admin": current_user.is_admin,
        "created_at": current_user.created_at,
        "enhanced_features": True,
        "feature_level": "premium"
    }

@app.get("/api/enhanced/credit-history")
async def get_enhanced_credit_history(
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """Get user's credit score history with enhanced analytics"""
    try:
        scores = db.query(CreditScore).filter(
            CreditScore.user_id == current_user.id
        ).order_by(CreditScore.created_at.desc()).limit(10).all()
        
        history = []
        for score in scores:
            breakdown = json.loads(score.breakdown) if score.breakdown else {}
            recommendations = json.loads(score.recommendations) if score.recommendations else []
            
            history.append({
                "id": score.id,
                "score": score.score,
                "category": score.category,
                "breakdown": breakdown,
                "recommendations": recommendations,
                "created_at": score.created_at.isoformat(),
                "enhanced_analysis": {
                    "trend_indicator": "stable",
                    "improvement_potential": "moderate",
                    "risk_level": "low" if score.score > 650 else "medium" if score.score > 500 else "high"
                }
            })
        
        return {
            "success": True,
            "history": history,
            "total_assessments": len(history),
            "average_score": sum(s["score"] for s in history) / len(history) if history else 0,
            "enhanced_insights": {
                "score_trend": "improving" if len(history) > 1 and history[0]["score"] > history[-1]["score"] else "stable",
                "last_assessment": history[0]["created_at"] if history else None
            }
        }
        
    except Exception as e:
        logger.error(f"Enhanced credit history error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve credit history")

@app.get("/", response_class=HTMLResponse)
async def read_enhanced_root():
    """Serve enhanced UI at root path"""
    try:
        with open("static/crediq_app_fixed.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="""
        <!DOCTYPE html>
        <html>
        <head>
            <title>CrediQ Enhanced - Sign In Ready!</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <script src="https://cdn.tailwindcss.com"></script>
            <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
        </head>
        <body class="bg-gradient-to-br from-blue-50 to-green-50 min-h-screen">
            <div class="min-h-screen flex items-center justify-center p-4">
                <div class="bg-white p-8 rounded-2xl shadow-xl text-center max-w-md w-full">
                    <div class="w-16 h-16 bg-gradient-to-r from-green-500 to-blue-500 rounded-full flex items-center justify-center mx-auto mb-6">
                        <i class="fas fa-user-check text-white text-2xl"></i>
                    </div>
                    <h1 class="text-3xl font-bold text-gray-800 mb-4">CrediQ Enhanced</h1>
                    <p class="text-gray-600 mb-6">🎉 Sign-in feature is now active! Access your saved credit assessments and history.</p>
                    
                    <div class="space-y-4 mb-8">
                        <div class="bg-green-50 p-4 rounded-lg border border-green-200">
                            <h3 class="font-semibold text-green-800 mb-2">✅ Available Features</h3>
                            <ul class="text-sm text-green-700 space-y-1">
                                <li>• User Registration & Login</li>
                                <li>• Credit History Tracking</li>
                                <li>• Enhanced Analytics</li>
                                <li>• Personalized Recommendations</li>
                            </ul>
                        </div>
                    </div>
                    
                    <div class="space-y-3">
                        <a href="/static/signin.html" class="block w-full bg-gradient-to-r from-green-500 to-blue-500 text-white py-3 px-6 rounded-lg hover:from-green-600 hover:to-blue-600 transition-all font-semibold">
                            <i class="fas fa-sign-in-alt mr-2"></i>Sign In
                        </a>
                        <a href="/static/signup.html" class="block w-full bg-white border-2 border-gray-300 text-gray-700 py-3 px-6 rounded-lg hover:border-gray-400 transition-all font-semibold">
                            <i class="fas fa-user-plus mr-2"></i>Create Account
                        </a>
                    </div>
                    
                    <div class="mt-8 pt-6 border-t border-gray-200">
                        <p class="text-xs text-gray-500 mb-3">API Endpoints Available:</p>
                        <div class="grid grid-cols-1 gap-2 text-xs">
                            <code class="bg-gray-100 p-2 rounded text-left">/api/enhanced/register</code>
                            <code class="bg-gray-100 p-2 rounded text-left">/api/enhanced/login</code>
                            <code class="bg-gray-100 p-2 rounded text-left">/api/enhanced/credit-history</code>
                            <code class="bg-gray-100 p-2 rounded text-left">/api/enhanced/calculate-score</code>
                        </div>
                    </div>
                    
                    <div class="mt-6">
                        <a href="http://0.0.0.0:8000" class="text-blue-600 hover:text-blue-800 text-sm">
                            <i class="fas fa-arrow-left mr-1"></i>Back to Main App (Port 8000)
                        </a>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)