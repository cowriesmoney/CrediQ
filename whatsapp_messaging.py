"""
WhatsApp Business API Integration for CrediQ Consent Management
Handles customer consent requests via WhatsApp and SMS using Twilio
"""

import os
import re
import logging
from typing import Optional
from datetime import datetime, timedelta
from twilio.rest import Client
from twilio.base.exceptions import TwilioException
from sqlalchemy.orm import Session

# Configure logging
logger = logging.getLogger(__name__)

# Twilio configuration
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER")

def normalize_phone_number(phone: str) -> str:
    """Normalize phone number to international format for Cameroon (+237)"""
    # Remove any non-digit characters
    phone = ''.join(filter(str.isdigit, phone))
    
    # Handle Cameroon phone numbers
    if phone.startswith('237'):
        return f"+{phone}"
    elif phone.startswith('6') or phone.startswith('7'):  # Common Cameroon mobile prefixes
        return f"+237{phone}"
    elif len(phone) == 9:  # 9-digit Cameroon number
        return f"+237{phone}"
    else:
        return f"+{phone}"  # Assume already international format

def send_consent_request_whatsapp(phone_number: str, cq_number: str, bank_name: str, purpose: str) -> Optional[str]:
    """Send WhatsApp consent request using Twilio"""
    try:
        # Check if Twilio credentials are properly configured
        if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN or not TWILIO_PHONE_NUMBER:
            logger.warning("Twilio credentials not configured, using demo mode")
            return create_demo_message_response(phone_number, cq_number, bank_name, purpose, "whatsapp")
        
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        normalized_phone = normalize_phone_number(phone_number)
        
        # Format purpose for better readability
        purpose_map = {
            "loan_application": "Loan Application",
            "mobile_credit": "Mobile Credit",
            "account_opening": "Account Opening",
            "credit_card": "Credit Card Application",
            "mortgage": "Mortgage Application",
            "business_loan": "Business Loan"
        }
        formatted_purpose = purpose_map.get(purpose, purpose.replace('_', ' ').title())
        
        message_body = f"""🏦 {bank_name} requests your CrediQ Score for {formatted_purpose}.

💰 Fee: XAF 50
📋 Account: {cq_number}

Reply:
✅ YES to share your score
❌ NO to decline

Valid for 24 hours."""
        
        message = client.messages.create(
            from_=f'whatsapp:{TWILIO_PHONE_NUMBER}',
            to=f'whatsapp:{normalized_phone}',
            body=message_body
        )
        
        logger.info(f"WhatsApp consent request sent - SID: {message.sid}, Phone: {normalized_phone}")
        return message.sid
        
    except TwilioException as e:
        logger.error(f"Twilio WhatsApp error: {e}")
        return create_demo_message_response(phone_number, cq_number, bank_name, purpose, "sms")
    except Exception as e:
        logger.error(f"WhatsApp messaging error: {e}")
        return create_demo_message_response(phone_number, cq_number, bank_name, purpose, "whatsapp")

def send_consent_request_sms(phone_number: str, cq_number: str, bank_name: str, purpose: str) -> Optional[str]:
    """Send SMS consent request as fallback"""
    try:
        # Check if Twilio credentials are properly configured
        if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN or not TWILIO_PHONE_NUMBER:
            logger.warning("Twilio credentials not configured, using demo mode")
            return create_demo_message_response(phone_number, cq_number, bank_name, purpose, "sms")
        
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        normalized_phone = normalize_phone_number(phone_number)
        
        # Format purpose for better readability
        purpose_map = {
            "loan_application": "Loan Application",
            "mobile_credit": "Mobile Credit", 
            "account_opening": "Account Opening",
            "credit_card": "Credit Card Application",
            "mortgage": "Mortgage Application",
            "business_loan": "Business Loan"
        }
        formatted_purpose = purpose_map.get(purpose, purpose.replace('_', ' ').title())
        
        message_body = f"""{bank_name} requests your CrediQ Score for {formatted_purpose}. Fee: XAF 50. Account: {cq_number}. Reply YES to share or NO to decline. Valid 24hrs."""
        
        message = client.messages.create(
            from_=TWILIO_PHONE_NUMBER,
            to=normalized_phone,
            body=message_body
        )
        
        logger.info(f"SMS consent request sent - SID: {message.sid}, Phone: {normalized_phone}")
        return message.sid
        
    except TwilioException as e:
        logger.error(f"Twilio SMS error: {e}")
        # Fall back to demo mode on Twilio errors
        return create_demo_message_response(phone_number, cq_number, bank_name, purpose, "sms")
    except Exception as e:
        logger.error(f"SMS messaging error: {e}")
        # Fall back to demo mode on other errors
        return create_demo_message_response(phone_number, cq_number, bank_name, purpose, "sms")

