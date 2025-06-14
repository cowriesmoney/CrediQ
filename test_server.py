#!/usr/bin/env python3
"""
Simple test server to verify Replit connectivity
"""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI()

@app.get("/")
@app.head("/")
async def root():
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Test Server</title>
    </head>
    <body>
        <h1>Test Server Running</h1>
        <p>This is a simple test to verify connectivity.</p>
    </body>
    </html>
    """)

@app.get("/health")
@app.head("/health")
async def health():
    return {"status": "ok", "message": "Test server is running"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000, log_level="info")