from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal
import uvicorn
import os

app = FastAPI(title="CrediQ - Cameroon Credit Score Simulator")

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

class CreditScoreRequest(BaseModel):
    monthly_income: float = Field(..., ge=0, description="Monthly income in XAF")
    loan_repayment_history: Literal["always_on_time", "occasionally_late", "often_late"] = Field(..., description="Loan repayment pattern")
    mobile_money_usage: Literal["high", "medium", "low"] = Field(..., description="Mobile money usage level")
    utility_bill_consistency: Literal["always", "sometimes", "rarely"] = Field(..., description="Utility bill payment consistency")

class CreditScoreResponse(BaseModel):
    score: int
    category: str
    breakdown: dict
    recommendations: list

def calculate_credit_score(data: CreditScoreRequest) -> CreditScoreResponse:
    """
    Calculate credit score based on Cameroon-specific factors
    Score range: 0-850
    Weights: Payment history (35%), Mobile money (25%), Utility bills (20%), Income stability (20%)
    """
    
    # Payment History Score (35% weight)
    payment_scores = {
        "always_on_time": 100,
        "occasionally_late": 70,
        "often_late": 30
    }
    payment_score = payment_scores[data.loan_repayment_history]
    
    # Mobile Money Usage Score (25% weight)
    mobile_money_scores = {
        "high": 95,  # High usage indicates financial activity
        "medium": 80,
        "low": 50
    }
    mobile_money_score = mobile_money_scores[data.mobile_money_usage]
    
    # Utility Bill Consistency Score (20% weight)
    utility_scores = {
        "always": 100,
        "sometimes": 60,
        "rarely": 20
    }
    utility_score = utility_scores[data.utility_bill_consistency]
    
    # Income Stability Score (20% weight)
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
    
    # Calculate weighted score
    weighted_score = (
        payment_score * 0.35 + 
        mobile_money_score * 0.25 + 
        utility_score * 0.20 + 
        income_score * 0.20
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
    
    if not recommendations:
        recommendations.append("Great job! Keep maintaining your excellent financial habits")
    
    breakdown = {
        "payment_history": {
            "score": payment_score,
            "weight": 35,
            "description": "Loan repayment history"
        },
        "mobile_money": {
            "score": mobile_money_score,
            "weight": 25,
            "description": "Mobile money usage"
        },
        "utility_bills": {
            "score": utility_score,
            "weight": 20,
            "description": "Utility bill payments"
        },
        "income_stability": {
            "score": income_score,
            "weight": 20,
            "description": "Income stability"
        }
    }
    
    return CreditScoreResponse(
        score=final_score,
        category=category,
        breakdown=breakdown,
        recommendations=recommendations
    )

@app.post("/api/calculate-score", response_model=CreditScoreResponse)
async def calculate_score(request: CreditScoreRequest):
    """Calculate credit score based on user input"""
    try:
        result = calculate_credit_score(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/")
async def read_index():
    """Serve the main application"""
    return FileResponse('static/index.html')

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "CrediQ API is running"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
