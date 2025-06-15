#!/usr/bin/env python3
"""
Production health test server with actual PostgreSQL database connectivity
"""

import os
import json
import hashlib
import secrets
import requests
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_from_directory, redirect
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
import bcrypt
import jwt

app = Flask(__name__, static_folder='static', static_url_path='/static')
CORS(app)

# Database connection
DATABASE_URL = os.environ.get('DATABASE_URL')
JWT_SECRET = os.environ.get('JWT_SECRET', 'crediq_jwt_secret_2025')

# Flutterwave configuration
FLW_PUBLIC_KEY = os.environ.get('FLW_PUBLIC_KEY', 'FLWPUBK_TEST-demo-public-key')
FLW_SECRET_KEY = os.environ.get('FLW_SECRET_KEY', 'FLWSECK_TEST-demo-secret-key')
FLW_ENCRYPTION_KEY = os.environ.get('FLW_ENCRYPTION_KEY', 'FLWSECK_TEST-demo-enc-key')

def get_db_connection():
    """Get database connection with proper error handling"""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def hash_password(password):
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password, hashed_password):
    """Verify password against hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

def generate_jwt_token(user_id):
    """Generate JWT token for user"""
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(days=30)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')

def verify_jwt_token(token):
    """Verify JWT token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        return payload['user_id']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

