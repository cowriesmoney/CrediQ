# CrediQ - Cameroon Credit Scoring Platform

## Overview

CrediQ is a comprehensive credit scoring platform specifically designed for the Cameroon financial market. The application provides credit assessment services using local financial data sources, mobile money integration, and regulatory compliance with BEAC (Bank of Central African States) requirements.

## System Architecture

### Backend Architecture
- **Framework**: FastAPI (primary) with Flask (legacy support)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT-based authentication with bcrypt password hashing
- **API Design**: RESTful API with comprehensive endpoint coverage

### Frontend Architecture
- **Framework**: Vanilla JavaScript with Tailwind CSS
- **Mobile-First**: Progressive Web App (PWA) with offline capabilities
- **Responsive Design**: Mobile-optimized interface with touch-friendly interactions
- **Service Worker**: Caching strategy for offline functionality

### Data Architecture
- **Primary Database**: PostgreSQL for production data
- **ORM**: SQLAlchemy for database operations
- **Migrations**: Flask-Migrate for database schema management
- **Connection Pooling**: Configured for high availability

## Key Components

### 1. User Management System
- **Registration/Login**: Secure user authentication with JWT tokens
- **User Profiles**: Personal information management with KYC compliance
- **Admin System**: Role-based access control for administrative functions

### 2. Credit Scoring Engine
- **Local Factors**: Cameroon-specific scoring parameters
- **Data Sources**: 
  - Mobile money transaction history (MTN, Orange Money)
  - Utility bill payments (ENEO, CAMWATER)
  - Traditional banking data
  - CRTV license payment history
- **Machine Learning**: Advanced ML models for credit assessment
- **Real-time Calculation**: Dynamic score computation with breakdown analysis

### 3. Mobile Money Integration
- **MTN Mobile Money API**: Transaction history and behavioral analysis
- **Orange Money API**: Payment pattern analysis
- **Transaction Categorization**: Automated classification of financial behaviors

### 4. Regulatory Compliance (BEAC)
- **Data Privacy**: Consent management and data retention policies
- **KYC Compliance**: Identity verification levels (Basic, Intermediate, Full)
- **Audit Trails**: Comprehensive logging for regulatory requirements
- **Data Encryption**: Secure handling of sensitive financial information

### 5. Interactive Mascot System
- **Personality-Based Guidance**: Animated characters providing financial advice
- **Dynamic Interactions**: Context-aware responses based on user credit status
- **Educational Content**: Financial literacy through gamified experiences

### 6. Credit Growth Simulator
- **Scenario Planning**: What-if analysis for credit improvement
- **Timeline Projections**: Predicted score changes over time
- **Action Recommendations**: Personalized improvement strategies

## Data Flow

### 1. User Registration Flow
1. User provides basic information (username, email, password)
2. System validates and hashes password using bcrypt
3. User record created in PostgreSQL database
4. JWT token generated for authentication
5. User settings initialized with default preferences

### 2. Credit Assessment Flow
1. User submits financial data through web interface
2. Data validation against Cameroon-specific parameters
3. ML model processes input with weighted scoring algorithm
4. Mobile money APIs queried for transaction history (if available)
5. Score calculated with breakdown and recommendations
6. Results stored in database with timestamp
7. Formatted response sent to frontend for display

### 3. Admin Management Flow
1. Admin authentication with elevated permissions
2. Access to user management dashboard
3. Ability to view, modify, or delete user accounts
4. Audit log generation for all administrative actions
5. Real-time statistics and reporting capabilities

## External Dependencies

### Required Services
- **PostgreSQL Database**: Primary data storage
- **MTN Mobile Money API**: Transaction data access
- **Orange Money API**: Payment history integration
- **BEAC Regulatory APIs**: Compliance verification

### Third-Party Libraries
- **FastAPI**: Modern web framework for API development
- **SQLAlchemy**: Python SQL toolkit and ORM
- **Pydantic**: Data validation using Python type annotations
- **Passlib**: Password hashing library
- **PyJWT**: JSON Web Token implementation
- **Scikit-learn**: Machine learning algorithms
- **Pandas/NumPy**: Data processing and analysis
- **Aiohttp**: Asynchronous HTTP client/server

### Frontend Dependencies
- **Tailwind CSS**: Utility-first CSS framework
- **Chart.js**: Interactive data visualization
- **Font Awesome**: Icon library
- **Service Worker**: PWA functionality

## Deployment Strategy

### Production Environment
- **Platform**: Replit with PostgreSQL addon
- **Configuration**: Environment variables for sensitive data
- **Scaling**: Horizontal scaling through load balancing
- **Monitoring**: Application performance monitoring

### Database Strategy
- **Primary**: PostgreSQL with connection pooling
- **Backup**: Automated daily backups
- **Performance**: Indexed queries for optimal performance
- **Security**: Encrypted connections and data at rest

### Security Measures
- **Authentication**: JWT tokens with expiration
- **Authorization**: Role-based access control
- **Data Protection**: Encrypted sensitive information
- **API Security**: Rate limiting and input validation
- **HTTPS**: SSL/TLS encryption for all communications

## Changelog

- June 14, 2025. Initial setup

## User Preferences

Preferred communication style: Simple, everyday language.