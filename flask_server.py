#!/usr/bin/env python3
"""
Flask-based server for CrediQ application with proper webview compatibility
"""

import os
import sys
import json
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify, send_from_directory
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Template for serving static HTML files
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>CrediQ</title>
</head>
<body>
    {{ content|safe }}
</body>
</html>
"""

def load_html_file(filename):
    """Load HTML file from static directory"""
    try:
        with open(f'static/{filename}', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return f"<h1>Page Not Found</h1><p>Could not find {filename}</p>"

@app.route('/')
def index():
    """Serve the main index page"""
    content = load_html_file('index.html')
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/institutions')
def institutions():
    """Serve the institutions page"""
    content = load_html_file('institutions.html')
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard')
def dashboard():
    """Serve the dashboard page"""
    content = load_html_file('dashboard.html')
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/admin')
def admin():
    """Serve the admin page"""
    content = load_html_file('admin.html')
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/consent-demo')
def consent_demo():
    """Serve the consent demo page"""
    content = load_html_file('consent-demo.html')
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files"""
    return send_from_directory('static', filename)

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "ok",
        "service": "CrediQ",
        "timestamp": datetime.now().isoformat()
    })

# API endpoints that return demo data for testing
@app.route('/api/login', methods=['POST'])
def api_login():
    """Demo login endpoint"""
    return jsonify({
        "access_token": "demo_token_123",
        "token_type": "bearer",
        "message": "Demo login successful"
    })

@app.route('/api/register', methods=['POST'])
def api_register():
    """Demo registration endpoint"""
    return jsonify({
        "message": "Demo registration successful",
        "user_id": "demo_user_123"
    })

@app.route('/api/verify-credit/<account_number>')
def verify_credit(account_number):
    """Demo credit verification endpoint"""
    return jsonify({
        "account_number": account_number,
        "credit_score": 675,
        "risk_tier": "B",
        "status": "active"
    })

@app.route('/api/admin/institutions')
def admin_institutions():
    """Demo admin institutions endpoint"""
    return jsonify({
        "institutions": [
            {
                "id": "BICEC_2025",
                "name": "BICEC Cameroun",
                "api_key": "CREDIQ_BICEC_2025",
                "status": "active"
            }
        ]
    })

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({"error": "Not found"}), 404

@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors"""
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    print("Starting CrediQ Flask Server on port 5000")
    app.run(host='0.0.0.0', port=5000, debug=False)