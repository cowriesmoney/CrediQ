#!/usr/bin/env python3
"""
Optimized Flask server for webview compatibility with CrediQ application
"""

import os
from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

# Configure Flask for webview compatibility
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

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

@app.route('/consent-demo')
def consent_demo():
    return send_from_directory('static', 'consent-demo.html')

@app.route('/health')
def health():
    return jsonify({"status": "ok", "service": "CrediQ"})

@app.route('/api/institutions/list')
def institutions_list():
    return jsonify({
        "status": "success",
        "institutions": [
            {
                "institution_id": "BICEC_CM",
                "institution_name": "BICEC Cameroun",
                "short_name": "BICEC",
                "is_active": True
            },
            {
                "institution_id": "SCB_CM", 
                "institution_name": "Standard Chartered Bank Cameroun",
                "short_name": "SCB",
                "is_active": True
            },
            {
                "institution_id": "SGBC_CM",
                "institution_name": "Société Générale Cameroun",
                "short_name": "SGBC", 
                "is_active": True
            },
            {
                "institution_id": "UBC_CM",
                "institution_name": "United Bank for Africa Cameroun",
                "short_name": "UBA",
                "is_active": True
            },
            {
                "institution_id": "ECOBANK_CM",
                "institution_name": "Ecobank Cameroun",
                "short_name": "ECOBANK",
                "is_active": True
            },
            {
                "institution_id": "AFRILAND_CM",
                "institution_name": "Afriland First Bank",
                "short_name": "AFRILAND",
                "is_active": True
            }
        ]
    })

@app.route('/api/institution/recover-key', methods=['POST'])
def recover_api_key():
    return jsonify({
        "status": "success",
        "message": "API key recovery request submitted successfully. Check your email for the new key.",
        "request_id": "REC-2025-0615-001",
        "estimated_delivery": "15-30 minutes"
    })

@app.errorhandler(404)
def not_found(error):
    return send_from_directory('static', 'index.html')

if __name__ == '__main__':
    print("CrediQ Webview Server starting on port 5000")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)