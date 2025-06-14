#!/usr/bin/env python3
"""
Replit-optimized server for CrediQ
"""
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler
import socketserver
from urllib.parse import urlparse
import mimetypes

class ReplitHTTPRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory="static", **kwargs)
    
    def do_GET(self):
        # Handle root path
        if self.path == '/':
            self.path = '/index.html'
        elif self.path in ['/signin', '/signup', '/dashboard', '/assessment']:
            self.path = f'{self.path}.html'
        
        # Set proper CORS headers
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        
        # Handle file serving
        try:
            with open(f"static{self.path}", 'rb') as f:
                content = f.read()
                
            # Set content type
            content_type = mimetypes.guess_type(self.path)[0] or 'text/html'
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            
            self.wfile.write(content)
        except FileNotFoundError:
            # Fallback to basic HTML
            content = b"<h1>CrediQ Server Running</h1><p>File not found</p>"
            self.send_header('Content-Type', 'text/html')
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
    
    def do_HEAD(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Type', 'text/html')
        self.end_headers()

if __name__ == "__main__":
    PORT = 5000
    Handler = ReplitHTTPRequestHandler
    
    with socketserver.TCPServer(("0.0.0.0", PORT), Handler) as httpd:
        print(f"Server running at http://0.0.0.0:{PORT}")
        httpd.serve_forever()