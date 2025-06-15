#!/usr/bin/env python3
"""
Simple Flask server to resolve webview connectivity issues
"""
from flask import Flask, send_file, jsonify
import os

app = Flask(__name__, static_folder='static', static_url_path='/static')

@app.route('/')
def home():
    return send_file('static/index.html')

@app.route('/institutions')
def institutions():
    return send_file('static/institutions.html')

@app.route('/dashboard')
def dashboard():
    return send_file('static/dashboard.html')

@app.route('/admin')
def admin():
    return send_file('static/admin.html')

@app.route('/consent-demo')
def consent_demo():
    return send_file('static/consent-demo.html')

@app.route('/health')
def health():
    return jsonify({"status": "ok", "service": "CrediQ"})

if __name__ == '__main__':
    print("Starting CrediQ Flask server on 0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)