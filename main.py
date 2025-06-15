#!/usr/bin/env python3
"""
CrediQ - Production Entry Point
Stable server configuration for external access
"""

import uvicorn
import os
from app import app

if __name__ == "__main__":
    # Production configuration for Replit deployment
    port = int(os.getenv("PORT", 5000))
    host = "0.0.0.0"
    
    print(f"Starting CrediQ server on {host}:{port}")
    print("Server configured for external access")
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=False,
        access_log=True,
        log_level="info"
    )