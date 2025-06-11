from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from pydantic import BaseModel, Field
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Literal, List
import json
import uvicorn
import os

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/crediq")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    scores = relationship("CreditScore", back_populates="user")

class CreditScore(Base):
    __tablename__ = "credit_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    monthly_income = Column(Float, nullable=False)
    loan_repayment_history = Column(String, nullable=False)
    mobile_money_usage = Column(String, nullable=False)
    utility_bill_consistency = Column(String, nullable=False)
    score = Column(Integer, nullable=False)
    category = Column(String, nullable=False)
    breakdown = Column(String, nullable=False)
    recommendations = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="scores")

# Security
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    username: str
    password: str

class CreditScoreRequest(BaseModel):
    monthly_income: float = Field(..., ge=0)
    loan_repayment_history: Literal["always_on_time", "occasionally_late", "often_late"]
    mobile_money_usage: Literal["high", "medium", "low"]
    utility_bill_consistency: Literal["always", "sometimes", "rarely"]

# Security
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

app = FastAPI(title="CrediQ - Cameroon Credit Score Simulator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth functions
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def get_current_user(db: Session = Depends(get_db), username: str = Depends(verify_token)):
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def get_current_admin_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return current_user

# Credit scoring function
def calculate_credit_score(data: CreditScoreRequest) -> dict:
    # Payment History Score (35% weight)
    payment_scores = {
        "always_on_time": 100,
        "occasionally_late": 70,
        "often_late": 30
    }
    payment_score = payment_scores[data.loan_repayment_history]
    
    # Mobile Money Usage Score (25% weight)
    mobile_money_scores = {
        "high": 95,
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
    elif final_score >= 650:
        category = "Good"
    elif final_score >= 550:
        category = "Fair"
    else:
        category = "Poor"
    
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
    
    return {
        "score": final_score,
        "category": category,
        "breakdown": breakdown,
        "recommendations": recommendations
    }

# Routes
@app.post("/api/register")
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(status_code=400, detail="Username already registered")
    
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = get_password_hash(user_data.password)
    user_count = db.query(User).count()
    
    db_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        is_admin=(user_count == 0)  # First user is admin
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return {
        "id": db_user.id,
        "username": db_user.username,
        "email": db_user.email,
        "is_admin": db_user.is_admin,
        "created_at": db_user.created_at
    }

@app.post("/api/login")
async def login(form_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "is_admin": current_user.is_admin,
        "created_at": current_user.created_at
    }

@app.post("/api/calculate-score")
async def calculate_score(
    request: CreditScoreRequest, 
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    result = calculate_credit_score(request)
    
    # Save to database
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
    
    return result

@app.get("/api/user/scores")
async def get_user_scores(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    scores = db.query(CreditScore).filter(CreditScore.user_id == current_user.id).order_by(CreditScore.created_at.desc()).all()
    
    score_data = []
    for score in scores:
        score_data.append({
            "id": score.id,
            "score": score.score,
            "category": score.category,
            "breakdown": json.loads(score.breakdown),
            "recommendations": json.loads(score.recommendations),
            "created_at": score.created_at
        })
    
    return {"scores": score_data, "total_count": len(score_data)}

@app.get("/api/admin/users")
async def get_all_users(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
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
    total_users = db.query(User).count()
    total_scores = db.query(CreditScore).count()
    avg_score = db.query(func.avg(CreditScore.score)).scalar() or 0
    
    score_distribution = {
        "Excellent": db.query(CreditScore).filter(CreditScore.category == "Excellent").count(),
        "Good": db.query(CreditScore).filter(CreditScore.category == "Good").count(),
        "Fair": db.query(CreditScore).filter(CreditScore.category == "Fair").count(),
        "Poor": db.query(CreditScore).filter(CreditScore.category == "Poor").count()
    }
    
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
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.is_admin:
        raise HTTPException(status_code=400, detail="Cannot delete admin user")
    
    # Delete user's scores first
    db.query(CreditScore).filter(CreditScore.user_id == user_id).delete()
    db.delete(user)
    db.commit()
    
    return {"message": "User deleted successfully"}

@app.get("/")
async def read_index():
    return FileResponse('static/app_full.html')

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "CrediQ API is running"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)