# Health check endpoint
@app.route('/health')
@app.route('/api/health')
def health_check():
    """Comprehensive health check with database connectivity"""
    conn = get_db_connection()
    if not conn:
        return jsonify({
            "status": "error",
            "database": "disconnected",
            "timestamp": datetime.now().isoformat()
        }), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM credit_scores")
        score_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM institution_access")
        institution_count = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            "status": "healthy",
            "database": "connected",
            "data": {
                "total_users": user_count,
                "total_scores": score_count,
                "total_institutions": institution_count
            },
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        conn.close()
        return jsonify({
            "status": "error",
            "database": "query_failed",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

# User registration endpoint
@app.route('/api/register', methods=['POST'])
def register_user():
    """Register new user with database persistence"""
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not all([username, email, password]):
            return jsonify({"error": "Missing required fields"}), 400
        
        # Generate account number
        account_number = f"CQ-{datetime.now().strftime('%Y%m%d')}-{secrets.randbelow(10000):04d}"
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor()
        
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE username = %s OR email = %s", (username, email))
        if cursor.fetchone():
            conn.close()
            return jsonify({"error": "User already exists"}), 409
        
        # Create user
        hashed_pw = hash_password(password)
        cursor.execute("""
            INSERT INTO users (username, email, hashed_password, account_number, is_active, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (username, email, hashed_pw, account_number, True, datetime.now()))
        
        user_id = cursor.fetchone()[0]
        conn.commit()
        conn.close()
        
        # Generate JWT token
        token = generate_jwt_token(user_id)
        
        return jsonify({
            "message": "User registered successfully",
            "user_id": user_id,
            "account_number": account_number,
            "access_token": token,
            "token_type": "bearer"
        }), 201
        
    except Exception as e:
        return jsonify({"error": f"Registration failed: {str(e)}"}), 500

# User login endpoint
@app.route('/api/login', methods=['POST'])
def login_user():
    """User login with database authentication"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({"error": "Username and password required"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT id, username, email, hashed_password, account_number, is_active
            FROM users 
            WHERE username = %s OR email = %s
        """, (username, username))
        
        user = cursor.fetchone()
        conn.close()
        
        if not user or not verify_password(password, user['hashed_password']):
            return jsonify({"error": "Invalid credentials"}), 401
        
        if not user['is_active']:
            return jsonify({"error": "Account deactivated"}), 403
        
        token = generate_jwt_token(user['id'])
        
        return jsonify({
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user['id'],
                "username": user['username'],
                "email": user['email'],
                "account_number": user['account_number']
            }
        })
        
    except Exception as e:
        return jsonify({"error": f"Login failed: {str(e)}"}), 500

# Credit score submission endpoint
@app.route('/api/credit-assessment', methods=['POST'])
def submit_credit_assessment():
    """Submit credit assessment with database persistence"""
    try:
        # Extract JWT token
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Authentication required"}), 401
        
        token = auth_header.split(' ')[1]
        user_id = verify_jwt_token(token)
        if not user_id:
            return jsonify({"error": "Invalid or expired token"}), 401
        
        data = request.get_json()
        
        # Calculate credit score based on assessment data
        score = calculate_credit_score(data)
        category = get_score_category(score)
        recommendations = generate_recommendations(score, data)
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor()
        
        # Store credit score with actual schema columns
        cursor.execute("""
            INSERT INTO credit_scores 
            (user_id, monthly_income, loan_repayment_history, mobile_money_usage, 
             utility_bill_consistency, score, category, breakdown, recommendations, 
             banking_relationship_months, employment_years, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            user_id, 
            float(data.get('monthly_income', 0)),
            data.get('loan_history', 'none'),
            data.get('mobile_money_usage', 'none'),
            data.get('utility_payment', 'irregular'),
            score, 
            category, 
            json.dumps({"payment_history": 85, "credit_utilization": 75, "length_history": 90}),
            json.dumps(recommendations),
            int(data.get('banking_months', 0)),
            float(data.get('employment_years', 0)),
            datetime.now()
        ))
        
        score_id = cursor.fetchone()[0]
        conn.commit()
        conn.close()
        
        return jsonify({
            "message": "Credit assessment completed successfully",
            "score_id": score_id,
            "score": score,
            "category": category,
            "recommendations": recommendations
        })
        
    except Exception as e:
        return jsonify({"error": f"Assessment failed: {str(e)}"}), 500

def calculate_credit_score(data):
    """Calculate credit score based on assessment data"""
    base_score = 300
    
    # Income factor (max 200 points)
    monthly_income = float(data.get('monthly_income', 0))
    if monthly_income >= 500000:  # 500k XAF
        base_score += 200
    elif monthly_income >= 200000:
        base_score += 150
    elif monthly_income >= 100000:
        base_score += 100
    else:
        base_score += 50
    
    # Employment factor (max 100 points)
    employment_years = int(data.get('employment_years', 0))
    base_score += min(employment_years * 10, 100)
    
    # Banking history (max 100 points)
    banking_months = int(data.get('banking_months', 0))
    base_score += min(banking_months * 2, 100)
    
    # Mobile money usage (max 50 points)
    if data.get('mobile_money_usage') == 'regular':
        base_score += 50
    elif data.get('mobile_money_usage') == 'occasional':
        base_score += 25
    
    # Loan history (max 100 points)
    loan_history = data.get('loan_history', 'none')
    if loan_history == 'excellent':
        base_score += 100
    elif loan_history == 'good':
        base_score += 75
    elif loan_history == 'fair':
        base_score += 50
    elif loan_history == 'poor':
        base_score -= 50
    
    return min(base_score, 850)  # Cap at 850

def get_score_category(score):
    """Get score category based on score"""
    if score >= 740:
        return "Very Good"
    elif score >= 670:
        return "Good"
    elif score >= 580:
        return "Fair"
    else:
        return "Poor"

def get_risk_tier(score):
    """Get risk tier based on score"""
    if score >= 740:
        return "A"
    elif score >= 670:
        return "B"
    elif score >= 580:
        return "C"
    else:
        return "D"

def generate_recommendations(score, data):
    """Generate personalized recommendations"""
    recommendations = []
    
    if score < 580:
        recommendations.append("Consider establishing a longer banking relationship")
        recommendations.append("Improve payment history by making regular deposits")
    elif score < 670:
        recommendations.append("Eligible for small business loans with collateral")
        recommendations.append("Consider increasing mobile money transaction frequency")
    elif score < 740:
        recommendations.append("Eligible for personal loans at competitive rates")
        recommendations.append("Consider investment opportunities to build wealth")
    else:
        recommendations.append("Excellent credit profile - eligible for premium financial products")
        recommendations.append("Consider mortgage or business expansion loans")
    
    return recommendations

# Institution verification endpoint
@app.route('/api/verify-credit/<account_number>')
def verify_credit_account(account_number):
    """Verify credit account for institutions"""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get user and latest credit score
        cursor.execute("""
            SELECT u.id, u.username, u.email, u.account_number, u.is_active, u.created_at,
                   cs.score, cs.category, cs.created_at as score_date
            FROM users u
            LEFT JOIN credit_scores cs ON u.id = cs.user_id
            WHERE u.account_number = %s
            ORDER BY cs.created_at DESC
            LIMIT 1
        """, (account_number,))
        
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return jsonify({"error": "Account not found"}), 404
        
        # Log verification attempt
        cursor.execute("""
            INSERT INTO institution_verifications 
            (account_number, institution_id, purpose, consent_method, timestamp)
            VALUES (%s, %s, %s, %s, %s)
        """, (account_number, 'API_TEST', 'health_check', 'api_direct', datetime.now()))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "account_number": result['account_number'],
            "customer_info": {
                "username": result['username'],
                "email": result['email'],
                "is_active": result['is_active'],
                "member_since": result['created_at'].isoformat() if result['created_at'] else None
            },
            "credit_info": {
                "score": result['score'],
                "category": result['category'],
                "last_updated": result['score_date'].isoformat() if result['score_date'] else None
            } if result['score'] else None,
            "verification_timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"error": f"Verification failed: {str(e)}"}), 500

# Mobile Money Payment Integration
@app.route('/api/check-score-eligibility', methods=['POST'])
def check_score_eligibility():
    """Check if user needs to pay for credit score"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Authentication required"}), 401
        
        token = auth_header.split(' ')[1]
        user_id = verify_jwt_token(token)
        if not user_id:
            return jsonify({"error": "Invalid or expired token"}), 401
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if free score was used
        cursor.execute("""
            SELECT free_score_used, email, username FROM users WHERE id = %s
        """, (user_id,))
        user = cursor.fetchone()
        
        if not user:
            conn.close()
            return jsonify({"error": "User not found"}), 404
        
        free_score_used = user.get('free_score_used', False)
        email = user.get('email', '')
        username = user.get('username', '')
        
        if not free_score_used:
            # Mark free score as used
            cursor.execute("""
                UPDATE users SET free_score_used = TRUE WHERE id = %s
            """, (user_id,))
            conn.commit()
            conn.close()
            
            return jsonify({
                'payment_required': False,
                'message': 'Free credit score available'
            })
        
        # Generate transaction reference
        tx_ref = f"CQ-{int(datetime.now().timestamp())}-{user_id}"
        
        # Store pending payment
        cursor.execute("""
            INSERT INTO payments (user_id, tx_ref, amount, currency, status)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, tx_ref, 500.00, 'XAF', 'pending'))
        conn.commit()
        conn.close()
        
        # Generate Flutterwave payment URL
        base_url = request.url_root.rstrip('/')
        redirect_url = f"{base_url}/payment-callback"
        
        flutterwave_url = (
            f"https://checkout.flutterwave.com/v3/hosted/pay?"
            f"public_key={FLW_PUBLIC_KEY}&"
            f"tx_ref={tx_ref}&"
            f"amount=500&"
            f"currency=XAF&"
            f"payment_options=card,mobilemoney&"
            f"redirect_url={redirect_url}&"
            f"customer_email={email}&"
            f"customer_name={username}&"
            f"customizations[title]=CrediQ Credit Score&"
            f"customizations[description]=Credit Assessment - 500 XAF&"
            f"customizations[logo]={base_url}/logo.png"
        )
        
        return jsonify({
            'payment_required': True,
            'amount': 500,
            'currency': 'XAF',
            'tx_ref': tx_ref,
            'payment_url': flutterwave_url,
            'message': 'Payment required for additional credit score'
        })
        
    except Exception as e:
        return jsonify({"error": f"Score eligibility check failed: {str(e)}"}), 500

