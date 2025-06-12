"""
Mobile Money API Integration for Cameroon
Supports MTN Mobile Money and Orange Money APIs
"""

import aiohttp
import asyncio
import json
import hashlib
import hmac
import base64
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
import os
from dataclasses import dataclass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class MobileMoneyTransaction:
    """Mobile money transaction data structure"""
    transaction_id: str
    amount: float
    transaction_type: str  # 'send', 'receive', 'bill_payment', 'airtime', 'merchant'
    timestamp: datetime
    counterparty: str
    status: str
    fee: float

@dataclass
class MobileMoneyAccount:
    """Mobile money account information"""
    phone_number: str
    account_balance: float
    account_status: str
    kyc_level: int
    registration_date: datetime
    last_activity: datetime

class MTNMobileMoneyAPI:
    """
    MTN Mobile Money API integration for Cameroon
    """
    
    def __init__(self):
        self.base_url = "https://sandbox.momodeveloper.mtn.com"
        self.subscription_key = os.getenv('MTN_MOMO_SUBSCRIPTION_KEY')
        self.user_id = os.getenv('MTN_MOMO_USER_ID')
        self.api_key = os.getenv('MTN_MOMO_API_KEY')
        self.environment = os.getenv('MTN_MOMO_ENVIRONMENT', 'sandbox')
        
    async def authenticate(self) -> str:
        """
        Authenticate with MTN Mobile Money API and get access token
        """
        auth_url = f"{self.base_url}/collection/token/"
        
        # Create basic auth header
        credentials = f"{self.user_id}:{self.api_key}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {encoded_credentials}',
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Content-Type': 'application/json'
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(auth_url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('access_token')
                else:
                    logger.error(f"MTN authentication failed: {response.status}")
                    return None
    
    async def get_account_info(self, phone_number: str) -> Optional[MobileMoneyAccount]:
        """
        Get mobile money account information
        """
        access_token = await self.authenticate()
        if not access_token:
            return None
        
        url = f"{self.base_url}/collection/v1_0/accountholder/msisdn/{phone_number}/basicuserinfo"
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'X-Target-Environment': self.environment
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    return MobileMoneyAccount(
                        phone_number=phone_number,
                        account_balance=0.0,  # Balance requires separate API call
                        account_status=data.get('status', 'unknown'),
                        kyc_level=1,  # Default KYC level
                        registration_date=datetime.now() - timedelta(days=365),
                        last_activity=datetime.now()
                    )
                else:
                    logger.error(f"Failed to get account info: {response.status}")
                    return None
    
    async def get_transaction_history(self, phone_number: str, days: int = 90) -> List[MobileMoneyTransaction]:
        """
        Get transaction history for account analysis
        Note: This is a simplified version - actual implementation would require proper API endpoints
        """
        access_token = await self.authenticate()
        if not access_token:
            return []
        
        # In real implementation, this would call the actual transaction history endpoint
        # For now, we'll simulate transaction patterns typical for Cameroon users
        transactions = []
        
        # Generate realistic transaction patterns
        for i in range(30):  # Last 30 transactions
            transaction = MobileMoneyTransaction(
                transaction_id=str(uuid.uuid4()),
                amount=float(np.random.lognormal(9, 1) * 1000),  # Log-normal distribution for amounts
                transaction_type=np.random.choice([
                    'send', 'receive', 'bill_payment', 'airtime', 'merchant'
                ], p=[0.3, 0.2, 0.2, 0.15, 0.15]),
                timestamp=datetime.now() - timedelta(days=np.random.randint(0, days)),
                counterparty=f"+237{np.random.randint(600000000, 699999999)}",
                status='completed',
                fee=float(np.random.uniform(100, 500))
            )
            transactions.append(transaction)
        
        return sorted(transactions, key=lambda x: x.timestamp, reverse=True)

class OrangeMoneyAPI:
    """
    Orange Money API integration for Cameroon
    """
    
    def __init__(self):
        self.base_url = "https://api.orange.com/orange-money-webpay/cm/v1"
        self.client_id = os.getenv('ORANGE_MONEY_CLIENT_ID')
        self.client_secret = os.getenv('ORANGE_MONEY_CLIENT_SECRET')
        self.access_token = None
        
    async def authenticate(self) -> str:
        """
        Authenticate with Orange Money API
        """
        auth_url = "https://api.orange.com/oauth/v3/token"
        
        headers = {
            'Authorization': f'Basic {base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'client_credentials'
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(auth_url, headers=headers, data=data) as response:
                if response.status == 200:
                    token_data = await response.json()
                    self.access_token = token_data.get('access_token')
                    return self.access_token
                else:
                    logger.error(f"Orange Money authentication failed: {response.status}")
                    return None
    
    async def get_account_info(self, phone_number: str) -> Optional[MobileMoneyAccount]:
        """
        Get Orange Money account information
        """
        if not self.access_token:
            await self.authenticate()
        
        # Orange Money account info endpoint
        url = f"{self.base_url}/accounts/{phone_number}"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    return MobileMoneyAccount(
                        phone_number=phone_number,
                        account_balance=data.get('balance', 0.0),
                        account_status=data.get('status', 'active'),
                        kyc_level=data.get('kyc_level', 1),
                        registration_date=datetime.fromisoformat(data.get('registration_date', datetime.now().isoformat())),
                        last_activity=datetime.now()
                    )
                else:
                    logger.error(f"Failed to get Orange Money account info: {response.status}")
                    return None

class MobileMoneyAnalyzer:
    """
    Analyze mobile money data for credit scoring
    """
    
    def __init__(self):
        self.mtn_api = MTNMobileMoneyAPI()
        self.orange_api = OrangeMoneyAPI()
    
    async def analyze_mobile_money_behavior(self, phone_number: str, provider: str = 'mtn') -> Dict:
        """
        Comprehensive analysis of mobile money behavior for credit scoring
        """
        try:
            if provider.lower() == 'mtn':
                account_info = await self.mtn_api.get_account_info(phone_number)
                transactions = await self.mtn_api.get_transaction_history(phone_number)
            elif provider.lower() == 'orange':
                account_info = await self.orange_api.get_account_info(phone_number)
                transactions = []  # Orange Money transaction history would be implemented similarly
            else:
                logger.error(f"Unsupported provider: {provider}")
                return {}
            
            if not account_info:
                logger.error("Could not retrieve account information")
                return {}
            
            # Calculate behavioral metrics
            analysis = {
                'account_age_months': self._calculate_account_age(account_info.registration_date),
                'transaction_volume_monthly': self._calculate_monthly_volume(transactions),
                'transaction_frequency': len(transactions),
                'average_transaction_amount': self._calculate_average_amount(transactions),
                'transaction_diversity_score': self._calculate_diversity_score(transactions),
                'payment_regularity_score': self._calculate_regularity_score(transactions),
                'savings_behavior_score': self._calculate_savings_behavior(transactions),
                'p2p_transfer_ratio': self._calculate_p2p_ratio(transactions),
                'bill_payment_consistency': self._calculate_bill_payment_consistency(transactions),
                'merchant_payment_frequency': self._calculate_merchant_frequency(transactions),
                'average_balance_estimate': self._estimate_average_balance(transactions),
                'financial_stress_indicators': self._detect_stress_indicators(transactions),
                'kyc_compliance_level': account_info.kyc_level,
                'account_status': account_info.account_status
            }
            
            # Add risk assessment
            analysis['risk_score'] = self._calculate_risk_score(analysis)
            analysis['creditworthiness_indicators'] = self._extract_creditworthiness_indicators(analysis)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing mobile money behavior: {e}")
            return {}
    
    def _calculate_account_age(self, registration_date: datetime) -> int:
        """Calculate account age in months"""
        return max(1, (datetime.now() - registration_date).days // 30)
    
    def _calculate_monthly_volume(self, transactions: List[MobileMoneyTransaction]) -> float:
        """Calculate average monthly transaction volume"""
        if not transactions:
            return 0.0
        
        total_volume = sum(abs(t.amount) for t in transactions)
        days_covered = max(30, (max(t.timestamp for t in transactions) - min(t.timestamp for t in transactions)).days)
        return (total_volume / days_covered) * 30
    
    def _calculate_average_amount(self, transactions: List[MobileMoneyTransaction]) -> float:
        """Calculate average transaction amount"""
        if not transactions:
            return 0.0
        return sum(abs(t.amount) for t in transactions) / len(transactions)
    
    def _calculate_diversity_score(self, transactions: List[MobileMoneyTransaction]) -> int:
        """Calculate transaction type diversity (1-5 scale)"""
        if not transactions:
            return 1
        
        transaction_types = set(t.transaction_type for t in transactions)
        diversity_map = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5}
        return diversity_map.get(len(transaction_types), 5)
    
    def _calculate_regularity_score(self, transactions: List[MobileMoneyTransaction]) -> int:
        """Calculate payment regularity score (1-5 scale)"""
        if len(transactions) < 5:
            return 1
        
        # Calculate days between transactions
        sorted_transactions = sorted(transactions, key=lambda x: x.timestamp)
        intervals = []
        for i in range(1, len(sorted_transactions)):
            interval = (sorted_transactions[i].timestamp - sorted_transactions[i-1].timestamp).days
            intervals.append(interval)
        
        if not intervals:
            return 1
        
        # Regular transactions (consistent intervals) get higher scores
        avg_interval = sum(intervals) / len(intervals)
        variance = sum((x - avg_interval) ** 2 for x in intervals) / len(intervals)
        
        if variance < 10:  # Very regular
            return 5
        elif variance < 25:  # Regular
            return 4
        elif variance < 50:  # Somewhat regular
            return 3
        elif variance < 100:  # Irregular
            return 2
        else:  # Very irregular
            return 1
    
    def _calculate_savings_behavior(self, transactions: List[MobileMoneyTransaction]) -> int:
        """Calculate savings behavior score (1-5 scale)"""
        if not transactions:
            return 1
        
        # Look for patterns indicating savings behavior
        incoming = [t for t in transactions if t.transaction_type == 'receive']
        outgoing = [t for t in transactions if t.transaction_type in ['send', 'bill_payment', 'merchant']]
        
        if not incoming and not outgoing:
            return 1
        
        total_in = sum(t.amount for t in incoming)
        total_out = sum(abs(t.amount) for t in outgoing)
        
        if total_in > total_out * 1.2:  # Saving more than spending
            return 5
        elif total_in > total_out:  # Slight savings
            return 4
        elif total_in * 1.1 > total_out:  # Balanced
            return 3
        elif total_in * 1.3 > total_out:  # Moderate spending
            return 2
        else:  # Heavy spending
            return 1
    
    def _calculate_p2p_ratio(self, transactions: List[MobileMoneyTransaction]) -> float:
        """Calculate person-to-person transfer ratio"""
        if not transactions:
            return 0.0
        
        p2p_transactions = [t for t in transactions if t.transaction_type in ['send', 'receive']]
        return len(p2p_transactions) / len(transactions)
    
    def _calculate_bill_payment_consistency(self, transactions: List[MobileMoneyTransaction]) -> int:
        """Calculate bill payment consistency (1-5 scale)"""
        bill_payments = [t for t in transactions if t.transaction_type == 'bill_payment']
        
        if not bill_payments:
            return 1
        
        # Group by month and count
        monthly_payments = {}
        for payment in bill_payments:
            month_key = payment.timestamp.strftime('%Y-%m')
            monthly_payments[month_key] = monthly_payments.get(month_key, 0) + 1
        
        if not monthly_payments:
            return 1
        
        avg_monthly_payments = sum(monthly_payments.values()) / len(monthly_payments)
        
        if avg_monthly_payments >= 8:  # Very consistent
            return 5
        elif avg_monthly_payments >= 5:  # Consistent
            return 4
        elif avg_monthly_payments >= 3:  # Moderate
            return 3
        elif avg_monthly_payments >= 1:  # Occasional
            return 2
        else:
            return 1
    
    def _calculate_merchant_frequency(self, transactions: List[MobileMoneyTransaction]) -> int:
        """Calculate merchant payment frequency"""
        merchant_payments = [t for t in transactions if t.transaction_type == 'merchant']
        return len(merchant_payments)
    
    def _estimate_average_balance(self, transactions: List[MobileMoneyTransaction]) -> float:
        """Estimate average account balance based on transaction patterns"""
        if not transactions:
            return 0.0
        
        # Simple estimation based on transaction volumes
        monthly_volume = self._calculate_monthly_volume(transactions)
        return monthly_volume * 0.3  # Assume 30% of monthly volume as average balance
    
    def _detect_stress_indicators(self, transactions: List[MobileMoneyTransaction]) -> List[str]:
        """Detect financial stress indicators"""
        indicators = []
        
        if not transactions:
            return indicators
        
        # Check for frequent small transactions (potential desperation)
        small_transactions = [t for t in transactions if abs(t.amount) < 1000]
        if len(small_transactions) / len(transactions) > 0.7:
            indicators.append("frequent_small_transactions")
        
        # Check for irregular large withdrawals
        large_transactions = [t for t in transactions if abs(t.amount) > 100000]
        if len(large_transactions) > 3:
            indicators.append("irregular_large_transactions")
        
        # Check for weekend/night transaction patterns (potential urgency)
        urgent_transactions = [
            t for t in transactions 
            if t.timestamp.weekday() >= 5 or t.timestamp.hour < 6 or t.timestamp.hour > 22
        ]
        if len(urgent_transactions) / len(transactions) > 0.3:
            indicators.append("urgent_transaction_patterns")
        
        return indicators
    
    def _calculate_risk_score(self, analysis: Dict) -> int:
        """Calculate overall risk score (1-100, lower is better)"""
        risk_factors = 0
        
        # Account age factor
        if analysis['account_age_months'] < 6:
            risk_factors += 20
        elif analysis['account_age_months'] < 12:
            risk_factors += 10
        
        # Transaction volume factor
        if analysis['transaction_volume_monthly'] < 10000:
            risk_factors += 15
        
        # Savings behavior factor
        if analysis['savings_behavior_score'] <= 2:
            risk_factors += 15
        
        # Regularity factor
        if analysis['payment_regularity_score'] <= 2:
            risk_factors += 10
        
        # Stress indicators
        stress_count = len(analysis.get('financial_stress_indicators', []))
        risk_factors += stress_count * 10
        
        # KYC compliance
        if analysis['kyc_compliance_level'] < 2:
            risk_factors += 10
        
        return min(100, max(0, risk_factors))
    
    def _extract_creditworthiness_indicators(self, analysis: Dict) -> Dict:
        """Extract key creditworthiness indicators"""
        return {
            'payment_discipline': analysis['payment_regularity_score'] >= 4,
            'financial_stability': analysis['savings_behavior_score'] >= 3,
            'transaction_maturity': analysis['account_age_months'] >= 12,
            'diversified_usage': analysis['transaction_diversity_score'] >= 3,
            'stress_free_profile': len(analysis.get('financial_stress_indicators', [])) == 0,
            'kyc_compliant': analysis['kyc_compliance_level'] >= 2,
            'overall_creditworthy': analysis['risk_score'] <= 30
        }

# Example usage and testing
async def test_mobile_money_integration():
    """Test mobile money API integration"""
    analyzer = MobileMoneyAnalyzer()
    
    # Test phone number (sandbox)
    test_phone = "237123456789"
    
    try:
        analysis = await analyzer.analyze_mobile_money_behavior(test_phone, 'mtn')
        print(f"Mobile money analysis: {json.dumps(analysis, indent=2, default=str)}")
        return analysis
    except Exception as e:
        logger.error(f"Test failed: {e}")
        return None

if __name__ == "__main__":
    # Run test
    import numpy as np  # Add this import for the test
    asyncio.run(test_mobile_money_integration())