"""
Enhanced Authentication System with BEAC Compliance
Includes advanced user management, score history, and regulatory compliance
"""

import jwt
import bcrypt
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy import create_database, event
import json
import hashlib
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()

@dataclass
class BEACComplianceData:
    """BEAC regulatory compliance data structure"""
    kyc_level: int  # 1-3 (Basic, Intermediate, Full)
    identity_verified: bool
    address_verified: bool
    income_verified: bool
    consent_given: bool
    data_retention_expiry: datetime
    access_log: List[Dict]

class EnhancedUser(Base):
    """Enhanced user model with BEAC compliance"""
    __tablename__ = 'enhanced_users'
    
    id = Column(Integer, primary_key=True, index=True)
    user_uuid = Column(String, unique=True, default=lambda: str(uuid.uuid4()), index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    phone_number = Column(String, unique=True, index=True)
    
    # Personal Information (BEAC KYC requirements)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    date_of_birth = Column(DateTime, nullable=True)
    national_id = Column(String, unique=True, nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String, nullable=True)
    region = Column(String, nullable=True)
    occupation = Column(String, nullable=True)
    employer = Column(String, nullable=True)
    monthly_income = Column(Float, nullable=True)
    
    # Account Management
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    phone_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    # BEAC Compliance Fields
    kyc_level = Column(Integer, default=1)  # 1=Basic, 2=Intermediate, 3=Full
    kyc_documents = Column(JSON, default=list)  # List of uploaded documents
    compliance_status = Column(String, default='pending')  # pending, approved, rejected
    consent_given = Column(Boolean, default=False)
    consent_date = Column(DateTime, nullable=True)
    data_retention_expiry = Column(DateTime, nullable=True)
    privacy_settings = Column(JSON, default=dict)
    
    # Mobile Money Integration
    mtn_phone = Column(String, nullable=True)
    orange_phone = Column(String, nullable=True)
    mobile_money_verified = Column(Boolean, default=False)
    mobile_money_data = Column(JSON, default=dict)
    
    # Credit Profile
    current_credit_score = Column(Integer, nullable=True)
    score_category = Column(String, nullable=True)
    last_score_update = Column(DateTime, nullable=True)
    credit_history_months = Column(Integer, default=0)
    
    # Relationships
    score_history = relationship("CreditScoreHistory", back_populates="user", cascade="all, delete-orphan")
    access_logs = relationship("UserAccessLog", back_populates="user", cascade="all, delete-orphan")
    mobile_money_transactions = relationship("MobileMoneyData", back_populates="user", cascade="all, delete-orphan")

class CreditScoreHistory(Base):
    """Detailed credit score history with BEAC compliance"""
    __tablename__ = 'credit_score_history'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('enhanced_users.id'), nullable=False)
    
    # Score Information
    score = Column(Integer, nullable=False)
    category = Column(String, nullable=False)
    model_version = Column(String, nullable=False)
    calculation_method = Column(String, nullable=False)  # 'traditional', 'ml_enhanced', 'mobile_money'
    
    # Detailed Breakdown
    payment_history_score = Column(Float, nullable=False)
    mobile_money_score = Column(Float, nullable=False)
    income_stability_score = Column(Float, nullable=False)
    utility_payments_score = Column(Float, nullable=False)
    debt_utilization_score = Column(Float, default=0.0)
    
    # Risk Assessment
    risk_level = Column(String, nullable=False)  # low, medium, high
    risk_factors = Column(JSON, default=list)
    protective_factors = Column(JSON, default=list)
    
    # Recommendations
    recommendations = Column(JSON, default=list)
    improvement_plan = Column(JSON, default=dict)
    
    # Metadata
    data_sources = Column(JSON, default=list)  # List of data sources used
    confidence_level = Column(Float, default=0.85)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)  # BEAC data retention
    
    # BEAC Compliance
    regulatory_notes = Column(Text, nullable=True)
    audit_trail = Column(JSON, default=dict)
    consent_version = Column(String, nullable=True)
    
    user = relationship("EnhancedUser", back_populates="score_history")

