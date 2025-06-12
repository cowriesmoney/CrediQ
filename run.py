#!/usr/bin/env python3
"""
CrediQ - Main application runner
Rebuilt with proper Flask structure and database schema
"""

from app import app
import routes  # Import routes to register them

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)