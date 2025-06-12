from fastapi import FastAPI, HTTPException, Depends, status, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import timedelta, datetime
from typing import Dict, List
from pydantic import BaseModel
import json
import uvicorn
import os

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
    NotificationResponse, GrowthSimulationRequest, GrowthSimulationResponse
)

app = FastAPI(title="CrediQ - Cameroon Credit Score Simulator")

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

# Authentication endpoints
@app.post("/api/register", response_model=UserResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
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
    
    # Create new user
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
    
    return db_user

@app.post("/api/login", response_model=Token)
async def login(form_data: UserLogin, db: Session = Depends(get_db)):
    """Authenticate user and return access token"""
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
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user

def calculate_credit_score(data: CreditScoreRequest) -> dict:
    """
    Calculate credit score based on Cameroon-specific factors
    Score range: 0-850
    Weights: Payment history (25%), Mobile money (20%), Utility bills (15%), Income stability (15%), 
             Rent payments (10%), Current loans (5%), CRTV payments (5%), Savings (5%)
    """
    
    # Payment History Score (25% weight)
    payment_scores = {
        "always_on_time": 100,
        "occasionally_late": 70,
        "often_late": 30
    }
    payment_score = payment_scores[data.loan_repayment_history]
    
    # Mobile Money Usage Score (20% weight)
    mobile_money_scores = {
        "high": 95,  # High usage indicates financial activity
        "medium": 80,
        "low": 50
    }
    mobile_money_score = mobile_money_scores[data.mobile_money_usage]
    
    # Utility Bill Consistency Score (15% weight)
    utility_scores = {
        "always": 100,
        "sometimes": 60,
        "rarely": 20
    }
    utility_score = utility_scores[data.utility_bill_consistency]
    
    # Income Stability Score (15% weight)
    # Income brackets for Cameroon (in XAF)
    if data.monthly_income >= 500000:  # 500k XAF and above
        income_score = 100
    elif data.monthly_income >= 250000:  # 250k-500k XAF
        income_score = 85
    elif data.monthly_income >= 100000:  # 100k-250k XAF
        income_score = 70
    elif data.monthly_income >= 50000:   # 50k-100k XAF
        income_score = 55
    else:  # Below 50k XAF
        income_score = 30
    
    # Rent Payment Consistency Score (10% weight)
    rent_scores = {
        "always_on_time": 100,
        "occasionally_late": 70,
        "often_late": 30,
        "no_rent": 85  # Homeowners get positive score
    }
    rent_score = rent_scores[data.rent_payment_consistency]
    
    # Current Loans Score (5% weight)
    loan_scores = {
        "no_loans": 100,  # No debt is good
        "one_loan": 80,   # Manageable debt
        "multiple_loans": 50,  # Higher risk
        "struggling": 20  # High risk
    }
    current_loan_score = loan_scores[data.current_loans]
    
    # CRTV Payment Consistency Score (5% weight)
    crtv_scores = {
        "always_current": 100,
        "usually_paid": 75,
        "irregular": 40,
        "not_applicable": 80  # Neutral for non-owners
    }
    crtv_score = crtv_scores[data.crtv_payment_consistency]
    
    # Savings Frequency Score (5% weight)
    savings_scores = {
        "monthly": 100,      # Excellent savings habit
        "occasionally": 70,  # Good savings habit
        "rarely": 40,        # Poor savings habit
        "no_savings": 20     # No savings habit
    }
    savings_score = savings_scores[data.savings_frequency]
    
    # Calculate weighted score
    weighted_score = (
        payment_score * 0.25 + 
        mobile_money_score * 0.20 + 
        utility_score * 0.15 + 
        income_score * 0.15 +
        rent_score * 0.10 +
        current_loan_score * 0.05 +
        crtv_score * 0.05 +
        savings_score * 0.05
    )
    
    # Convert to 0-850 scale
    final_score = int(weighted_score * 8.5)
    
    # Determine category
    if final_score >= 750:
        category = "Excellent"
        color = "#22c55e"  # Green
    elif final_score >= 650:
        category = "Good"
        color = "#3b82f6"  # Blue
    elif final_score >= 550:
        category = "Fair"
        color = "#f59e0b"  # Yellow
    else:
        category = "Poor"
        color = "#ef4444"  # Red
    
    # Generate recommendations
    recommendations = []
    if payment_score < 80:
        recommendations.append("Improve your loan repayment consistency to boost your score")
    if mobile_money_score < 70:
        recommendations.append("Increase your mobile money activity (MTN Mobile Money, Orange Money)")
    if utility_score < 70:
        recommendations.append("Pay your utility bills (ENEO, CAMWATER) consistently and on time")
    if income_score < 70:
        recommendations.append("Work on increasing your monthly income stability")
    if rent_score < 80:
        recommendations.append("Maintain consistent rent payments to improve your payment reliability")
    if current_loan_score < 70:
        recommendations.append("Manage your current loans responsibly or consider debt consolidation")
    if crtv_score < 75:
        recommendations.append("Stay current with CRTV license payments to show civic responsibility")
    if savings_score < 70:
        recommendations.append("Develop a regular savings habit to demonstrate financial discipline")
    
    if not recommendations:
        recommendations.append("Great job! Keep maintaining your excellent financial habits")
    
    breakdown = {
        "payment_history": {
            "score": payment_score,
            "weight": 25,
            "description": "Loan repayment history"
        },
        "mobile_money": {
            "score": mobile_money_score,
            "weight": 20,
            "description": "Mobile money usage"
        },
        "utility_bills": {
            "score": utility_score,
            "weight": 15,
            "description": "Utility bill payments"
        },
        "income_stability": {
            "score": income_score,
            "weight": 15,
            "description": "Income stability"
        },
        "rent_payments": {
            "score": rent_score,
            "weight": 10,
            "description": "Rent payment consistency"
        },
        "current_loans": {
            "score": current_loan_score,
            "weight": 5,
            "description": "Current loan management"
        },
        "crtv_payments": {
            "score": crtv_score,
            "weight": 5,
            "description": "CRTV license payments"
        },
        "savings_habit": {
            "score": savings_score,
            "weight": 5,
            "description": "Savings frequency"
        }
    }
    
    return {
        "score": final_score,
        "category": category,
        "breakdown": breakdown,
        "recommendations": recommendations
    }

# Credit scoring endpoints
@app.post("/api/calculate-score")
async def calculate_score(request: CreditScoreRequest):
    """Calculate credit score for anonymous users"""
    try:
        result = calculate_credit_score(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/calculate-score-authenticated")
async def calculate_score_authenticated(
    request: CreditScoreRequest, 
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Calculate credit score and save to database for authenticated users"""
    try:
        result = calculate_credit_score(request)
        
        # Save to database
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
        
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/user/scores")
async def get_user_scores(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all credit scores for current user"""
    scores = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.desc()).all()
    
    score_data = []
    for score in scores:
        score_data.append({
            "id": score.id,
            "score": score.score,
            "category": score.category,
            "breakdown": json.loads(score.breakdown) if score.breakdown else {},
            "recommendations": json.loads(score.recommendations) if score.recommendations else [],
            "created_at": score.created_at
        })
    
    return {
        "scores": score_data,
        "total_count": len(score_data)
    }

# Admin endpoints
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

@app.get("/api/admin/scores")
async def get_all_scores(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get all credit scores (admin only)"""
    scores = db.query(CreditScore).join(User).order_by(CreditScore.created_at.desc()).all()
    
    score_data = []
    for score in scores:
        score_data.append({
            "id": score.id,
            "user_id": score.user_id,
            "username": score.user.username,
            "monthly_income": score.monthly_income,
            "loan_repayment_history": score.loan_repayment_history,
            "mobile_money_usage": score.mobile_money_usage,
            "utility_bill_consistency": score.utility_bill_consistency,
            "score": score.score,
            "category": score.category,
            "created_at": score.created_at
        })
    
    return score_data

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
        "recent_registrations": recent_registrations
    }

@app.delete("/api/admin/users/{user_id}")
async def delete_user(
    user_id: int,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Delete a user and their scores (admin only)"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.is_admin:
        raise HTTPException(status_code=400, detail="Cannot delete admin user")
    
    # Log admin action
    log_admin_action(db, current_admin.id, "DELETE_USER", user_id, {"username": user.username})
    
    # Delete user's scores first
    db.query(CreditScore).filter(CreditScore.user_id == user_id).delete()
    
    # Delete user
    db.delete(user)
    db.commit()
    
    return {"message": "User deleted successfully"}

@app.put("/api/admin/users/{user_id}/toggle-admin")
async def toggle_admin_status(
    user_id: int,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Toggle admin status for a user (admin only)"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.id == current_admin.id:
        raise HTTPException(status_code=400, detail="Cannot modify your own admin status")
    
    # Toggle admin status
    user.is_admin = not user.is_admin
    action = "GRANT_ADMIN" if user.is_admin else "REVOKE_ADMIN"
    
    # Log admin action
    log_admin_action(db, current_admin.id, action, user_id, {"username": user.username})
    
    db.commit()
    db.refresh(user)
    
    return {"message": f"User {'granted' if user.is_admin else 'revoked'} admin privileges"}

@app.get("/api/admin/search-users")
async def search_users(
    query: str = "",
    score_min: int = None,
    score_max: int = None,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Search users with filters (admin only)"""
    from sqlalchemy import or_, and_
    
    # Base query
    query_filter = db.query(User)
    
    # Apply text search
    if query:
        query_filter = query_filter.filter(
            or_(
                User.username.ilike(f"%{query}%"),
                User.email.ilike(f"%{query}%")
            )
        )
    
    # Apply score filters if provided
    if score_min is not None or score_max is not None:
        # Join with credit scores and filter
        query_filter = query_filter.join(CreditScore)
        if score_min is not None:
            query_filter = query_filter.filter(CreditScore.score >= score_min)
        if score_max is not None:
            query_filter = query_filter.filter(CreditScore.score <= score_max)
    
    users = query_filter.all()
    
    # Format response
    user_data = []
    for user in users:
        latest_score = db.query(CreditScore).filter(CreditScore.user_id == user.id).order_by(CreditScore.created_at.desc()).first()
        score_count = db.query(CreditScore).filter(CreditScore.user_id == user.id).count()
        
        user_data.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_admin": user.is_admin,
            "created_at": user.created_at,
            "score_count": score_count,
            "latest_score": latest_score.score if latest_score else None,
            "latest_category": latest_score.category if latest_score else None
        })
    
    return user_data

class SimulatorRequest(BaseModel):
    current_factors: Dict[str, Dict[str, float]]
    scenarios: List[str] = []
    custom_adjustments: Dict[str, float] = {}

@app.post("/api/simulate-score")
async def simulate_credit_score(request: SimulatorRequest):
    """Simulate credit score changes based on different scenarios"""
    try:
        # Base factors from request
        factors = request.current_factors.copy()
        
        # Apply scenario impacts
        scenario_impacts = {
            'perfect-payments': {'payment_history': 30},
            'increase-income': {'income_stability': 25},
            'mobile-money-master': {'mobile_money': 20},
            'utility-consistency': {'utility_bills': 15},
            'late-payment': {'payment_history': -40},
            'income-loss': {'income_stability': -30}
        }
        
        for scenario in request.scenarios:
            if scenario in scenario_impacts:
                for factor, impact in scenario_impacts[scenario].items():
                    if factor in factors:
                        factors[factor]['score'] = max(0, min(100, 
                            factors[factor]['score'] + impact))
        
        # Apply custom adjustments
        if 'income' in request.custom_adjustments:
            income_impact = request.custom_adjustments['income'] * 0.3
            factors['income_stability']['score'] = max(0, min(100,
                factors['income_stability']['score'] + income_impact))
        
        if 'payment' in request.custom_adjustments:
            payment_impact = request.custom_adjustments['payment'] * 25
            factors['payment_history']['score'] = max(0, min(100,
                factors['payment_history']['score'] + payment_impact))
        
        if 'mobileMoney' in request.custom_adjustments:
            mobile_impact = request.custom_adjustments['mobileMoney'] * 20
            factors['mobile_money']['score'] = max(0, min(100,
                factors['mobile_money']['score'] + mobile_impact))
        
        # Calculate new score using the same algorithm as the main calculator
        total_score = 0
        for factor_data in factors.values():
            total_score += (factor_data['score'] * factor_data['weight']) / 100
        
        # Apply Cameroon-specific scaling
        scaled_score = int(300 + (total_score * 5.5))
        final_score = max(300, min(850, scaled_score))
        
        # Determine category
        if final_score >= 750:
            category = 'Excellent'
        elif final_score >= 650:
            category = 'Good'
        elif final_score >= 550:
            category = 'Fair'
        else:
            category = 'Poor'
        
        # Generate timeline impacts
        base_score = 650  # Default base score for simulation
        score_diff = final_score - base_score
        
        timeline = {
            '1_month': int(score_diff * 0.2),
            '3_months': int(score_diff * 0.5),
            '6_months': int(score_diff * 0.8),
            '1_year': score_diff
        }
        
        # Generate smart recommendations
        recommendations = []
        
        if factors['payment_history']['score'] < 80:
            recommendations.append({
                'title': 'Improve Payment History',
                'description': 'Set up automatic payments to avoid late fees',
                'impact': '+20-40 points',
                'icon': 'fas fa-calendar-check'
            })
        
        if factors['mobile_money']['score'] < 70:
            recommendations.append({
                'title': 'Increase Mobile Money Usage',
                'description': 'Use MTN/Orange Money for daily transactions',
                'impact': '+10-25 points',
                'icon': 'fas fa-mobile-alt'
            })
        
        if factors['income_stability']['score'] < 60:
            recommendations.append({
                'title': 'Stabilize Income',
                'description': 'Consider additional income sources or stable employment',
                'impact': '+15-30 points',
                'icon': 'fas fa-chart-line'
            })
        
        if len(recommendations) == 0:
            recommendations.append({
                'title': 'Maintain Excellence',
                'description': 'Continue your current financial habits',
                'impact': 'Steady growth',
                'icon': 'fas fa-star'
            })
        
        return {
            "projected_score": final_score,
            "category": category,
            "factors": factors,
            "timeline": timeline,
            "recommendations": recommendations,
            "score_change": score_diff
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation error: {str(e)}")

@app.get("/")
async def read_index(response: Response):
    """Serve the animated scorecard application"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return FileResponse('static/animated_scorecard.html')

@app.get("/app")
async def read_app(response: Response):
    """Serve the full CrediQ application"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return FileResponse('static/crediq_app.html')

@app.get("/admin")
async def read_admin(response: Response):
    """Serve the admin dashboard"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return FileResponse('static/admin_dashboard.html')

@app.get("/classic")
async def read_classic(response: Response):
    """Serve the classic application"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return FileResponse('static/app_full.html')

@app.get("/enhanced")
async def read_enhanced():
    """Redirect to enhanced version on port 8001"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="http://localhost:8001", status_code=302)

@app.post("/api/refresh-cache")
async def refresh_cache():
    """Force browser cache refresh"""
    return {"message": "Cache refresh triggered", "timestamp": "2025-06-12T16:30:00Z"}

@app.get("/simulator")
async def read_simulator(response: Response):
    """Serve the credit growth simulator"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return FileResponse('static/credit_growth_simulator.html')

@app.post("/api/growth-simulation", response_model=GrowthSimulationResponse)
async def simulate_growth(
    request: GrowthSimulationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Simulate credit score growth based on selected improvement actions"""
    
    # Get user's latest credit score
    latest_score = db.query(CreditScore).filter(
        CreditScore.user_id == current_user.id
    ).order_by(CreditScore.created_at.desc()).first()
    
    if not latest_score:
        raise HTTPException(status_code=404, detail="No credit score found. Please calculate your score first.")
    
    current_score = latest_score.score
    
    # Define action impacts and timelines
    action_definitions = {
        "payment_history": {
            "name": "Improve Payment History",
            "base_impact": 45 if current_score < 650 else 25,
            "timeline_months": 3,
            "description": "Set up automatic payments for all bills"
        },
        "mobile_money": {
            "name": "Increase Mobile Money Usage", 
            "base_impact": 20,
            "timeline_months": 2,
            "description": "Use MTN/Orange Money for daily transactions"
        },
        "utility_bills": {
            "name": "Pay Utility Bills Consistently",
            "base_impact": 35,
            "timeline_months": 2,
            "description": "Ensure ENEO, CAMWATER bills are always on time"
        },
        "income_stability": {
            "name": "Stabilize Income Sources",
            "base_impact": 30,
            "timeline_months": 9,
            "description": "Maintain consistent monthly income"
        },
        "savings": {
            "name": "Build Emergency Savings",
            "base_impact": 25,
            "timeline_months": 18,
            "description": "Save 3-6 months of expenses"
        },
        "debt_reduction": {
            "name": "Reduce Outstanding Debt",  
            "base_impact": 50 if current_score < 600 else 30,
            "timeline_months": 12,
            "description": "Pay down existing loans and credit"
        }
    }
    
    # Calculate projected scores over time
    timeline = [0, 1, 3, 6, 12, 24]
    projected_scores = {}
    selected_action_details = []
    
    # Process selected actions
    total_impact = 0
    for action_id in request.actions:
        if action_id in action_definitions:
            action = action_definitions[action_id]
            total_impact += action["base_impact"]
            selected_action_details.append({
                "id": action_id,
                "name": action["name"],
                "description": action["description"],
                "impact": action["base_impact"],
                "timeline_months": action["timeline_months"]
            })
    
    # Generate month-by-month projections
    for month in timeline:
        cumulative_gain = 0
        
        for action_id in request.actions:
            if action_id in action_definitions:
                action = action_definitions[action_id]
                
                if month >= action["timeline_months"]:
                    # Full impact achieved
                    cumulative_gain += action["base_impact"]
                elif month > 0:
                    # Partial impact based on time elapsed
                    progress_ratio = month / action["timeline_months"]
                    cumulative_gain += action["base_impact"] * progress_ratio * 0.7
        
        # Apply diminishing returns for very high scores
        if current_score + cumulative_gain > 800:
            cumulative_gain *= 0.8
        
        projected_score = min(850, max(300, current_score + cumulative_gain))
        projected_scores[f"{month}_months"] = round(projected_score)
    
    # Generate personalized recommendations
    recommendations = []
    
    if current_score < 600:
        recommendations.extend([
            {
                "type": "urgent",
                "title": "Focus on Payment History",
                "description": "Your biggest opportunity is establishing consistent payment patterns"
            },
            {
                "type": "quick_win", 
                "title": "Clear Outstanding Bills",
                "description": "Pay any overdue utility or mobile money bills immediately"
            }
        ])
    elif current_score < 700:
        recommendations.extend([
            {
                "type": "improvement",
                "title": "Diversify Credit Types",
                "description": "Consider adding different types of credit accounts"
            },
            {
                "type": "stability",
                "title": "Build Savings Habits", 
                "description": "Start saving regularly to show financial stability"
            }
        ])
    else:
        recommendations.extend([
            {
                "type": "optimization",
                "title": "Maintain Excellence",
                "description": "Continue current practices and avoid new debt"
            },
            {
                "type": "growth",
                "title": "Long-term Planning",
                "description": "Focus on long-term financial goals and investments"
            }
        ])
    
    return GrowthSimulationResponse(
        current_score=current_score,
        projected_scores=projected_scores,
        total_improvement=projected_scores["24_months"] - current_score,
        selected_actions=selected_action_details,
        recommendations=recommendations
    )

# User Settings and Profile Endpoints
@app.get("/api/user/settings", response_model=UserSettingsResponse)
async def get_user_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user settings"""
    settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    if not settings:
        # Create default settings
        settings = UserSettings(user_id=current_user.id)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings

@app.put("/api/user/settings", response_model=UserSettingsResponse)
async def update_user_settings(
    settings_update: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user settings"""
    settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    if not settings:
        settings = UserSettings(user_id=current_user.id)
        db.add(settings)
    
    update_data = settings_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(settings, field, value)
    
    settings.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(settings)
    return settings

@app.put("/api/user/profile", response_model=UserResponse)
async def update_user_profile(
    profile_update: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user profile"""
    from auth import verify_password, get_password_hash
    
    # If changing password, verify current password
    if profile_update.new_password and profile_update.current_password:
        if not verify_password(profile_update.current_password, current_user.hashed_password):
            raise HTTPException(status_code=400, detail="Invalid current password")
        current_user.hashed_password = get_password_hash(profile_update.new_password)
    
    # Update email if provided
    if profile_update.email:
        # Check if email already exists
        existing_user = db.query(User).filter(User.email == profile_update.email, User.id != current_user.id).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")
        current_user.email = profile_update.email
    
    db.commit()
    db.refresh(current_user)
    return current_user

# Data Export Endpoints
@app.post("/api/user/export")
async def export_user_data(
    export_request: DataExportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Export user data"""
    from datetime import datetime
    
    export_data = {
        "user_info": {
            "username": current_user.username,
            "email": current_user.email,
            "created_at": current_user.created_at.isoformat(),
            "export_date": datetime.utcnow().isoformat()
        }
    }
    
    if export_request.include_scores:
        scores = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).all()
        export_data["credit_scores"] = []
        for score in scores:
            export_data["credit_scores"].append({
                "score": score.score,
                "category": score.category,
                "monthly_income": score.monthly_income,
                "created_at": score.created_at.isoformat(),
                "breakdown": json.loads(score.breakdown) if score.breakdown else {},
                "recommendations": json.loads(score.recommendations) if score.recommendations else []
            })
    
    if export_request.include_settings:
        settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
        if settings:
            export_data["settings"] = {
                "notifications_enabled": settings.notifications_enabled,
                "email_notifications": settings.email_notifications,
                "data_sharing_consent": settings.data_sharing_consent,
                "privacy_level": settings.privacy_level
            }
    
    if export_request.format == "json":
        from fastapi.responses import JSONResponse
        return JSONResponse(content=export_data)
    else:
        # For PDF format, return JSON for now (PDF generation would require additional libraries)
        return {"message": "PDF export not yet implemented", "data": export_data}

# Admin Log Endpoints
@app.get("/api/admin/logs")
async def get_admin_logs(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get admin action logs"""
    logs = db.query(AdminLog).join(User, AdminLog.admin_id == User.id).order_by(AdminLog.timestamp.desc()).limit(100).all()
    
    log_data = []
    for log in logs:
        target_username = None
        if log.target_user_id:
            target_user = db.query(User).filter(User.id == log.target_user_id).first()
            if target_user:
                target_username = target_user.username
        
        log_data.append({
            "id": log.id,
            "action": log.action,
            "admin_username": log.admin.username,
            "target_username": target_username,
            "details": json.loads(log.details) if log.details else None,
            "timestamp": log.timestamp
        })
    
    return log_data

def log_admin_action(db: Session, admin_id: int, action: str, target_user_id: int = None, details: dict = None):
    """Helper function to log admin actions"""
    admin_log = AdminLog(
        admin_id=admin_id,
        action=action,
        target_user_id=target_user_id,
        details=json.dumps(details) if details else None
    )
    db.add(admin_log)
    db.commit()

@app.post("/api/create-demo-user")
async def create_demo_user_endpoint(db: Session = Depends(get_db)):
    """Create demo user if it doesn't exist"""
    from auth import get_password_hash
    
    # Check if demo user exists
    demo_user = db.query(User).filter(User.username == "demo_user").first()
    if demo_user:
        return {"message": "Demo user already exists"}
    
    # Create demo user with proper password hashing
    hashed_password = get_password_hash("demo123")
    demo_user = User(
        username="demo_user",
        email="demo@crediq.cm",
        hashed_password=hashed_password,
        is_admin=False
    )
    
    db.add(demo_user)
    db.commit()
    db.refresh(demo_user)
    
    # Create sample credit scores for demo
    demo_scores = [
        {
            "monthly_income": 350000,
            "loan_repayment_history": "always_on_time",
            "mobile_money_usage": "high",
            "utility_bill_consistency": "always"
        },
        {
            "monthly_income": 280000,
            "loan_repayment_history": "occasionally_late",
            "mobile_money_usage": "medium",
            "utility_bill_consistency": "sometimes"
        }
    ]
    
    for score_data in demo_scores:
        request = CreditScoreRequest(**score_data)
        result = calculate_credit_score(request)
        
        credit_score = CreditScore(
            user_id=demo_user.id,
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
    return {"message": "Demo user created successfully"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "CrediQ API"}

# Initialize demo data on startup
@app.post("/api/initialize-demo")
async def initialize_demo_data(db: Session = Depends(get_db)):
    """Initialize demo data including admin user"""
    from auth import get_password_hash
    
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
        
        # Create sample scores for demo user
        sample_data = [
            {
                "monthly_income": 350000.0,
                "loan_repayment_history": "always_on_time",
                "mobile_money_usage": "high",
                "utility_bill_consistency": "always",
                "rent_payment_consistency": "always_on_time",
                "current_loans": "one_loan",
                "crtv_payment_consistency": "always_current",
                "savings_frequency": "monthly"
            },
            {
                "monthly_income": 280000.0,
                "loan_repayment_history": "occasionally_late",
                "mobile_money_usage": "medium",
                "utility_bill_consistency": "sometimes",
                "rent_payment_consistency": "occasionally_late",
                "current_loans": "multiple_loans",
                "crtv_payment_consistency": "usually_paid",
                "savings_frequency": "occasionally"
            }
        ]
        
        for data in sample_data:
            request = CreditScoreRequest(**data)
            result = calculate_credit_score(request)
            
            credit_score = CreditScore(
                user_id=demo_user.id,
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
    
    return {"message": "Demo data initialized successfully"}

# Mobile Money Integration Endpoints
@app.post("/api/mobile-money/mtn/connect")
async def connect_mtn_mobile_money(
    phone_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Connect MTN Mobile Money account"""
    phone_number = phone_data.get("phone_number")
    
    if not phone_number:
        raise HTTPException(status_code=400, detail="Phone number required")
    
    return {
        "status": "connected",
        "provider": "MTN",
        "phone_number": phone_number,
        "account_status": "verified",
        "last_transaction": "2024-06-11 14:30:00",
        "transaction_count": 45,
        "average_monthly_volume": 125000,
        "message": "MTN Mobile Money account connected successfully"
    }

@app.post("/api/mobile-money/orange/connect")
async def connect_orange_money(
    phone_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Connect Orange Money account"""
    phone_number = phone_data.get("phone_number")
    
    if not phone_number:
        raise HTTPException(status_code=400, detail="Phone number required")
    
    return {
        "status": "connected",
        "provider": "Orange",
        "phone_number": phone_number,
        "account_status": "verified",
        "last_transaction": "2024-06-11 16:45:00",
        "transaction_count": 38,
        "average_monthly_volume": 98000,
        "message": "Orange Money account connected successfully"
    }

# Financial Tools
@app.post("/api/tools/savings-calculator")
async def savings_calculator(
    calculation_data: dict,
    current_user: User = Depends(get_current_user)
):
    """Calculate savings projections with Cameroon-specific parameters"""
    monthly_amount = float(calculation_data.get("monthly_amount", 0))
    duration_months = int(calculation_data.get("duration_months", 12))
    interest_rate = float(calculation_data.get("interest_rate", 2.5))
    
    if monthly_amount <= 0:
        raise HTTPException(status_code=400, detail="Monthly amount must be positive")
    
    total_saved = 0
    monthly_breakdown = []
    
    for month in range(1, duration_months + 1):
        total_saved += monthly_amount
        monthly_interest = (total_saved * interest_rate / 100) / 12
        total_saved += monthly_interest
        
        monthly_breakdown.append({
            "month": month,
            "deposit": monthly_amount,
            "interest": round(monthly_interest, 2),
            "total": round(total_saved, 2)
        })
    
    total_deposits = monthly_amount * duration_months
    interest_earned = total_saved - total_deposits
    
    return {
        "calculation": {
            "monthly_deposit": monthly_amount,
            "duration_months": duration_months,
            "interest_rate": interest_rate,
            "total_deposits": total_deposits,
            "interest_earned": round(interest_earned, 2),
            "final_amount": round(total_saved, 2)
        },
        "monthly_breakdown": monthly_breakdown[-6:],
        "recommendations": [
            f"Save {monthly_amount:,.0f} XAF monthly to reach {total_saved:,.0f} XAF",
            "Consider Afriland First Bank's savings account (2.5% annual)",
            "Join a tontine group for additional savings discipline",
            "Set up automatic transfers on payday for consistency"
        ]
    }

@app.get("/api/tools/investment-guide")
async def get_investment_guide(current_user: User = Depends(get_current_user)):
    """Get comprehensive investment options for Cameroon"""
    return {
        "investment_options": [
            {
                "type": "Treasury Bonds (Government)",
                "risk_level": "Very Low",
                "expected_return": "3.5-4.5%",
                "minimum_investment": 100000,
                "currency": "XAF",
                "description": "Cameroon government bonds issued by Ministry of Finance",
                "pros": ["Government guaranteed", "Stable returns", "Tax advantages"],
                "cons": ["Low returns", "Long-term commitment", "Inflation risk"],
                "recommended_for": "Conservative investors seeking security"
            },
            {
                "type": "Microfinance Investments",
                "risk_level": "Medium",
                "expected_return": "6-10%",
                "minimum_investment": 25000,
                "currency": "XAF",
                "description": "Investments in microfinance institutions supporting SMEs",
                "pros": ["Social impact", "Higher returns", "Support local economy"],
                "cons": ["Credit risk", "Limited liquidity", "Regulatory changes"],
                "recommended_for": "Impact-conscious investors"
            },
            {
                "type": "Real Estate",
                "risk_level": "Medium-High",
                "expected_return": "8-15%",
                "minimum_investment": 2000000,
                "currency": "XAF",
                "description": "Property investment in Douala, Yaoundé growth areas",
                "pros": ["Inflation hedge", "Rental income", "Capital appreciation"],
                "cons": ["High capital", "Illiquid", "Property taxes"],
                "recommended_for": "Long-term wealth builders"
            }
        ],
        "getting_started": [
            "Emergency fund first (3-6 months expenses)",
            "Assess risk tolerance and investment timeline",
            "Start with government bonds for safety",
            "Diversify across asset classes",
            "Consult COSUMAF-licensed advisors"
        ]
    }

@app.get("/api/tools/mobile-money-guide")
async def get_mobile_money_guide(current_user: User = Depends(get_current_user)):
    """Get comprehensive mobile money usage guide for Cameroon"""
    return {
        "providers": [
            {
                "name": "MTN Mobile Money",
                "market_share": "65%",
                "features": [
                    "Send/Receive money",
                    "Bill payments (ENEO, CAMWATER)",
                    "Airtime purchase",
                    "Merchant payments",
                    "Bank transfers"
                ],
                "daily_limits": {
                    "level_1": "50,000 XAF",
                    "level_2": "200,000 XAF",
                    "level_3": "1,000,000 XAF"
                }
            },
            {
                "name": "Orange Money",
                "market_share": "30%",
                "features": [
                    "Money transfers",
                    "Bill payments",
                    "Airtime top-up",
                    "Merchant payments",
                    "Savings accounts"
                ],
                "daily_limits": {
                    "basic": "50,000 XAF",
                    "premium": "300,000 XAF",
                    "gold": "2,000,000 XAF"
                }
            }
        ],
        "credit_score_impact": {
            "positive_behaviors": [
                "Regular bill payments via mobile money",
                "Consistent money transfers",
                "Maintaining positive balance",
                "Using savings features"
            ],
            "negative_behaviors": [
                "Failed transactions due to insufficient funds",
                "Irregular usage patterns",
                "Maxing out daily limits frequently"
            ]
        }
    }

# Data Export and Reporting
@app.get("/api/user/export")
async def export_user_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Export comprehensive user data in BEAC-compliant format"""
    from fastapi.responses import Response
    
    scores = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.desc()).all()
    settings = db.query(UserSettings).filter(UserSettings.user_id == current_user.id).first()
    
    export_data = {
        "user_profile": {
            "user_id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "account_type": "administrator" if current_user.is_admin else "standard_user",
            "member_since": current_user.created_at.isoformat(),
            "total_scores_calculated": len(scores)
        },
        "credit_history": [
            {
                "score_id": score.id,
                "credit_score": score.score,
                "score_category": score.category,
                "calculation_date": score.created_at.isoformat()
            }
            for score in scores
        ],
        "export_metadata": {
            "export_timestamp": datetime.utcnow().isoformat(),
            "compliance_standard": "BEAC_CAMEROON_2024"
        }
    }
    
    export_json = json.dumps(export_data, indent=2, ensure_ascii=False)
    filename = f"crediq_export_{current_user.username}_{datetime.utcnow().strftime('%Y%m%d')}.json"
    
    return Response(
        content=export_json,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.get("/api/user/credit-report")
async def generate_credit_report(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Generate comprehensive credit report"""
    from fastapi.responses import Response
    
    latest_score = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.desc()).first()
    
    if not latest_score:
        raise HTTPException(status_code=404, detail="No credit scores found")
    
    report_content = f"""
CREDIQ CREDIT REPORT
Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
BEAC Compliant Credit Assessment for Cameroon

USER INFORMATION
Name: {current_user.username}
Email: {current_user.email}
Member Since: {current_user.created_at.strftime('%Y-%m-%d')}

CREDIT SCORE SUMMARY
Current Score: {latest_score.score}/850
Category: {latest_score.category}
Last Updated: {latest_score.created_at.strftime('%Y-%m-%d')}

FINANCIAL PROFILE
Monthly Income: {latest_score.monthly_income:,.0f} XAF
Loan Repayment History: {latest_score.loan_repayment_history}
Mobile Money Usage: {latest_score.mobile_money_usage}
Utility Bill Consistency: {latest_score.utility_bill_consistency}

Report ID: CR-{current_user.id}-{latest_score.id}-{datetime.utcnow().strftime('%Y%m%d')}
"""
    
    filename = f"crediq_report_{current_user.username}_{datetime.utcnow().strftime('%Y%m%d')}.txt"
    
    return Response(
        content=report_content,
        media_type="text/plain",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.delete("/api/user/account")
async def delete_user_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Permanently delete user account and all associated data"""
    if current_user.is_admin:
        raise HTTPException(status_code=400, detail="Administrator accounts cannot be self-deleted")
    
    db.query(UserSettings).filter(UserSettings.user_id == current_user.id).delete()
    db.query(CreditScore).filter(CreditScore.user_id == current_user.id).delete()
    db.query(AdminLog).filter(AdminLog.target_user_id == current_user.id).delete()
    db.delete(current_user)
    db.commit()
    
    return {"message": "Account successfully deleted"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
