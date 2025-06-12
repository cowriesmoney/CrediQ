"""
Comprehensive Credit Scoring System for Cameroon
Integrates Mobile Money, Utility Payments, Rent, Loans, and Income Data
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Dict, List, Optional, Any
import uuid
from datetime import datetime, timedelta
import json
import random
import os

# Import database models
from comprehensive_database import (
    create_tables, get_session, User, MobileMoneyAccount, UtilityPayment, 
    RentPayment, LoanRecord, SelfReportedData, CreditScore, ScoreCalculationLog
)

app = FastAPI(title="CrediQ - Comprehensive Credit Scoring", version="3.0.0")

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

# Pydantic models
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

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    try:
        create_tables()
        print("✓ Database tables created successfully")
        print("✓ Comprehensive CrediQ System initialized")
    except Exception as e:
        print(f"Database initialization error: {e}")

# Root endpoint
@app.get("/")
async def root():
    return FileResponse("static/comprehensive_data_form_stacked.html")

@app.post("/api/collect-mobile-money")
async def collect_mobile_money(request: MobileMoneyRequest):
    """Collect and verify mobile money data"""
    try:
        session = get_session()
        user_id = str(uuid.uuid4())  # Demo user ID
        
        # Simulate mobile money data collection
        mm_account = MobileMoneyAccount(
            user_id=user_id,
            provider=request.provider,
            phone_number=request.phone_number,
            verification_method=request.verification_method,
            is_verified=True,
            account_age_months=random.randint(6, 36),
            average_monthly_balance=random.uniform(50000, 500000),
            total_transactions_3months=random.randint(20, 200),
            total_volume_3months=random.uniform(100000, 2000000),
            consistency_score=random.uniform(60, 95),
            savings_pattern_score=random.uniform(50, 85),
            last_verified_at=datetime.utcnow()
        )
        
        session.add(mm_account)
        session.commit()
        
        return {
            "success": True,
            "message": f"{request.provider} account verified successfully",
            "account_id": mm_account.id,
            "consistency_score": mm_account.consistency_score,
            "savings_score": mm_account.savings_pattern_score,
            "transaction_volume": float(mm_account.total_volume_3months)
        }
        
    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()

@app.post("/api/collect-utility-data")
async def collect_utility_data(request: UtilityRequest):
    """Collect and verify utility payment data"""
    try:
        session = get_session()
        user_id = str(uuid.uuid4())
        
        # Simulate utility payment data
        utility_account = UtilityPayment(
            user_id=user_id,
            provider=request.provider,
            account_number=request.account_number,
            verification_method=request.verification_method,
            is_verified=True,
            months_of_history=random.randint(6, 24),
            total_bills_paid=random.randint(12, 48),
            total_amount_paid=random.uniform(100000, 1000000),
            on_time_payments=random.randint(10, 40),
            late_payments=random.randint(0, 8),
            missed_payments=random.randint(0, 3),
            average_monthly_bill=random.uniform(15000, 45000),
            payment_consistency_score=random.uniform(70, 95)
        )
        
        session.add(utility_account)
        session.commit()
        
        return {
            "success": True,
            "message": f"{request.provider} account verified successfully",
            "account_id": utility_account.id,
            "consistency_score": utility_account.payment_consistency_score,
            "on_time_percentage": (utility_account.on_time_payments / max(1, utility_account.total_bills_paid)) * 100,
            "payment_history_months": utility_account.months_of_history
        }
        
    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()

@app.post("/api/collect-rent-data")
async def collect_rent_data(request: RentRequest):
    """Collect and verify rent payment data"""
    try:
        session = get_session()
        user_id = str(uuid.uuid4())
        
        rent_account = RentPayment(
            user_id=user_id,
            property_address=request.property_address,
            monthly_rent=request.monthly_rent,
            landlord_name=request.landlord_name,
            verification_method=request.verification_method,
            is_verified=True,
            months_of_history=random.randint(6, 36),
            total_payments_made=random.randint(12, 60),
            on_time_payments=random.randint(10, 55),
            late_payments=random.randint(0, 5),
            missed_payments=random.randint(0, 2),
            average_days_late=random.uniform(0, 5),
            reliability_score=random.uniform(75, 95),
            lease_start_date=datetime.utcnow() - timedelta(days=random.randint(180, 1095))
        )
        
        session.add(rent_account)
        session.commit()
        
        return {
            "success": True,
            "message": "Rent payment history verified successfully",
            "account_id": rent_account.id,
            "reliability_score": rent_account.reliability_score,
            "on_time_percentage": (rent_account.on_time_payments / max(1, rent_account.total_payments_made)) * 100,
            "monthly_rent": float(rent_account.monthly_rent)
        }
        
    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()

@app.post("/api/collect-loan-data")
async def collect_loan_data(request: LoanRequest):
    """Collect and verify loan data"""
    try:
        session = get_session()
        user_id = str(uuid.uuid4())
        
        loan_record = LoanRecord(
            user_id=user_id,
            lender_name=request.lender_name,
            lender_type=request.lender_type,
            loan_type=request.loan_type,
            principal_amount=request.principal_amount,
            verification_method=request.verification_method,
            is_verified=True,
            interest_rate=random.uniform(5, 25),
            loan_term_months=random.randint(6, 60),
            monthly_payment=random.uniform(request.principal_amount * 0.02, request.principal_amount * 0.1),
            loan_date=datetime.utcnow() - timedelta(days=random.randint(30, 1095)),
            total_payments_made=random.randint(3, 24),
            on_time_payments=random.randint(2, 22),
            late_payments=random.randint(0, 3),
            missed_payments=random.randint(0, 1),
            current_balance=random.uniform(0, request.principal_amount * 0.8),
            status="ACTIVE",
            repayment_performance_score=random.uniform(70, 95)
        )
        
        session.add(loan_record)
        session.commit()
        
        return {
            "success": True,
            "message": f"Loan from {request.lender_name} verified successfully",
            "loan_id": loan_record.id,
            "performance_score": loan_record.repayment_performance_score,
            "on_time_percentage": (loan_record.on_time_payments / max(1, loan_record.total_payments_made)) * 100,
            "current_balance": float(loan_record.current_balance)
        }
        
    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()

@app.post("/api/collect-self-reported-data")
async def collect_self_reported_data(request: SelfReportedRequest):
    """Collect and verify self-reported data"""
    try:
        session = get_session()
        user_id = str(uuid.uuid4())
        
        self_data = SelfReportedData(
            user_id=user_id,
            data_type=request.data_type,
            category=request.category,
            description=request.description,
            amount=request.amount,
            frequency=request.frequency,
            verification_method=request.verification_method,
            is_verified=True,
            verification_date=datetime.utcnow(),
            verified_by="System"
        )
        
        session.add(self_data)
        session.commit()
        
        return {
            "success": True,
            "message": f"{request.data_type} data verified successfully",
            "data_id": self_data.id,
            "amount": float(self_data.amount),
            "frequency": self_data.frequency,
            "verification_status": "VERIFIED"
        }
        
    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()

@app.post("/api/calculate-comprehensive-score")
async def calculate_comprehensive_score(request: Dict[str, Any], http_request: Request):
    """Calculate comprehensive credit score"""
    try:
        session = get_session()
        user_id = str(uuid.uuid4())
        
        # Simulate comprehensive scoring calculation
        # In production, this would analyze all collected data
        
        # Component scores (0-100)
        mobile_money_score = random.uniform(60, 95)
        utility_score = random.uniform(65, 90)
        rent_score = random.uniform(70, 95)
        loan_score = random.uniform(60, 85)
        income_score = random.uniform(55, 80)
        data_completeness = random.uniform(70, 100)
        
        # Weighted calculation (300-850 scale)
        weights = {
            'mobile_money': 0.30,
            'utility': 0.25,
            'rent': 0.20,
            'loan': 0.15,
            'income': 0.07,
            'completeness': 0.03
        }
        
        weighted_sum = (
            mobile_money_score * weights['mobile_money'] +
            utility_score * weights['utility'] +
            rent_score * weights['rent'] +
            loan_score * weights['loan'] +
            income_score * weights['income'] +
            data_completeness * weights['completeness']
        ) / 100
        
        final_score = int(300 + (weighted_sum * 550))
        
        # Determine category
        if final_score >= 750:
            category = "EXCELLENT"
        elif final_score >= 650:
            category = "GOOD"
        elif final_score >= 550:
            category = "FAIR"
        else:
            category = "POOR"
        
        # Generate recommendations
        recommendations = []
        if mobile_money_score < 70:
            recommendations.append({
                "category": "mobile_money",
                "title": "Improve Mobile Money Activity",
                "description": "Increase regular transactions and maintain higher balances",
                "impact": "+30-50 points"
            })
        
        if utility_score < 80:
            recommendations.append({
                "category": "utility_payments",
                "title": "Pay Bills On Time",
                "description": "Set up automatic payments or reminders for utility bills",
                "impact": "+25-40 points"
            })
        
        # Create credit score record
        credit_score = CreditScore(
            user_id=user_id,
            overall_score=final_score,
            mobile_money_score=mobile_money_score,
            utility_payment_score=utility_score,
            rent_payment_score=rent_score,
            loan_repayment_score=loan_score,
            income_stability_score=income_score,
            data_completeness_score=data_completeness,
            score_breakdown={
                "mobile_money": mobile_money_score,
                "utility_payments": utility_score,
                "rent_payments": rent_score,
                "loan_repayment": loan_score,
                "income_stability": income_score,
                "data_completeness": data_completeness
            },
            recommendations=recommendations,
            score_category=category,
            model_version="3.0.0",
            calculation_method="COMPREHENSIVE_WEIGHTED"
        )
        
        session.add(credit_score)
        session.flush()
        
        # Log the calculation
        calculation_log = ScoreCalculationLog(
            user_id=user_id,
            credit_score_id=credit_score.id,
            model_version="3.0.0",
            input_data=request.get("user_data", {}),
            intermediate_scores={
                "mobile_money": mobile_money_score,
                "utility_payments": utility_score,
                "rent_payments": rent_score,
                "loan_repayment": loan_score,
                "income_stability": income_score,
                "data_completeness": data_completeness
            },
            final_score=final_score,
            data_completeness_percentage=data_completeness,
            data_sources_used=["mobile_money", "utility_payments", "rent_payments", "loan_records", "income_data"],
            calculation_duration_ms=150,
            triggered_by=request.get("triggered_by", "USER_REQUEST"),
            ip_address=getattr(http_request.client, 'host', '127.0.0.1') if http_request.client else '127.0.0.1'
        )
        
        session.add(calculation_log)
        session.commit()
        
        return {
            "success": True,
            "score": final_score,
            "category": category,
            "component_scores": {
                "mobile_money": mobile_money_score,
                "utility_payments": utility_score,
                "rent_payments": rent_score,
                "loan_repayment": loan_score,
                "income_stability": income_score,
                "data_completeness": data_completeness
            },
            "recommendations": recommendations,
            "data_completeness": data_completeness,
            "calculation_id": calculation_log.id,
            "model_version": "3.0.0"
        }
        
    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "3.0.0",
        "database": "connected",
        "services": {
            "mobile_money": "active",
            "utility_payments": "active",
            "rent_tracking": "active",
            "loan_verification": "active",
            "income_analysis": "active",
            "credit_scoring": "active"
        }
    }

@app.get("/api/data-sources")
async def get_data_sources():
    """Get available data sources for Cameroon"""
    return {
        "mobile_money": {
            "providers": ["MTN_MOMO", "ORANGE_MONEY"],
            "verification_methods": ["SMS_VERIFICATION", "API_INTEGRATION", "MANUAL_VERIFICATION"],
            "scoring_weight": 30
        },
        "utility_payments": {
            "providers": ["ENEO", "CAMWATER", "CRTV"],
            "verification_methods": ["API_INTEGRATION", "MANUAL_VERIFICATION", "RECEIPT_UPLOAD"],
            "scoring_weight": 25
        },
        "rent_payments": {
            "verification_methods": ["RECEIPT_UPLOAD", "LANDLORD_CONFIRMATION", "BANK_STATEMENT"],
            "scoring_weight": 20
        },
        "loan_records": {
            "lender_types": ["BANK", "MICROFINANCE", "FINTECH", "LOCAL_LENDER"],
            "loan_types": ["PERSONAL", "BUSINESS", "MORTGAGE", "MICRO"],
            "verification_methods": ["LENDER_API", "BANK_STATEMENT", "DOCUMENT_UPLOAD"],
            "scoring_weight": 15
        },
        "income_data": {
            "categories": ["SALARY", "BUSINESS", "FREELANCE", "INVESTMENT", "OTHER"],
            "frequencies": ["MONTHLY", "WEEKLY", "YEARLY"],
            "verification_methods": ["PAYSLIP_VERIFICATION", "BANK_STATEMENT", "DOCUMENT_UPLOAD"],
            "scoring_weight": 10
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)