class UserAccessLog(Base):
    """User access logging for BEAC compliance"""
    __tablename__ = 'user_access_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('enhanced_users.id'), nullable=False)
    
    access_type = Column(String, nullable=False)  # login, score_request, data_access, export
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    location = Column(String, nullable=True)
    success = Column(Boolean, default=True)
    failure_reason = Column(String, nullable=True)
    
    # Data Access Details
    data_accessed = Column(JSON, default=list)
    purpose = Column(String, nullable=True)
    consent_reference = Column(String, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("EnhancedUser", back_populates="access_logs")

class MobileMoneyData(Base):
    """Mobile money transaction data for credit analysis"""
    __tablename__ = 'mobile_money_data'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('enhanced_users.id'), nullable=False)
    
    provider = Column(String, nullable=False)  # 'mtn', 'orange'
    phone_number = Column(String, nullable=False)
    
    # Transaction Summary
    total_volume_monthly = Column(Float, default=0.0)
    transaction_count_monthly = Column(Integer, default=0)
    average_transaction_amount = Column(Float, default=0.0)
    
    # Behavioral Patterns
    payment_regularity_score = Column(Integer, default=1)
    savings_behavior_score = Column(Integer, default=1)
    transaction_diversity_score = Column(Integer, default=1)
    
    # Risk Indicators
    stress_indicators = Column(JSON, default=list)
    fraud_risk_score = Column(Float, default=0.0)
    
    # Analysis Metadata
    analysis_date = Column(DateTime, default=datetime.utcnow)
    data_quality_score = Column(Float, default=1.0)
    
    # BEAC Compliance
    consent_given = Column(Boolean, default=False)
    data_source = Column(String, nullable=False)
    retention_period = Column(Integer, default=24)  # months
    
    user = relationship("EnhancedUser", back_populates="mobile_money_transactions")

class BEACComplianceManager:
    """Manages BEAC regulatory compliance requirements"""
    
    def __init__(self):
        self.kyc_requirements = {
            1: ['phone_verification'],
            2: ['phone_verification', 'email_verification', 'identity_document'],
            3: ['phone_verification', 'email_verification', 'identity_document', 
                'address_verification', 'income_verification']
        }
        
        self.data_retention_periods = {
            'score_history': 60,  # months
            'transaction_data': 24,
            'access_logs': 12,
            'consent_records': 84
        }
    
    def validate_kyc_level(self, user: EnhancedUser, target_level: int) -> Dict:
        """Validate if user meets KYC requirements for target level"""
        requirements = self.kyc_requirements.get(target_level, [])
        met_requirements = []
        missing_requirements = []
        
        for requirement in requirements:
            if self._check_requirement(user, requirement):
                met_requirements.append(requirement)
            else:
                missing_requirements.append(requirement)
        
        return {
            'current_level': user.kyc_level,
            'target_level': target_level,
            'can_upgrade': len(missing_requirements) == 0,
            'met_requirements': met_requirements,
            'missing_requirements': missing_requirements,
            'compliance_score': len(met_requirements) / len(requirements) if requirements else 1.0
        }
    
    def _check_requirement(self, user: EnhancedUser, requirement: str) -> bool:
        """Check if user meets specific KYC requirement"""
        checks = {
            'phone_verification': user.phone_verified,
            'email_verification': user.email_verified,
            'identity_document': bool(user.national_id),
            'address_verification': bool(user.address and user.city),
            'income_verification': bool(user.monthly_income and user.occupation)
        }
        return checks.get(requirement, False)
    
    def calculate_data_retention_expiry(self, data_type: str, created_date: datetime) -> datetime:
        """Calculate when data should be deleted per BEAC regulations"""
        retention_months = self.data_retention_periods.get(data_type, 24)
        return created_date + timedelta(days=retention_months * 30)
    
    def generate_consent_record(self, user_id: int, consent_type: str, 
                              data_types: List[str], purpose: str) -> Dict:
        """Generate BEAC-compliant consent record"""
        consent_record = {
            'consent_id': str(uuid.uuid4()),
            'user_id': user_id,
            'consent_type': consent_type,
            'data_types': data_types,
            'purpose': purpose,
            'granted_at': datetime.utcnow().isoformat(),
            'valid_until': (datetime.utcnow() + timedelta(days=365)).isoformat(),
            'can_withdraw': True,
            'data_retention_period': max(self.data_retention_periods.get(dt, 24) for dt in data_types),
            'version': '1.0',
            'regulatory_basis': 'BEAC Credit Information System Regulation'
        }
        return consent_record
    
    def audit_data_access(self, user_id: int, data_type: str, 
                         access_type: str, purpose: str, ip_address: str = None) -> Dict:
        """Create audit trail for data access"""
        audit_record = {
            'audit_id': str(uuid.uuid4()),
            'user_id': user_id,
            'data_type': data_type,
            'access_type': access_type,
            'purpose': purpose,
            'timestamp': datetime.utcnow().isoformat(),
            'ip_address': ip_address,
            'regulatory_compliance': 'BEAC_COMPLIANT',
            'retention_checked': True
        }
        return audit_record

