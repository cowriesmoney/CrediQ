#!/usr/bin/env python3
"""
Production deployment entry point for CrediQ
Optimized for immediate port binding and fast startup
"""

import os
import sys
import asyncio
import uvicorn

def main():
    """Optimized entry point for deployment"""
    # Force immediate port binding
    port = int(os.getenv("PORT", 5000))
    host = "0.0.0.0"
    
    # Minimal uvicorn configuration for fastest startup
    config = uvicorn.Config(
        "app:app",
        host=host,
        port=port,
        log_level="error",      # Minimal logging
        access_log=False,       # No access logs
        server_header=False,    # No server header
        date_header=False,      # No date header
        reload=False,           # No auto-reload
        workers=1,              # Single worker
        loop="asyncio"          # Async loop
    )
    
    # Start server immediately
    server = uvicorn.Server(config)
    
    # Run with immediate binding
    try:
        asyncio.run(server.serve())
    except KeyboardInterrupt:
        sys.exit(0)

if __name__ == "__main__":
    main()