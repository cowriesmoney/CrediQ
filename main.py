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
    
    # Optimized uvicorn configuration for deployment
    config = uvicorn.Config(
        "app:app",
        host=host,
        port=port,
        log_level="warning",    # Balanced logging
        access_log=False,       # No access logs for performance
        server_header=False,    # No server header
        date_header=False,      # No date header
        reload=False,           # No auto-reload in production
        workers=1,              # Single worker for consistency
        loop="asyncio",         # Async loop
        timeout_keep_alive=30,  # Keep connections alive
        timeout_graceful_shutdown=10  # Graceful shutdown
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