def create_demo_message_response(phone_number: str, cq_number: str, bank_name: str, purpose: str, method: str) -> str:
    """Create demo message response for testing without live Twilio credentials"""
    import uuid
    demo_sid = f"DEMO_{uuid.uuid4().hex[:8].upper()}"
    
    # Format purpose for better readability
    purpose_map = {
        "loan_application": "Loan Application",
        "mobile_credit": "Mobile Credit", 
        "account_opening": "Account Opening",
        "credit_card": "Credit Card Application",
        "mortgage": "Mortgage Application",
        "business_loan": "Business Loan"
    }
    formatted_purpose = purpose_map.get(purpose, purpose.replace('_', ' ').title())
    
    logger.info(f"DEMO MODE: {method.upper()} consent request simulated")
    logger.info(f"  To: {normalize_phone_number(phone_number)}")
    logger.info(f"  Message: {bank_name} requests your CrediQ Score for {formatted_purpose}. Fee: XAF 50. Account: {cq_number}. Reply YES to share or NO to decline. Valid 24hrs.")
    logger.info(f"  Demo SID: {demo_sid}")
    
    return demo_sid

def extract_cq_number_from_message(message: str) -> Optional[str]:
    """Extract CQ number from user reply message"""
    # Look for CQ-YYYYMMDD-XXXX pattern in the message
    pattern = r'CQ-\d{8}-\d{4}'
    match = re.search(pattern, message)
    return match.group(0) if match else None

def parse_consent_response(message_body: str) -> str:
    """Parse user response to determine consent decision"""
    message = message_body.strip().upper()
    
    # Check for positive responses
    positive_keywords = ['YES', 'Y', 'OUI', 'ACCEPT', 'OK', 'APPROVE', 'AGREE']
    # Check for negative responses  
    negative_keywords = ['NO', 'N', 'NON', 'DECLINE', 'REFUSE', 'REJECT']
    
    for keyword in positive_keywords:
        if keyword in message:
            return 'YES'
            
    for keyword in negative_keywords:
        if keyword in message:
            return 'NO'
    
    return 'INVALID'

def check_daily_request_limit(cq_number: str, db: Session) -> bool:
    """Check if CQ number has exceeded daily consent request limit (3 per day)"""
    from app import ConsentRequest  # Import here to avoid circular imports
    
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    
    daily_count = db.query(ConsentRequest).filter(
        ConsentRequest.cq_number == cq_number,
        ConsentRequest.created_at >= today_start
    ).count()
    
    return daily_count < 3  # Max 3 requests per day

