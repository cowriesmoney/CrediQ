# CrediQ - Cameroon Credit Scoring Platform

## Overview

CrediQ is a comprehensive credit scoring platform specifically designed for Cameroon's financial landscape. The application provides personalized credit assessments using local financial data sources including mobile money transactions, utility payments, and traditional banking information. The platform serves both individual users seeking credit assessments and administrators managing the system.

## System Architecture

The application follows a modern full-stack architecture:

- **Frontend**: HTML/CSS/JavaScript with TailwindCSS for responsive design
- **Backend**: FastAPI (Python) providing RESTful APIs
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT-based with bcrypt password hashing
- **Deployment**: Replit-based with PostgreSQL module support

## Key Components

### Frontend Components
1. **User Interface**: Multiple HTML pages including animated scorecards, admin dashboards, and user registration
2. **Authentication System**: Complete login/register flow with session management
3. **Credit Assessment Interface**: Interactive forms for financial data input
4. **Admin Dashboard**: Comprehensive user and score management interface
5. **Progressive Web App**: Mobile-optimized with manifest.json and service worker

### Backend Components
1. **Authentication Module** (`auth.py`): JWT token management and password hashing
2. **Database Models** (`database.py`): User and CreditScore entities with relationships
3. **API Models** (`models.py`): Pydantic schemas for request/response validation
4. **Main Application** (`main.py`): Core FastAPI application with endpoints
5. **Enhanced Features**: ML credit modeling, mobile money integration, BEAC compliance

### Advanced Features
1. **ML Credit Model** (`ml_credit_model.py`): Machine learning-based scoring using local financial patterns
2. **Mobile Money Integration** (`mobile_money_api.py`): MTN and Orange Money API connections
3. **BEAC Compliance** (`beac_compliance.py`): Regulatory compliance for Central African banking
4. **Credit Mascot System** (`credit_mascot.py`): Gamified user experience with personality-driven guidance
5. **Enhanced Authentication** (`enhanced_auth.py`): Advanced user management with compliance features

## Data Flow

1. **User Registration**: Users create accounts with username, email, and password
2. **Authentication**: JWT tokens manage session state
3. **Credit Assessment**: Users input financial data through interactive forms
4. **Score Calculation**: Backend processes data using Cameroon-specific algorithms
5. **Data Storage**: Scores and user data stored in PostgreSQL with audit trails
6. **Admin Management**: Administrators monitor users and scores through dedicated dashboard

## External Dependencies

### Core Dependencies
- **FastAPI**: Web framework for API development
- **SQLAlchemy**: Database ORM for PostgreSQL integration
- **Pydantic**: Data validation and serialization
- **Passlib**: Password hashing with bcrypt
- **Python-JOSE**: JWT token handling
- **Psycopg2**: PostgreSQL adapter

### Frontend Dependencies
- **TailwindCSS**: CSS framework via CDN
- **Chart.js**: Data visualization for score displays
- **Font Awesome**: Icon library
- **Service Worker**: PWA functionality

### Machine Learning Dependencies
- **Scikit-learn**: ML algorithms for credit scoring
- **NumPy/Pandas**: Data processing
- **Joblib**: Model serialization

## Deployment Strategy

The application is configured for Replit deployment with:

1. **Multi-workflow Setup**: Three deployment configurations (main, enhanced, fixed versions)
2. **PostgreSQL Integration**: Database module with proper connection pooling
3. **Environment Configuration**: Secure secret management for JWT keys and database URLs
4. **Static File Serving**: Frontend assets served through FastAPI static file mounting
5. **Progressive Web App**: Mobile-first design with offline capabilities

The deployment supports both development and production environments with proper database URL configuration and connection pooling for PostgreSQL.

## Changelog

- June 14, 2025. Initial setup
- June 14, 2025. Complete application rebuild with modern FastAPI architecture, responsive UI, and mobile optimization

## Recent Changes

- **Mobile Responsiveness Enhancement**: Added comprehensive mobile menu system with hamburger navigation
- **Touch-Optimized UI**: Increased button sizes, improved touch targets, and enhanced form interactions for mobile devices
- **Responsive Authentication**: Created separate mobile and desktop authentication flows with proper state management
- **Mobile-First Design**: Optimized all components for mobile-first responsive design approach
- **Database Schema Updates**: Enhanced user table with additional profile fields for comprehensive user management
- **Authentication Flow Improvements**: Users now redirect to dashboard after sign-in instead of homepage
- **UI State Management**: Sign In/Sign Up buttons properly hidden after user authentication
- **Enhanced Form Options**: Added "I have no savings or business" option to credit assessment form
- **Calculate Score Button Fix**: Resolved functionality issues with comprehensive error handling and validation
- **Dashboard UI Enhancement**: Added modern New Assessment and Export Data buttons to dashboard header with professional styling
- **Database Error Resolution**: Fixed "Failed to load credit history" error by adding missing columns to credit_scores table
- **Duplicate Button Removal**: Removed redundant action buttons from bottom of dashboard for cleaner design
- **Independent Assessment Page**: Created dedicated /assessment page with comprehensive form sections and progress tracking
- **Navigation Updates**: Updated all assessment links to redirect to the new dedicated page instead of inline forms
- **Animated Milestone Badges**: Added interactive progress badges that unlock as users complete form sections
- **Financial Health Snapshot**: Real-time credit score estimation with interactive health indicators and animated background
- **Sparkline Trend Visualization**: Dynamic credit score trend chart using HTML5 Canvas with smooth animations
- **Enhanced Card-Based Form**: Converted assessment form to animated card stack with 3D hover effects and staggered animations
- **Real-Time Form Feedback**: Live updates to health metrics and progress tracking as users fill out the form
- **Step-by-Step Card Navigation**: Implemented single-card display with Previous/Next buttons and step indicators for guided form completion
- **Interactive Progress Tracking**: Step dots show current position with smooth transitions between form sections

## User Preferences

Preferred communication style: Simple, everyday language.
Mobile-ready: Application must be fully responsive and touch-friendly for mobile devices.