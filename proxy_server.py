#!/usr/bin/env python3
"""
Direct proxy server to resolve webview connectivity issues
"""
import os
import asyncio
from http.server import HTTPServer, SimpleHTTPRequestHandler
import socketserver
from urllib.parse import urlparse
import threading
import time

class ProxyHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory="static", **kwargs)
    
    def do_GET(self):
        if self.path == '/':
            self.path = '/index.html'
        elif self.path == '/institutions':
            self.path = '/institutions.html'
        elif self.path == '/dashboard':
            self.path = '/dashboard.html'
        elif self.path == '/admin':
            self.path = '/admin.html'
        elif self.path == '/consent-demo':
            self.path = '/consent-demo.html'
        elif self.path.startswith('/static/'):
            # Handle static files directly
            self.path = self.path[8:]  # Remove '/static/' prefix
        elif self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"status":"ok","service":"CrediQ"}')
            return
        
        return super().do_GET()
    
    def do_HEAD(self):
        return self.do_GET()
    
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, HEAD, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

def run_proxy_server():
    port = 5000
    handler = ProxyHandler
    
    # Allow port reuse to avoid "Address already in use" errors
    class ReusePortTCPServer(socketserver.TCPServer):
        allow_reuse_address = True
        allow_reuse_port = True
    
    with ReusePortTCPServer(("0.0.0.0", port), handler) as httpd:
        print(f"Proxy server running on 0.0.0.0:{port}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("Shutting down proxy server")
            httpd.shutdown()

if __name__ == "__main__":
    run_proxy_server()