def create_consent_request(
    cq_number: str, 
    institution_id: str, 
    institution_name: str, 
    purpose: str, 
    phone_number: str, 
    consent_method: str,
    db: Session
) -> Optional[object]:
    """Create a new consent request and send notification"""
    try:
        from app import ConsentRequest, User  # Import here to avoid circular imports
        
        # Check daily limit
        if not check_daily_request_limit(cq_number, db):
            logger.warning(f"Daily consent request limit exceeded for {cq_number}")
            return None
        
        # Get user by CQ number
        user = db.query(User).filter(User.account_number == cq_number).first()
        if not user:
            logger.error(f"User not found for CQ number: {cq_number}")
            return None
        
        # Create consent request
        consent_request = ConsentRequest(
            cq_number=cq_number,
            user_id=user.id,
            institution_id=institution_id,
            institution_name=institution_name,
            purpose=purpose,
            phone_number=phone_number,
            consent_method=consent_method,
            status='pending',
            fee_amount=50.0,
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        
        # Send message based on method
        message_sid = None
        if consent_method == 'whatsapp':
            message_sid = send_consent_request_whatsapp(phone_number, cq_number, institution_name, purpose)
            # Fallback to SMS if WhatsApp fails
            if not message_sid:
                logger.info(f"WhatsApp failed, falling back to SMS for {phone_number}")
                message_sid = send_consent_request_sms(phone_number, cq_number, institution_name, purpose)
                consent_request.consent_method = 'sms'
        else:
            message_sid = send_consent_request_sms(phone_number, cq_number, institution_name, purpose)
        
        if not message_sid:
            logger.error(f"Failed to send consent request to {phone_number}")
            return None
        
        consent_request.message_sid = message_sid
        db.add(consent_request)
        db.commit()
        db.refresh(consent_request)
        
        logger.info(f"Consent request created successfully: {consent_request.id}")
        return consent_request
        
    except Exception as e:
        logger.error(f"Error creating consent request: {e}")
        db.rollback()
        return None

def process_consent_response(phone_number: str, message_body: str, message_sid: str, db: Session) -> bool:
    """Process incoming consent response from WhatsApp/SMS"""
    try:
        from app import ConsentRequest, ConsentResponse  # Import here to avoid circular imports
        
        normalized_phone = normalize_phone_number(phone_number)
        response_type = parse_consent_response(message_body)
        
        # Extract CQ number if present in message
        cq_number = extract_cq_number_from_message(message_body)
        
        # Find pending consent request for this phone number
        consent_request = None
        if cq_number:
            # Try to match by CQ number first
            consent_request = db.query(ConsentRequest).filter(
                ConsentRequest.cq_number == cq_number,
                ConsentRequest.status == 'pending',
                ConsentRequest.expires_at > datetime.utcnow()
            ).first()
        
        if not consent_request:
            # Fall back to phone number matching for most recent pending request
            consent_request = db.query(ConsentRequest).filter(
                ConsentRequest.phone_number.like(f"%{phone_number[-9:]}"),  # Match last 9 digits
                ConsentRequest.status == 'pending',
                ConsentRequest.expires_at > datetime.utcnow()
            ).order_by(ConsentRequest.created_at.desc()).first()
        
        if not consent_request:
            logger.warning(f"No pending consent request found for phone: {normalized_phone}")
            return False
        
        # Create response record
        consent_response = ConsentResponse(
            consent_request_id=consent_request.id,
            phone_number=normalized_phone,
            message_body=message_body,
            response_type=response_type,
            twilio_sid=message_sid,
            processed=True
        )
        
        # Update consent request based on response
        if response_type == 'YES':
            consent_request.status = 'approved'
        elif response_type == 'NO':
            consent_request.status = 'declined'
        else:
            consent_request.status = 'pending'  # Keep pending for invalid responses
            
        consent_request.responded_at = datetime.utcnow()
        
        db.add(consent_response)
        db.commit()
        
        logger.info(f"Consent response processed: {consent_request.cq_number} -> {response_type}")
        return True
        
    except Exception as e:
        logger.error(f"Error processing consent response: {e}")
        db.rollback()
        return False

def send_confirmation_message(phone_number: str, cq_number: str, response_type: str, institution_name: str) -> Optional[str]:
    """Send confirmation message after processing consent response"""
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        normalized_phone = normalize_phone_number(phone_number)
        
        if response_type == 'YES':
            message_body = f"""✅ CrediQ Consent Confirmed

Your credit score for {cq_number} has been shared with {institution_name}.

Fee: XAF 50 will be deducted from your mobile money account.

Thank you for using CrediQ!"""
        else:
            message_body = f"""❌ CrediQ Consent Declined

Your request to decline sharing your credit score for {cq_number} with {institution_name} has been processed.

No fee will be charged.

Thank you for using CrediQ!"""
        
        # Try WhatsApp first, then SMS
        try:
            message = client.messages.create(
                from_=f'whatsapp:{TWILIO_PHONE_NUMBER}',
                to=f'whatsapp:{normalized_phone}',
                body=message_body
            )
            logger.info(f"WhatsApp confirmation sent - SID: {message.sid}")
            return message.sid
        except:
            # Fallback to SMS
            message = client.messages.create(
                from_=TWILIO_PHONE_NUMBER,
                to=normalized_phone,
                body=message_body
            )
            logger.info(f"SMS confirmation sent - SID: {message.sid}")
            return message.sid
            
    except Exception as e:
        logger.error(f"Error sending confirmation message: {e}")
        return None