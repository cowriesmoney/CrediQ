"""
Enhanced Credit Scoring Engine for Cameroon
Implements comprehensive scoring with data logging and machine learning readiness
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import json
import time
from decimal import Decimal
from sqlalchemy.orm import Session
from enhanced_database import (
    User, MobileMoneyAccount, UtilityPayment, RentPayment, LoanRecord, 
    SelfReportedData, CreditScore, ScoreCalculationLog, get_session
)
from data_collection_service import DataCollectionService

class EnhancedCreditScoringEngine:
    def __init__(self):
        self.session = get_session()
        self.data_service = DataCollectionService()
        
        # Scoring model configuration
        self.model_version = "2.1.0"
        self.score_weights = {
            'mobile_money': 0.30,
            'utility_payments': 0.25,
            'rent_payments': 0.20,
            'loan_repayment': 0.15,
            'income_stability': 0.07,
            'data_completeness': 0.03
        }
        
        # Score ranges (300-850 scale)
        self.score_ranges = {
            'EXCELLENT': (750, 850),
            'GOOD': (650, 749),
            'FAIR': (550, 649),
            'POOR': (300, 549)
        }

    def calculate_comprehensive_score(self, user_id: str, triggered_by: str = 'USER_REQUEST', 
                                    ip_address: str = None, user_agent: str = None) -> Dict[str, Any]:
        """
        Calculate comprehensive credit score with full logging
        """
        start_time = time.time()
        calculation_timestamp = datetime.utcnow()
        
        try:
            # Get user data
            user = self.session.query(User).filter(User.id == user_id).first()
            if not user:
                return {'success': False, 'error': 'User not found'}

            # Collect all data sources
            input_data = self._collect_user_data(user_id)
            
            # Calculate component scores
            intermediate_scores = self._calculate_component_scores(input_data)
            
            # Calculate final weighted score
            final_score = self._calculate_weighted_score(intermediate_scores)
            
            # Determine score category
            score_category = self._get_score_category(final_score)
            
            # Generate recommendations and risk factors
            recommendations = self._generate_recommendations(intermediate_scores, input_data)
            risk_factors = self._identify_risk_factors(intermediate_scores, input_data)
            
            # Create credit score record
            credit_score = CreditScore(
                user_id=user_id,
                overall_score=final_score,
                mobile_money_score=intermediate_scores['mobile_money'],
                utility_payment_score=intermediate_scores['utility_payments'],
                rent_payment_score=intermediate_scores['rent_payments'],
                loan_repayment_score=intermediate_scores['loan_repayment'],
                income_stability_score=intermediate_scores['income_stability'],
                data_completeness_score=intermediate_scores['data_completeness'],
                score_breakdown=intermediate_scores,
                recommendations=recommendations,
                risk_factors=risk_factors,
                score_category=score_category,
                model_version=self.model_version,
                calculation_method='ENHANCED_WEIGHTED'
            )
            
            self.session.add(credit_score)
            self.session.flush()  # Get the ID without committing
            
            # Calculate processing metrics
            calculation_duration = int((time.time() - start_time) * 1000)
            data_completeness_percentage = self._calculate_data_completeness_percentage(input_data)
            
            # Create comprehensive calculation log
            calculation_log = ScoreCalculationLog(
                user_id=user_id,
                credit_score_id=credit_score.id,
                calculation_timestamp=calculation_timestamp,
                model_version=self.model_version,
                input_data=input_data,
                intermediate_scores=intermediate_scores,
                final_score=final_score,
                data_completeness_percentage=data_completeness_percentage,
                data_sources_used=list(input_data.keys()),
                data_verification_status=self._get_verification_status(input_data),
                calculation_duration_ms=calculation_duration,
                triggered_by=triggered_by,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            self.session.add(calculation_log)
            self.session.commit()
            
            return {
                'success': True,
                'score': final_score,
                'category': score_category,
                'component_scores': intermediate_scores,
                'recommendations': recommendations,
                'risk_factors': risk_factors,
                'data_completeness': data_completeness_percentage,
                'calculation_id': str(calculation_log.id),
                'calculation_duration_ms': calculation_duration,
                'model_version': self.model_version
            }
            
        except Exception as e:
            self.session.rollback()
            
            # Log the error
            error_log = ScoreCalculationLog(
                user_id=user_id,
                calculation_timestamp=calculation_timestamp,
                model_version=self.model_version,
                final_score=0,
                calculation_duration_ms=int((time.time() - start_time) * 1000),
                errors_encountered={'error': str(e), 'type': type(e).__name__},
                triggered_by=triggered_by,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            self.session.add(error_log)
            self.session.commit()
            
            return {'success': False, 'error': str(e)}

    def _collect_user_data(self, user_id: str) -> Dict[str, Any]:
        """
        Collect all available user data from different sources
        """
        data = {}
        
        # Mobile Money data
        mobile_accounts = self.session.query(MobileMoneyAccount).filter(
            MobileMoneyAccount.user_id == user_id,
            MobileMoneyAccount.is_verified == True
        ).all()
        
        if mobile_accounts:
            data['mobile_money'] = {
                'accounts': len(mobile_accounts),
                'total_volume_3months': sum(float(acc.total_volume_3months or 0) for acc in mobile_accounts),
                'avg_consistency_score': sum(acc.consistency_score or 0 for acc in mobile_accounts) / len(mobile_accounts),
                'avg_savings_score': sum(acc.savings_pattern_score or 0 for acc in mobile_accounts) / len(mobile_accounts),
                'providers': [acc.provider for acc in mobile_accounts]
            }
        
        # Utility Payment data
        utility_accounts = self.session.query(UtilityPayment).filter(
            UtilityPayment.user_id == user_id,
            UtilityPayment.is_verified == True
        ).all()
        
        if utility_accounts:
            data['utility_payments'] = {
                'accounts': len(utility_accounts),
                'avg_consistency_score': sum(acc.payment_consistency_score or 0 for acc in utility_accounts) / len(utility_accounts),
                'total_bills_paid': sum(acc.total_bills_paid or 0 for acc in utility_accounts),
                'total_on_time': sum(acc.on_time_payments or 0 for acc in utility_accounts),
                'total_late': sum(acc.late_payments or 0 for acc in utility_accounts),
                'providers': [acc.provider for acc in utility_accounts]
            }
        
        # Rent Payment data
        rent_accounts = self.session.query(RentPayment).filter(
            RentPayment.user_id == user_id,
            RentPayment.is_verified == True
        ).all()
        
        if rent_accounts:
            data['rent_payments'] = {
                'accounts': len(rent_accounts),
                'avg_reliability_score': sum(acc.reliability_score or 0 for acc in rent_accounts) / len(rent_accounts),
                'total_payments': sum(acc.total_payments_made or 0 for acc in rent_accounts),
                'total_on_time': sum(acc.on_time_payments or 0 for acc in rent_accounts),
                'total_late': sum(acc.late_payments or 0 for acc in rent_accounts),
                'avg_monthly_rent': sum(float(acc.monthly_rent or 0) for acc in rent_accounts) / len(rent_accounts)
            }
        
        # Loan data
        loan_records = self.session.query(LoanRecord).filter(
            LoanRecord.user_id == user_id,
            LoanRecord.is_verified == True
        ).all()
        
        if loan_records:
            data['loan_repayment'] = {
                'total_loans': len(loan_records),
                'avg_performance_score': sum(loan.repayment_performance_score or 0 for loan in loan_records) / len(loan_records),
                'total_principal': sum(float(loan.principal_amount or 0) for loan in loan_records),
                'total_on_time': sum(loan.on_time_payments or 0 for loan in loan_records),
                'total_late': sum(loan.late_payments or 0 for loan in loan_records),
                'active_loans': len([loan for loan in loan_records if loan.status == 'ACTIVE']),
                'lender_types': [loan.lender_type for loan in loan_records]
            }
        
        # Self-reported data
        self_reported = self.session.query(SelfReportedData).filter(
            SelfReportedData.user_id == user_id,
            SelfReportedData.is_verified == True
        ).all()
        
        if self_reported:
            income_data = [data for data in self_reported if data.data_type == 'INCOME']
            data['income_stability'] = {
                'verified_income_sources': len(income_data),
                'total_monthly_income': sum(float(item.amount or 0) for item in income_data if item.frequency == 'MONTHLY'),
                'income_categories': [item.category for item in income_data],
                'verification_confidence': sum(1 for item in self_reported if item.is_verified) / len(self_reported) * 100
            }
        
        return data

    def _calculate_component_scores(self, input_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Calculate individual component scores
        """
        scores = {}
        
        # Mobile Money Score (0-100)
        if 'mobile_money' in input_data:
            mm_data = input_data['mobile_money']
            volume_score = min(100, (mm_data['total_volume_3months'] / 1000000) * 50)  # 1M XAF = 50 points
            consistency_score = mm_data['avg_consistency_score']
            savings_score = mm_data['avg_savings_score']
            provider_diversity = min(20, len(mm_data['providers']) * 10)  # Max 20 points for diversity
            
            scores['mobile_money'] = (volume_score * 0.4 + consistency_score * 0.3 + 
                                    savings_score * 0.2 + provider_diversity * 0.1)
        else:
            scores['mobile_money'] = 0
        
        # Utility Payment Score (0-100)
        if 'utility_payments' in input_data:
            util_data = input_data['utility_payments']
            consistency_score = util_data['avg_consistency_score']
            payment_history = util_data['total_bills_paid']
            on_time_ratio = util_data['total_on_time'] / max(1, util_data['total_bills_paid']) * 100
            provider_diversity = min(15, len(util_data['providers']) * 5)  # Max 15 points
            
            scores['utility_payments'] = (consistency_score * 0.4 + on_time_ratio * 0.4 + 
                                        min(20, payment_history * 2) * 0.15 + provider_diversity * 0.05)
        else:
            scores['utility_payments'] = 0
        
        # Rent Payment Score (0-100)
        if 'rent_payments' in input_data:
            rent_data = input_data['rent_payments']
            reliability_score = rent_data['avg_reliability_score']
            payment_history = min(30, rent_data['total_payments'] * 2)  # Max 30 points
            on_time_ratio = rent_data['total_on_time'] / max(1, rent_data['total_payments']) * 100
            
            scores['rent_payments'] = (reliability_score * 0.5 + on_time_ratio * 0.35 + payment_history * 0.15)
        else:
            scores['rent_payments'] = 0
        
        # Loan Repayment Score (0-100)
        if 'loan_repayment' in input_data:
            loan_data = input_data['loan_repayment']
            performance_score = loan_data['avg_performance_score']
            loan_diversity = min(20, len(set(loan_data['lender_types'])) * 5)  # Max 20 points
            total_payments = loan_data['total_on_time'] + loan_data['total_late']
            on_time_ratio = loan_data['total_on_time'] / max(1, total_payments) * 100
            
            scores['loan_repayment'] = (performance_score * 0.5 + on_time_ratio * 0.3 + loan_diversity * 0.2)
        else:
            scores['loan_repayment'] = 0
        
        # Income Stability Score (0-100)
        if 'income_stability' in input_data:
            income_data = input_data['income_stability']
            source_diversity = min(30, income_data['verified_income_sources'] * 10)  # Max 30 points
            income_level = min(40, (income_data['total_monthly_income'] / 500000) * 40)  # 500K XAF = 40 points
            verification_confidence = income_data['verification_confidence']
            
            scores['income_stability'] = (source_diversity * 0.3 + income_level * 0.4 + verification_confidence * 0.3)
        else:
            scores['income_stability'] = 0
        
        # Data Completeness Score (0-100)
        data_sources = len(input_data)
        max_sources = 5  # mobile_money, utility, rent, loan, income
        scores['data_completeness'] = (data_sources / max_sources) * 100
        
        return scores

    def _calculate_weighted_score(self, component_scores: Dict[str, float]) -> int:
        """
        Calculate final weighted score (300-850 scale)
        """
        weighted_sum = 0
        for component, score in component_scores.items():
            weight = self.score_weights.get(component, 0)
            weighted_sum += (score / 100) * weight
        
        # Convert to 300-850 scale
        base_score = 300
        score_range = 550  # 850 - 300
        final_score = base_score + int(weighted_sum * score_range)
        
        return max(300, min(850, final_score))

    def _get_score_category(self, score: int) -> str:
        """
        Determine score category
        """
        for category, (min_score, max_score) in self.score_ranges.items():
            if min_score <= score <= max_score:
                return category
        return 'POOR'

    def _generate_recommendations(self, component_scores: Dict[str, float], input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate personalized recommendations
        """
        recommendations = []
        
        # Mobile Money recommendations
        if component_scores['mobile_money'] < 70:
            if 'mobile_money' not in input_data:
                recommendations.append({
                    'category': 'mobile_money',
                    'priority': 'HIGH',
                    'title': 'Add Mobile Money Account',
                    'description': 'Connect your MTN MoMo or Orange Money account to improve your score',
                    'impact': '+50-80 points'
                })
            else:
                mm_data = input_data['mobile_money']
                if mm_data['avg_consistency_score'] < 60:
                    recommendations.append({
                        'category': 'mobile_money',
                        'priority': 'MEDIUM',
                        'title': 'Improve Transaction Consistency',
                        'description': 'Make regular mobile money transactions to show consistent activity',
                        'impact': '+20-40 points'
                    })
        
        # Utility Payment recommendations
        if component_scores['utility_payments'] < 70:
            if 'utility_payments' not in input_data:
                recommendations.append({
                    'category': 'utility_payments',
                    'priority': 'HIGH',
                    'title': 'Add Utility Payment History',
                    'description': 'Connect your ENEO or CAMWATER payment history',
                    'impact': '+40-70 points'
                })
            else:
                util_data = input_data['utility_payments']
                if util_data['total_late'] > util_data['total_on_time']:
                    recommendations.append({
                        'category': 'utility_payments',
                        'priority': 'HIGH',
                        'title': 'Pay Bills On Time',
                        'description': 'Set up automatic payments or reminders to avoid late payments',
                        'impact': '+30-50 points'
                    })
        
        # Rent Payment recommendations
        if component_scores['rent_payments'] < 60:
            recommendations.append({
                'category': 'rent_payments',
                'priority': 'MEDIUM',
                'title': 'Document Rent Payment History',
                'description': 'Upload rent receipts or get landlord confirmation',
                'impact': '+25-45 points'
            })
        
        # Loan recommendations
        if component_scores['loan_repayment'] < 70 and 'loan_repayment' in input_data:
            loan_data = input_data['loan_repayment']
            if loan_data['total_late'] > 0:
                recommendations.append({
                    'category': 'loan_repayment',
                    'priority': 'HIGH',
                    'title': 'Improve Loan Payment History',
                    'description': 'Make all future loan payments on time',
                    'impact': '+40-60 points'
                })
        
        return recommendations

    def _identify_risk_factors(self, component_scores: Dict[str, float], input_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Identify risk factors
        """
        risk_factors = []
        
        # High-risk indicators
        if component_scores['mobile_money'] < 30:
            risk_factors.append({
                'factor': 'Limited Mobile Money Activity',
                'risk_level': 'HIGH',
                'description': 'Very low or no mobile money transaction history'
            })
        
        if component_scores['utility_payments'] < 40:
            risk_factors.append({
                'factor': 'Poor Utility Payment History',
                'risk_level': 'HIGH',
                'description': 'Frequent late or missed utility payments'
            })
        
        if 'loan_repayment' in input_data:
            loan_data = input_data['loan_repayment']
            if loan_data['total_late'] > loan_data['total_on_time']:
                risk_factors.append({
                    'factor': 'Poor Loan Repayment History',
                    'risk_level': 'CRITICAL',
                    'description': 'More late than on-time loan payments'
                })
        
        # Data completeness risks
        if component_scores['data_completeness'] < 40:
            risk_factors.append({
                'factor': 'Insufficient Data',
                'risk_level': 'MEDIUM',
                'description': 'Limited financial data available for assessment'
            })
        
        return risk_factors

    def _calculate_data_completeness_percentage(self, input_data: Dict[str, Any]) -> float:
        """
        Calculate data completeness percentage
        """
        total_sources = 5  # mobile_money, utility, rent, loan, income
        available_sources = len(input_data)
        return (available_sources / total_sources) * 100

    def _get_verification_status(self, input_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Get verification status for each data source
        """
        verification_status = {}
        
        for source in input_data:
            verification_status[source] = 'VERIFIED'  # Since we only include verified data
        
        # Add missing sources
        all_sources = ['mobile_money', 'utility_payments', 'rent_payments', 'loan_repayment', 'income_stability']
        for source in all_sources:
            if source not in verification_status:
                verification_status[source] = 'NOT_PROVIDED'
        
        return verification_status

    def get_score_history(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get user's credit score history
        """
        scores = self.session.query(CreditScore).filter(
            CreditScore.user_id == user_id
        ).order_by(CreditScore.created_at.desc()).limit(limit).all()
        
        history = []
        for score in scores:
            history.append({
                'score': score.overall_score,
                'category': score.score_category,
                'date': score.created_at.isoformat(),
                'component_scores': score.score_breakdown,
                'model_version': score.model_version
            })
        
        return history

    def get_calculation_logs(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get calculation logs for analysis
        """
        logs = self.session.query(ScoreCalculationLog).filter(
            ScoreCalculationLog.user_id == user_id
        ).order_by(ScoreCalculationLog.calculation_timestamp.desc()).limit(limit).all()
        
        log_data = []
        for log in logs:
            log_data.append({
                'calculation_id': str(log.id),
                'timestamp': log.calculation_timestamp.isoformat(),
                'final_score': log.final_score,
                'data_completeness': log.data_completeness_percentage,
                'calculation_duration_ms': log.calculation_duration_ms,
                'triggered_by': log.triggered_by,
                'model_version': log.model_version,
                'errors': log.errors_encountered
            })
        
        return log_data