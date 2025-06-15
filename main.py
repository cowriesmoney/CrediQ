#!/usr/bin/env python3
"""
CrediQ - Simplified Main Entry Point
Ensures proper external connectivity for Replit deployment
"""

import os
import uvicorn
from app import app

if __name__ == "__main__":
    # Replit requires specific configuration for external access
    port = int(os.getenv("PORT", 5000))
    host = "0.0.0.0"
    
    print(f"Starting CrediQ server on {host}:{port}")
    print("Server configured for external access")
    
    # Run with optimized settings for Replit
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info",
        access_log=True,
        reload=False,
        workers=1
    )