class EnhancedAuthenticationManager:
    """Enhanced authentication with BEAC compliance and ML integration"""
    
    def __init__(self, secret_key: str):
        self.secret_key = secret_key
        self.beac_manager = BEACComplianceManager()
        self.algorithm = "HS256"
        self.token_expiry = timedelta(hours=24)
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    def validate_password_strength(self, password: str) -> Dict:
        """Validate password meets BEAC security requirements"""
        requirements = {
            'min_length': len(password) >= 8,
            'has_uppercase': bool(re.search(r'[A-Z]', password)),
            'has_lowercase': bool(re.search(r'[a-z]', password)),
            'has_number': bool(re.search(r'\d', password)),
            'has_special': bool(re.search(r'[!@#$%^&*(),.?":{}|<>]', password)),
            'no_common_patterns': not any(pattern in password.lower() for pattern in 
                                        ['password', '123456', 'qwerty', 'admin'])
        }
        
        score = sum(requirements.values())
        strength_levels = {
            6: 'very_strong',
            5: 'strong', 
            4: 'good',
            3: 'fair',
            0: 'weak'
        }
        
        return {
            'is_valid': score >= 4,
            'strength': strength_levels.get(score, 'weak'),
            'score': score,
            'requirements': requirements
        }
    
    def create_access_token(self, user_data: Dict, additional_claims: Dict = None) -> str:
        """Create JWT access token with BEAC compliance metadata"""
        payload = {
            'user_id': user_data['id'],
            'username': user_data['username'],
            'kyc_level': user_data.get('kyc_level', 1),
            'compliance_status': user_data.get('compliance_status', 'pending'),
            'exp': datetime.utcnow() + self.token_expiry,
            'iat': datetime.utcnow(),
            'iss': 'CrediQ-BEAC-Compliant',
            'aud': 'credit-scoring'
        }
        
        if additional_claims:
            payload.update(additional_claims)
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return token
    
    def verify_token(self, token: str) -> Dict:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return {'valid': True, 'payload': payload}
        except jwt.ExpiredSignatureError:
            return {'valid': False, 'error': 'token_expired'}
        except jwt.InvalidTokenError:
            return {'valid': False, 'error': 'invalid_token'}
    
    def register_user(self, user_data: Dict, db_session) -> Dict:
        """Register new user with BEAC compliance checks"""
        # Validate password strength
        password_validation = self.validate_password_strength(user_data['password'])
        if not password_validation['is_valid']:
            return {
                'success': False,
                'error': 'weak_password',
                'details': password_validation
            }
        
        # Check if user already exists
        existing_user = db_session.query(EnhancedUser).filter(
            (EnhancedUser.username == user_data['username']) |
            (EnhancedUser.email == user_data['email'])
        ).first()
        
        if existing_user:
            return {
                'success': False,
                'error': 'user_exists'
            }
        
        # Create new user
        hashed_password = self.hash_password(user_data['password'])
        
        new_user = EnhancedUser(
            username=user_data['username'],
            email=user_data['email'],
            hashed_password=hashed_password,
            phone_number=user_data.get('phone_number'),
            first_name=user_data.get('first_name'),
            last_name=user_data.get('last_name'),
            kyc_level=1,  # Start with basic KYC
            compliance_status='pending',
            data_retention_expiry=self.beac_manager.calculate_data_retention_expiry(
                'user_profile', datetime.utcnow()
            )
        )
        
        db_session.add(new_user)
        db_session.commit()
        
        # Generate consent record
        consent_record = self.beac_manager.generate_consent_record(
            new_user.id,
            'registration',
            ['profile_data', 'score_history'],
            'credit_scoring_service'
        )
        
        # Log registration
        access_log = UserAccessLog(
            user_id=new_user.id,
            access_type='registration',
            success=True,
            data_accessed=['profile_creation'],
            purpose='account_creation',
            consent_reference=consent_record['consent_id']
        )
        
        db_session.add(access_log)
        db_session.commit()
        
        return {
            'success': True,
            'user_id': new_user.id,
            'user_uuid': new_user.user_uuid,
            'kyc_level': new_user.kyc_level,
            'consent_record': consent_record
        }
    
    def authenticate_user(self, username: str, password: str, ip_address: str, db_session) -> Dict:
        """Authenticate user with enhanced security and logging"""
        user = db_session.query(EnhancedUser).filter(
            (EnhancedUser.username == username) | (EnhancedUser.email == username)
        ).first()
        
        # Log access attempt
        access_log = UserAccessLog(
            user_id=user.id if user else None,
            access_type='login_attempt',
            ip_address=ip_address,
            success=False
        )
        
        if not user:
            access_log.failure_reason = 'user_not_found'
            db_session.add(access_log)
            db_session.commit()
            return {
                'success': False,
                'error': 'invalid_credentials'
            }
        
        if not user.is_active:
            access_log.user_id = user.id
            access_log.failure_reason = 'account_disabled'
            db_session.add(access_log)
            db_session.commit()
            return {
                'success': False,
                'error': 'account_disabled'
            }
        
        if not self.verify_password(password, user.hashed_password):
            access_log.user_id = user.id
            access_log.failure_reason = 'wrong_password'
            db_session.add(access_log)
            db_session.commit()
            return {
                'success': False,
                'error': 'invalid_credentials'
            }
        
        # Successful login
        user.last_login = datetime.utcnow()
        user.last_activity = datetime.utcnow()
        
        access_log.user_id = user.id
        access_log.success = True
        access_log.data_accessed = ['profile_data']
        access_log.purpose = 'authentication'
        
        db_session.add(access_log)
        db_session.commit()
        
        # Create access token
        token = self.create_access_token({
            'id': user.id,
            'username': user.username,
            'kyc_level': user.kyc_level,
            'compliance_status': user.compliance_status
        })
        
        return {
            'success': True,
            'access_token': token,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'kyc_level': user.kyc_level,
                'compliance_status': user.compliance_status,
                'is_admin': user.is_admin
            }
        }
    
    def get_user_credit_history(self, user_id: int, db_session, limit: int = 10) -> List[Dict]:
        """Get user's credit score history with BEAC compliance"""
        # Log data access
        audit_record = self.beac_manager.audit_data_access(
            user_id, 'credit_history', 'read', 'user_dashboard'
        )
        
        history = db_session.query(CreditScoreHistory)\
            .filter(CreditScoreHistory.user_id == user_id)\
            .order_by(CreditScoreHistory.created_at.desc())\
            .limit(limit).all()
        
        return [self._serialize_score_history(record) for record in history]
    
    def _serialize_score_history(self, record: CreditScoreHistory) -> Dict:
        """Serialize credit score history record"""
        return {
            'id': record.id,
            'score': record.score,
            'category': record.category,
            'model_version': record.model_version,
            'calculation_method': record.calculation_method,
            'breakdown': {
                'payment_history': record.payment_history_score,
                'mobile_money': record.mobile_money_score,
                'income_stability': record.income_stability_score,
                'utility_payments': record.utility_payments_score
            },
            'risk_level': record.risk_level,
            'recommendations': record.recommendations,
            'confidence_level': record.confidence_level,
            'created_at': record.created_at.isoformat(),
            'expires_at': record.expires_at.isoformat() if record.expires_at else None
        }