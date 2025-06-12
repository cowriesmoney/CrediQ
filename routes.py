"""
Main routes for CrediQ Flask application
"""

import json
from datetime import datetime, timedelta
from flask import request, jsonify, render_template_string, send_from_directory
from app import app, db, User, CreditScore, UserSettings, AdminLog
from auth import create_access_token, authenticate_user, login_required, admin_required, get_current_user
from credit_scoring import calculate_credit_score, simulate_growth

# Static file serving
@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('static', filename)

# Main pages
@app.route('/')
def index():
    """Serve main landing page"""
    return send_from_directory('static', 'index.html')

@app.route('/app')
def main_app():
    """Serve main application"""
    return send_from_directory('static', 'crediq_app.html')

@app.route('/admin')
def admin_dashboard():
    """Serve admin dashboard"""
    return send_from_directory('static', 'admin_dashboard.html')

@app.route('/simulator')
def growth_simulator():
    """Serve growth simulator"""
    return send_from_directory('static', 'credit_growth_simulator.html')

# Authentication endpoints
@app.route('/api/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        
        # Validate required fields
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        
        if not username or not email or not password:
            return jsonify({'error': 'All fields are required'}), 400
        
        if len(username) < 3:
            return jsonify({'error': 'Username must be at least 3 characters'}), 400
        
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        # Check if user already exists
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already exists'}), 400
        
        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()  # Get user ID
        
        # Create user settings
        settings = UserSettings(user_id=user.id)
        db.session.add(settings)
        
        db.session.commit()
        
        # Create access token
        access_token = create_access_token(username)
        
        return jsonify({
            'message': 'User registered successfully',
            'access_token': access_token,
            'token_type': 'bearer',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_admin': user.is_admin
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500

@app.route('/api/login', methods=['POST'])
def login():
    """Authenticate user"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        if not username or not password:
            return jsonify({'error': 'Username and password are required'}), 400
        
        user = authenticate_user(username, password)
        if not user:
            return jsonify({'error': 'Invalid username or password'}), 401
        
        access_token = create_access_token(username)
        
        return jsonify({
            'access_token': access_token,
            'token_type': 'bearer',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_admin': user.is_admin
            }
        })
        
    except Exception as e:
        return jsonify({'error': f'Login failed: {str(e)}'}), 500

@app.route('/api/user/profile', methods=['GET'])
@login_required
def get_user_profile(current_user):
    """Get current user profile"""
    return jsonify({
        'id': current_user.id,
        'username': current_user.username,
        'email': current_user.email,
        'is_admin': current_user.is_admin,
        'created_at': current_user.created_at.isoformat(),
        'score_count': len(current_user.credit_scores)
    })

# Credit scoring endpoints
@app.route('/api/calculate-score', methods=['POST'])
def calculate_score_anonymous():
    """Calculate credit score for anonymous users"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = [
            'monthly_income', 'loan_repayment_history', 'mobile_money_usage',
            'utility_bill_consistency', 'rent_payment_consistency', 'current_loans',
            'crtv_payment_consistency', 'savings_frequency'
        ]
        
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        score, category, breakdown, recommendations = calculate_credit_score(data)
        
        return jsonify({
            'score': score,
            'category': category,
            'breakdown': breakdown,
            'recommendations': recommendations,
            'calculated_at': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': f'Score calculation failed: {str(e)}'}), 500

@app.route('/api/calculate-score-authenticated', methods=['POST'])
@login_required
def calculate_score_authenticated(current_user):
    """Calculate and save credit score for authenticated users"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = [
            'monthly_income', 'loan_repayment_history', 'mobile_money_usage',
            'utility_bill_consistency', 'rent_payment_consistency', 'current_loans',
            'crtv_payment_consistency', 'savings_frequency'
        ]
        
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        score, category, breakdown, recommendations = calculate_credit_score(data)
        
        # Save to database
        credit_score = CreditScore(
            user_id=current_user.id,
            monthly_income=float(data['monthly_income']),
            loan_repayment_history=data['loan_repayment_history'],
            mobile_money_usage=data['mobile_money_usage'],
            utility_bill_consistency=data['utility_bill_consistency'],
            rent_payment_consistency=data['rent_payment_consistency'],
            current_loans=data['current_loans'],
            crtv_payment_consistency=data['crtv_payment_consistency'],
            savings_frequency=data['savings_frequency'],
            score=score,
            category=category,
            breakdown=json.dumps(breakdown),
            recommendations=json.dumps(recommendations)
        )
        
        db.session.add(credit_score)
        db.session.commit()
        
        return jsonify({
            'id': credit_score.id,
            'score': score,
            'category': category,
            'breakdown': breakdown,
            'recommendations': recommendations,
            'created_at': credit_score.created_at.isoformat()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Score calculation failed: {str(e)}'}), 500

@app.route('/api/user/scores', methods=['GET'])
@login_required
def get_user_scores(current_user):
    """Get all credit scores for current user"""
    try:
        scores = CreditScore.query.filter_by(user_id=current_user.id)\
                                .order_by(CreditScore.created_at.desc()).all()
        
        score_list = []
        for score in scores:
            score_list.append({
                'id': score.id,
                'score': score.score,
                'category': score.category,
                'breakdown': json.loads(score.breakdown),
                'recommendations': json.loads(score.recommendations),
                'monthly_income': score.monthly_income,
                'created_at': score.created_at.isoformat()
            })
        
        return jsonify({
            'scores': score_list,
            'total_count': len(score_list)
        })
        
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve scores: {str(e)}'}), 500

# Growth simulation endpoint
@app.route('/api/growth-simulation', methods=['POST'])
@login_required
def simulate_growth_endpoint(current_user):
    """Simulate credit score growth"""
    try:
        data = request.get_json()
        actions = data.get('actions', [])
        timeframe_months = data.get('timeframe_months', 24)
        
        if not actions:
            return jsonify({'error': 'No improvement actions selected'}), 400
        
        # Get user's latest score
        latest_score = CreditScore.query.filter_by(user_id=current_user.id)\
                                       .order_by(CreditScore.created_at.desc()).first()
        
        if not latest_score:
            return jsonify({'error': 'No credit score found. Please calculate your score first.'}), 404
        
        simulation_result = simulate_growth(latest_score.score, actions, timeframe_months)
        
        return jsonify(simulation_result)
        
    except Exception as e:
        return jsonify({'error': f'Growth simulation failed: {str(e)}'}), 500

# User settings endpoints
@app.route('/api/user/settings', methods=['GET'])
@login_required
def get_user_settings(current_user):
    """Get user settings"""
    try:
        settings = UserSettings.query.filter_by(user_id=current_user.id).first()
        if not settings:
            # Create default settings
            settings = UserSettings(user_id=current_user.id)
            db.session.add(settings)
            db.session.commit()
        
        return jsonify({
            'id': settings.id,
            'user_id': settings.user_id,
            'notifications_enabled': settings.notifications_enabled,
            'email_notifications': settings.email_notifications,
            'data_sharing_consent': settings.data_sharing_consent,
            'privacy_level': settings.privacy_level,
            'created_at': settings.created_at.isoformat(),
            'updated_at': settings.updated_at.isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve settings: {str(e)}'}), 500

@app.route('/api/user/settings', methods=['PUT'])
@login_required
def update_user_settings(current_user):
    """Update user settings"""
    try:
        data = request.get_json()
        
        settings = UserSettings.query.filter_by(user_id=current_user.id).first()
        if not settings:
            settings = UserSettings(user_id=current_user.id)
            db.session.add(settings)
        
        # Update settings
        if 'notifications_enabled' in data:
            settings.notifications_enabled = bool(data['notifications_enabled'])
        if 'email_notifications' in data:
            settings.email_notifications = bool(data['email_notifications'])
        if 'data_sharing_consent' in data:
            settings.data_sharing_consent = bool(data['data_sharing_consent'])
        if 'privacy_level' in data:
            settings.privacy_level = data['privacy_level']
        
        settings.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({'message': 'Settings updated successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to update settings: {str(e)}'}), 500

# Admin endpoints
@app.route('/api/admin/users', methods=['GET'])
@admin_required
def get_all_users(current_admin):
    """Get all users (admin only)"""
    try:
        users = User.query.all()
        user_list = []
        
        for user in users:
            score_count = CreditScore.query.filter_by(user_id=user.id).count()
            user_list.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_admin': user.is_admin,
                'created_at': user.created_at.isoformat(),
                'score_count': score_count
            })
        
        return jsonify({
            'users': user_list,
            'total_count': len(user_list)
        })
        
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve users: {str(e)}'}), 500

@app.route('/api/admin/stats', methods=['GET'])
@admin_required
def get_admin_stats(current_admin):
    """Get system statistics (admin only)"""
    try:
        total_users = User.query.count()
        total_scores = CreditScore.query.count()
        
        # Calculate average score
        scores = db.session.query(CreditScore.score).all()
        avg_score = sum(score[0] for score in scores) / len(scores) if scores else 0
        
        # Score distribution
        excellent = CreditScore.query.filter(CreditScore.score >= 750).count()
        good = CreditScore.query.filter(CreditScore.score >= 650, CreditScore.score < 750).count()
        fair = CreditScore.query.filter(CreditScore.score >= 550, CreditScore.score < 650).count()
        poor = CreditScore.query.filter(CreditScore.score < 550).count()
        
        # Recent registrations (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_registrations = User.query.filter(User.created_at >= thirty_days_ago).count()
        
        return jsonify({
            'total_users': total_users,
            'total_scores': total_scores,
            'average_score': round(avg_score, 1),
            'score_distribution': {
                'excellent': excellent,
                'good': good,
                'fair': fair,
                'poor': poor
            },
            'recent_registrations': recent_registrations
        })
        
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve statistics: {str(e)}'}), 500

# Utility endpoints
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '2.0.0'
    })

@app.route('/api/init-demo', methods=['POST'])
def initialize_demo_data():
    """Initialize demo data"""
    try:
        from app import create_demo_data
        create_demo_data()
        return jsonify({'message': 'Demo data initialized successfully'})
    except Exception as e:
        return jsonify({'error': f'Failed to initialize demo data: {str(e)}'}), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({'error': 'Internal server error'}), 500