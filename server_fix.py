"""
Streamlined server configuration to fix webview connectivity issues
"""
import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Create FastAPI app with minimal configuration
app = FastAPI(
    title="CrediQ",
    description="Credit Scoring Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS with permissive settings for webview
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Basic routes
@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.get("/institutions")
async def institutions():
    return FileResponse("static/institutions.html")

@app.get("/dashboard")
async def dashboard():
    return FileResponse("static/dashboard.html")

@app.get("/admin")
async def admin():
    return FileResponse("static/admin.html")

@app.get("/consent-demo")
async def consent_demo():
    return FileResponse("static/consent-demo.html")

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "CrediQ"}

# Add HEAD method support for all routes
@app.head("/")
@app.head("/institutions")
@app.head("/dashboard")
@app.head("/admin")
@app.head("/consent-demo")
@app.head("/health")
async def head_handler():
    return {}

if __name__ == "__main__":
    print("Starting CrediQ server fix...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=5000,
        log_level="info",
        access_log=True,
        reload=False
    )