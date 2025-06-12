"""
Advanced Machine Learning Credit Scoring Model for Cameroon
Incorporates mobile money data, traditional banking, and socio-economic factors
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CameroonCreditMLModel:
    """
    Advanced ML model for credit scoring in Cameroon context
    Integrates multiple data sources and applies BEAC regulatory guidelines
    """
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_importance = {}
        self.model_version = "1.0.0"
        self.last_trained = None
        
        # BEAC regulatory weights
        self.regulatory_weights = {
            'payment_history': 0.35,
            'mobile_money_behavior': 0.25,
            'income_stability': 0.20,
            'debt_utilization': 0.15,
            'account_age': 0.05
        }
        
    def prepare_features(self, data: Dict) -> np.array:
        """
        Prepare features for ML model prediction
        """
        features = []
        
        # Basic demographic features
        features.extend([
            data.get('age', 30),
            data.get('monthly_income', 150000),
            data.get('employment_years', 2),
            data.get('education_level', 2),  # 0-4 scale
            data.get('marital_status', 0),   # 0-2 scale
        ])
        
        # Mobile money features
        mm_data = data.get('mobile_money', {})
        features.extend([
            mm_data.get('transaction_volume_monthly', 50000),
            mm_data.get('transaction_frequency', 20),
            mm_data.get('average_balance', 25000),
            mm_data.get('p2p_transfers', 10),
            mm_data.get('merchant_payments', 15),
            mm_data.get('bill_payments', 8),
            mm_data.get('airtime_purchases', 5),
            mm_data.get('savings_behavior_score', 3),  # 1-5 scale
        ])
        
        # Banking features
        banking_data = data.get('banking', {})
        features.extend([
            banking_data.get('account_age_months', 24),
            banking_data.get('average_balance', 100000),
            banking_data.get('overdraft_usage', 0),
            banking_data.get('loan_history_months', 0),
            banking_data.get('payment_delays', 0),
            banking_data.get('savings_account', 1),  # 0 or 1
        ])
        
        # Utility and bill payment features
        utility_data = data.get('utilities', {})
        features.extend([
            utility_data.get('electricity_consistency', 4),  # 1-5 scale
            utility_data.get('water_bill_payments', 4),
            utility_data.get('internet_payments', 3),
            utility_data.get('rent_payment_history', 4),
        ])
        
        # Social and economic indicators
        social_data = data.get('social_economic', {})
        features.extend([
            social_data.get('region_economic_index', 3),  # 1-5 scale
            social_data.get('urban_rural_score', 1),      # 0-1
            social_data.get('business_ownership', 0),     # 0-1
            social_data.get('asset_ownership_score', 2),  # 1-5 scale
        ])
        
        return np.array(features).reshape(1, -1)
    
    def create_synthetic_training_data(self, n_samples: int = 10000) -> Tuple[np.array, np.array]:
        """
        Create synthetic training data based on Cameroon financial patterns
        """
        np.random.seed(42)
        
        # Generate synthetic features
        data = []
        scores = []
        
        for _ in range(n_samples):
            # Demographic features
            age = np.random.normal(35, 10)
            age = max(18, min(65, age))
            
            monthly_income = np.random.lognormal(11.5, 0.8)  # ~150k XAF average
            employment_years = max(0, np.random.normal(5, 3))
            education_level = np.random.choice([0, 1, 2, 3, 4], p=[0.1, 0.2, 0.3, 0.3, 0.1])
            marital_status = np.random.choice([0, 1, 2], p=[0.4, 0.5, 0.1])
            
            # Mobile money features (more active in Cameroon)
            mm_volume = np.random.lognormal(10.5, 0.6)  # ~50k XAF monthly
            mm_frequency = np.random.poisson(20)
            mm_balance = mm_volume * np.random.uniform(0.1, 0.5)
            
            # Calculate mobile money behavior scores
            p2p_transfers = np.random.poisson(10)
            merchant_payments = np.random.poisson(15)
            bill_payments = np.random.poisson(8)
            airtime_purchases = np.random.poisson(5)
            savings_behavior = np.random.choice([1, 2, 3, 4, 5], p=[0.1, 0.2, 0.4, 0.2, 0.1])
            
            # Banking features
            account_age = max(1, np.random.normal(24, 12))
            bank_balance = monthly_income * np.random.uniform(0.5, 3.0)
            overdraft_usage = np.random.choice([0, 1], p=[0.7, 0.3])
            loan_history = max(0, np.random.normal(12, 8))
            payment_delays = np.random.poisson(1)
            savings_account = np.random.choice([0, 1], p=[0.3, 0.7])
            
            # Utility payments
            electricity_consistency = np.random.choice([1, 2, 3, 4, 5], p=[0.1, 0.1, 0.2, 0.4, 0.2])
            water_payments = np.random.choice([1, 2, 3, 4, 5], p=[0.1, 0.15, 0.25, 0.35, 0.15])
            internet_payments = np.random.choice([1, 2, 3, 4, 5], p=[0.2, 0.2, 0.3, 0.2, 0.1])
            rent_history = np.random.choice([1, 2, 3, 4, 5], p=[0.1, 0.1, 0.2, 0.4, 0.2])
            
            # Social economic factors
            region_index = np.random.choice([1, 2, 3, 4, 5], p=[0.15, 0.2, 0.3, 0.25, 0.1])
            urban_rural = np.random.choice([0, 1], p=[0.6, 0.4])  # Urban bias
            business_ownership = np.random.choice([0, 1], p=[0.8, 0.2])
            asset_score = np.random.choice([1, 2, 3, 4, 5], p=[0.2, 0.25, 0.3, 0.2, 0.05])
            
            # Combine features
            features = [
                age, monthly_income, employment_years, education_level, marital_status,
                mm_volume, mm_frequency, mm_balance, p2p_transfers, merchant_payments,
                bill_payments, airtime_purchases, savings_behavior,
                account_age, bank_balance, overdraft_usage, loan_history, payment_delays, savings_account,
                electricity_consistency, water_payments, internet_payments, rent_history,
                region_index, urban_rural, business_ownership, asset_score
            ]
            
            # Calculate credit score using weighted algorithm
            score = self._calculate_weighted_score({
                'monthly_income': monthly_income,
                'payment_delays': payment_delays,
                'mm_volume': mm_volume,
                'mm_frequency': mm_frequency,
                'savings_behavior': savings_behavior,
                'electricity_consistency': electricity_consistency,
                'account_age': account_age,
                'employment_years': employment_years,
                'education_level': education_level,
                'region_index': region_index
            })
            
            data.append(features)
            scores.append(score)
        
        return np.array(data), np.array(scores)
    
    def _calculate_weighted_score(self, factors: Dict) -> float:
        """
        Calculate credit score using regulatory-compliant weighting
        """
        # Payment history component (35%)
        payment_score = max(0, 100 - (factors['payment_delays'] * 10))
        
        # Mobile money behavior (25%)
        mm_score = min(100, (
            (factors['mm_volume'] / 100000) * 30 +
            (factors['mm_frequency'] / 50) * 30 +
            factors['savings_behavior'] * 20 +
            20  # Base score
        ))
        
        # Income stability (20%)
        income_score = min(100, (
            (factors['monthly_income'] / 500000) * 50 +
            (factors['employment_years'] / 10) * 30 +
            factors['education_level'] * 5 +
            15  # Base score
        ))
        
        # Account management (15%)
        account_score = min(100, (
            (factors['account_age'] / 60) * 50 +
            factors['electricity_consistency'] * 10 +
            30  # Base score
        ))
        
        # Regional factors (5%)
        regional_score = factors['region_index'] * 20
        
        # Weighted final score
        final_score = (
            payment_score * 0.35 +
            mm_score * 0.25 +
            income_score * 0.20 +
            account_score * 0.15 +
            regional_score * 0.05
        )
        
        # Scale to 300-850 range (BEAC standard)
        scaled_score = 300 + (final_score / 100) * 550
        return min(850, max(300, scaled_score))
    
    def train_model(self):
        """
        Train the ML model with synthetic data
        """
        logger.info("Generating training data...")
        X, y = self.create_synthetic_training_data(10000)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train ensemble model
        logger.info("Training ML model...")
        rf_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=15,
            random_state=42,
            n_jobs=-1
        )
        
        gb_model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )
        
        # Train both models
        rf_model.fit(X_train_scaled, y_train)
        gb_model.fit(X_train_scaled, y_train)
        
        # Create ensemble
        rf_pred = rf_model.predict(X_test_scaled)
        gb_pred = gb_model.predict(X_test_scaled)
        ensemble_pred = (rf_pred + gb_pred) / 2
        
        # Evaluate
        mae = mean_absolute_error(y_test, ensemble_pred)
        r2 = r2_score(y_test, ensemble_pred)
        
        logger.info(f"Model performance - MAE: {mae:.2f}, R²: {r2:.3f}")
        
        # Store the better performing model
        if r2 > 0.8:  # Good performance threshold
            self.model = {
                'rf': rf_model,
                'gb': gb_model,
                'ensemble_weight': 0.5
            }
            
            # Calculate feature importance
            feature_names = [
                'age', 'monthly_income', 'employment_years', 'education_level', 'marital_status',
                'mm_volume', 'mm_frequency', 'mm_balance', 'p2p_transfers', 'merchant_payments',
                'bill_payments', 'airtime_purchases', 'savings_behavior',
                'account_age', 'bank_balance', 'overdraft_usage', 'loan_history', 'payment_delays', 'savings_account',
                'electricity_consistency', 'water_payments', 'internet_payments', 'rent_history',
                'region_index', 'urban_rural', 'business_ownership', 'asset_score'
            ]
            
            self.feature_importance = dict(zip(
                feature_names, 
                rf_model.feature_importances_
            ))
            
            self.last_trained = datetime.now()
            logger.info("Model training completed successfully")
            
            # Save model
            self.save_model()
        else:
            logger.error("Model performance below threshold")
            raise ValueError("Model training failed - performance too low")
    
    def predict_credit_score(self, user_data: Dict) -> Dict:
        """
        Predict credit score using trained ML model
        """
        if not self.model:
            self.load_model()
            if not self.model:
                raise ValueError("No trained model available")
        
        # Prepare features
        features = self.prepare_features(user_data)
        features_scaled = self.scaler.transform(features)
        
        # Make ensemble prediction
        rf_pred = self.model['rf'].predict(features_scaled)[0]
        gb_pred = self.model['gb'].predict(features_scaled)[0]
        
        final_score = (rf_pred + gb_pred) / 2
        final_score = max(300, min(850, final_score))
        
        # Determine category
        if final_score >= 750:
            category = "Excellent"
        elif final_score >= 650:
            category = "Good"
        elif final_score >= 550:
            category = "Fair"
        else:
            category = "Poor"
        
        # Generate detailed breakdown
        breakdown = self._generate_score_breakdown(user_data, final_score)
        
        # Generate personalized recommendations
        recommendations = self._generate_recommendations(user_data, final_score, category)
        
        return {
            'score': int(final_score),
            'category': category,
            'breakdown': breakdown,
            'recommendations': recommendations,
            'confidence': min(95, max(70, 90 - abs(rf_pred - gb_pred) * 2)),
            'model_version': self.model_version,
            'prediction_date': datetime.now().isoformat()
        }
    
    def _generate_score_breakdown(self, user_data: Dict, score: float) -> Dict:
        """
        Generate detailed score breakdown
        """
        # Calculate component scores
        payment_component = min(100, max(0, 85 - user_data.get('payment_delays', 0) * 10))
        mobile_money_component = min(100, 
            (user_data.get('mobile_money', {}).get('transaction_volume_monthly', 50000) / 100000) * 80 + 20
        )
        income_component = min(100,
            (user_data.get('monthly_income', 150000) / 300000) * 80 + 20
        )
        utility_component = user_data.get('utilities', {}).get('electricity_consistency', 4) * 20
        
        return {
            'payment_history': {
                'score': int(payment_component),
                'weight': 35,
                'description': 'Payment History & Reliability'
            },
            'mobile_money': {
                'score': int(mobile_money_component),
                'weight': 25,
                'description': 'Mobile Money Usage Pattern'
            },
            'income_stability': {
                'score': int(income_component),
                'weight': 20,
                'description': 'Income Level & Employment'
            },
            'utility_payments': {
                'score': int(utility_component),
                'weight': 20,
                'description': 'Utility Bill Consistency'
            }
        }
    
    def _generate_recommendations(self, user_data: Dict, score: float, category: str) -> List[str]:
        """
        Generate personalized recommendations
        """
        recommendations = []
        
        if score < 550:
            recommendations.extend([
                "Focus on making all bill payments on time to build payment history",
                "Increase mobile money transaction frequency for better financial activity",
                "Consider opening a savings account to demonstrate financial responsibility"
            ])
        elif score < 650:
            recommendations.extend([
                "Maintain consistent utility bill payments to improve reliability score",
                "Increase mobile money savings to show better financial management",
                "Consider diversifying your financial activities"
            ])
        elif score < 750:
            recommendations.extend([
                "Continue excellent payment patterns to reach premium credit status",
                "Consider business financial products to enhance your profile",
                "Maintain consistent high mobile money usage patterns"
            ])
        else:
            recommendations.extend([
                "Congratulations! You have excellent credit. Consider premium financial products",
                "Your payment history is exemplary - maintain this pattern",
                "You qualify for the best interest rates and credit terms"
            ])
        
        # Add specific recommendations based on user data
        mm_data = user_data.get('mobile_money', {})
        if mm_data.get('transaction_volume_monthly', 0) < 30000:
            recommendations.append("Increase mobile money usage to demonstrate active financial engagement")
        
        if user_data.get('monthly_income', 0) < 200000:
            recommendations.append("Consider additional income sources to improve financial stability")
        
        return recommendations[:5]  # Limit to 5 recommendations
    
    def save_model(self, filepath: str = 'cameroon_credit_model.joblib'):
        """
        Save trained model to file
        """
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_importance': self.feature_importance,
            'model_version': self.model_version,
            'last_trained': self.last_trained,
            'regulatory_weights': self.regulatory_weights
        }
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str = 'cameroon_credit_model.joblib'):
        """
        Load trained model from file
        """
        try:
            model_data = joblib.load(filepath)
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.feature_importance = model_data['feature_importance']
            self.model_version = model_data['model_version']
            self.last_trained = model_data['last_trained']
            self.regulatory_weights = model_data['regulatory_weights']
            logger.info(f"Model loaded from {filepath}")
            return True
        except FileNotFoundError:
            logger.warning(f"No saved model found at {filepath}")
            return False

# Initialize and train model
if __name__ == "__main__":
    model = CameroonCreditMLModel()
    model.train_model()