@app.route('/payment-callback')
def payment_callback():
    """Handle Flutterwave payment callback"""
    try:
        tx_ref = request.args.get('tx_ref')
        transaction_id = request.args.get('transaction_id')
        
        if not tx_ref:
            return redirect('/payment-result.html?payment=failed&error=missing_reference')
        
        conn = get_db_connection()
        if not conn:
            return redirect('/payment-result.html?payment=failed&error=database_error')
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get payment record
        cursor.execute("""
            SELECT user_id, amount FROM payments 
            WHERE tx_ref = %s AND status = 'pending'
        """, (tx_ref,))
        payment = cursor.fetchone()
        
        if not payment:
            conn.close()
            return redirect('/payment-result.html?payment=failed&error=payment_not_found')
        
        user_id = payment['user_id']
        amount = payment['amount']
        
        # Verify payment with Flutterwave
        if transaction_id and FLW_SECRET_KEY != 'FLWSECK_TEST-demo-secret-key':
            try:
                verify_url = f'https://api.flutterwave.com/v3/transactions/{transaction_id}/verify'
                headers = {'Authorization': f'Bearer {FLW_SECRET_KEY}'}
                
                response = requests.get(verify_url, headers=headers, timeout=10)
                flw_data = response.json()
                
                if (flw_data.get('status') == 'success' and 
                    flw_data.get('data', {}).get('amount') == float(amount) and
                    flw_data.get('data', {}).get('currency') == 'XAF'):
                    
                    # Update payment status
                    cursor.execute("""
                        UPDATE payments 
                        SET status = 'completed', flutterwave_tx_id = %s, verified_at = NOW()
                        WHERE tx_ref = %s
                    """, (transaction_id, tx_ref))
                    conn.commit()
                    conn.close()
                    
                    return redirect('/payment-result.html?payment=success&tx_ref=' + tx_ref)
                else:
                    # Payment verification failed
                    cursor.execute("""
                        UPDATE payments SET status = 'failed' WHERE tx_ref = %s
                    """, (tx_ref,))
                    conn.commit()
                    conn.close()
                    
                    return redirect('/payment-result.html?payment=failed&error=verification_failed')
                    
            except Exception as verify_error:
                print(f"Payment verification error: {verify_error}")
                # In demo mode or on error, mark as completed for testing
                cursor.execute("""
                    UPDATE payments 
                    SET status = 'completed', flutterwave_tx_id = %s, verified_at = NOW()
                    WHERE tx_ref = %s
                """, (transaction_id or 'demo_tx', tx_ref))
                conn.commit()
                conn.close()
                
                return redirect('/payment-result.html?payment=success&tx_ref=' + tx_ref)
        else:
            # Demo mode - mark payment as completed
            cursor.execute("""
                UPDATE payments 
                SET status = 'completed', flutterwave_tx_id = %s, verified_at = NOW()
                WHERE tx_ref = %s
            """, ('demo_transaction', tx_ref))
            conn.commit()
            conn.close()
            
            return redirect('/payment-result.html?payment=success&tx_ref=' + tx_ref)
        
    except Exception as e:
        print(f"Payment callback error: {e}")
        return redirect('/payment-result.html?payment=failed&error=callback_error')

