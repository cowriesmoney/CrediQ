"""
CrediQ - Cameroon Credit Score Platform
Main application file with Flask setup and database initialization
"""

import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'crediq-secret-key-2025')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 300,
}

# Initialize extensions
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Database Models
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    credit_scores = db.relationship('CreditScore', backref='user', lazy=True, cascade='all, delete-orphan')
    user_settings = db.relationship('UserSettings', backref='user', uselist=False, cascade='all, delete-orphan')
    admin_logs = db.relationship('AdminLog', foreign_keys='AdminLog.admin_id', backref='admin', lazy=True)
    target_logs = db.relationship('AdminLog', foreign_keys='AdminLog.target_user_id', backref='target_user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

class CreditScore(db.Model):
    __tablename__ = 'credit_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Input factors
    monthly_income = db.Column(db.Float, nullable=False)
    loan_repayment_history = db.Column(db.String(50), nullable=False)
    mobile_money_usage = db.Column(db.String(50), nullable=False)
    utility_bill_consistency = db.Column(db.String(50), nullable=False)
    rent_payment_consistency = db.Column(db.String(50), nullable=False)
    current_loans = db.Column(db.String(50), nullable=False)
    crtv_payment_consistency = db.Column(db.String(50), nullable=False)
    savings_frequency = db.Column(db.String(50), nullable=False)
    
    # Results
    score = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    breakdown = db.Column(db.Text, nullable=False)  # JSON string
    recommendations = db.Column(db.Text, nullable=False)  # JSON string
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class UserSettings(db.Model):
    __tablename__ = 'user_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    notifications_enabled = db.Column(db.Boolean, default=True)
    email_notifications = db.Column(db.Boolean, default=True)
    data_sharing_consent = db.Column(db.Boolean, default=False)
    privacy_level = db.Column(db.String(20), default='standard')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AdminLog(db.Model):
    __tablename__ = 'admin_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    target_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    details = db.Column(db.Text, nullable=True)  # JSON string
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

def create_demo_data():
    """Create demo users and admin if they don't exist"""
    try:
        # Create admin user
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@crediq.cm',
                is_admin=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            
            db.session.flush()  # Get admin.id
            
            # Create admin settings
            admin_settings = UserSettings(user_id=admin.id)
            db.session.add(admin_settings)
        
        # Create demo user
        demo_user = User.query.filter_by(username='demo_user').first()
        if not demo_user:
            demo_user = User(
                username='demo_user',
                email='demo@crediq.cm'
            )
            demo_user.set_password('demo123')
            db.session.add(demo_user)
            db.session.flush()  # Get demo_user.id
            
            # Create demo user settings
            demo_settings = UserSettings(user_id=demo_user.id)
            db.session.add(demo_settings)
            
            # Create demo credit score
            import json
            demo_score = CreditScore(
                user_id=demo_user.id,
                monthly_income=350000,
                loan_repayment_history='always_on_time',
                mobile_money_usage='high',
                utility_bill_consistency='always',
                rent_payment_consistency='always_on_time',
                current_loans='one_loan',
                crtv_payment_consistency='always_current',
                savings_frequency='monthly',
                score=652,
                category='Good',
                breakdown=json.dumps({
                    'payment_history': 25,
                    'mobile_money': 20,
                    'utility_bills': 15,
                    'income_stability': 15,
                    'rent_payments': 10,
                    'current_loans': 5,
                    'crtv_payments': 5,
                    'savings': 5
                }),
                recommendations=json.dumps([
                    'Continue maintaining excellent payment history',
                    'Consider increasing your savings rate',
                    'Keep mobile money usage high for better credit visibility'
                ])
            )
            db.session.add(demo_score)
        
        db.session.commit()
        logger.info("Demo data created successfully")
        
    except Exception as e:
        logger.error(f"Error creating demo data: {e}")
        db.session.rollback()

# Create tables and demo data
with app.app_context():
    try:
        db.create_all()
        create_demo_data()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization error: {e}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)