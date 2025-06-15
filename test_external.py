#!/usr/bin/env python3
"""
Simple test server to verify external connectivity
"""
import os
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="CrediQ Test Server")

# CORS for external access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head><title>CrediQ Test</title></head>
    <body>
        <h1>CrediQ Server Running</h1>
        <p>External connectivity test successful</p>
        <p>Server is accessible from outside</p>
    </body>
    </html>
    """)

@app.get("/health")
async def health():
    return {"status": "ok", "message": "Server is running and accessible"}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")