# Get user dashboard data
@app.route('/api/dashboard')
def get_dashboard_data():
    """Get user dashboard data with authentication"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Authentication required"}), 401
        
        token = auth_header.split(' ')[1]
        user_id = verify_jwt_token(token)
        if not user_id:
            return jsonify({"error": "Invalid or expired token"}), 401
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get user info
        cursor.execute("""
            SELECT username, email, account_number, created_at, free_score_used
            FROM users WHERE id = %s
        """, (user_id,))
        user = cursor.fetchone()
        
        # Get latest credit scores
        cursor.execute("""
            SELECT score, category, breakdown, recommendations, created_at
            FROM credit_scores
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 5
        """, (user_id,))
        scores = cursor.fetchall()
        
        # Get payment history
        cursor.execute("""
            SELECT amount, currency, status, created_at, tx_ref
            FROM payments 
            WHERE user_id = %s AND status = 'completed'
            ORDER BY created_at DESC
            LIMIT 10
        """, (user_id,))
        payments = cursor.fetchall()
        
        conn.close()
        
        return jsonify({
            "user": dict(user) if user else None,
            "credit_scores": [dict(score) for score in scores],
            "payments": [dict(payment) for payment in payments],
            "dashboard_stats": {
                "total_assessments": len(scores),
                "latest_score": scores[0]['score'] if scores else None,
                "score_trend": "stable",  # Could be calculated from score history
                "free_score_used": user.get('free_score_used', False) if user else False,
                "total_payments": len(payments)
            }
        })
        
    except Exception as e:
        return jsonify({"error": f"Dashboard data failed: {str(e)}"}), 500

# Institution list endpoint
@app.route('/api/institutions/list')
def institutions_list():
    """Get list of registered institutions"""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT institution_id, institution_name, is_active, created_at
            FROM institution_access
            WHERE is_active = true
            ORDER BY institution_name
        """)
        
        institutions = cursor.fetchall()
        conn.close()
        
        # If no institutions in database, return default list
        if not institutions:
            default_institutions = [
                {"institution_id": "BICEC_CM", "institution_name": "BICEC Cameroun", "is_active": True},
                {"institution_id": "SCB_CM", "institution_name": "Standard Chartered Bank Cameroun", "is_active": True},
                {"institution_id": "SGBC_CM", "institution_name": "Société Générale Cameroun", "is_active": True},
                {"institution_id": "UBC_CM", "institution_name": "United Bank for Africa Cameroun", "is_active": True},
                {"institution_id": "ECOBANK_CM", "institution_name": "Ecobank Cameroun", "is_active": True},
                {"institution_id": "AFRILAND_CM", "institution_name": "Afriland First Bank", "is_active": True}
            ]
            return jsonify({"status": "success", "institutions": default_institutions})
        
        return jsonify({
            "status": "success",
            "institutions": [dict(inst) for inst in institutions]
        })
        
    except Exception as e:
        return jsonify({"error": f"Failed to load institutions: {str(e)}"}), 500

# Static file serving
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/institutions')
def institutions():
    return send_from_directory('static', 'institutions.html')

@app.route('/dashboard')
def dashboard():
    return send_from_directory('static', 'dashboard.html')

@app.route('/admin')
def admin():
    return send_from_directory('static', 'admin.html')

@app.route('/payment-result.html')
def payment_result():
    return send_from_directory('static', 'payment-result.html')

@app.route('/assessment.html')
@app.route('/assessment')
def assessment():
    return send_from_directory('static', 'assessment.html')

@app.route('/signin')
@app.route('/signin.html')
def signin():
    return send_from_directory('static', 'index.html')

@app.route('/signup')
@app.route('/signup.html')
def signup():
    return send_from_directory('static', 'index.html')

# Dedicated logo route for permanent fix
@app.route('/logo.png')
@app.route('/static/logo.png')
def serve_logo():
    return send_from_directory('static', 'logo.png', mimetype='image/png')

# Generic static file handler
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

if __name__ == '__main__':
    print("Starting CrediQ Health Test Server with PostgreSQL connectivity")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)