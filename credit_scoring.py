"""
Credit scoring engine for CrediQ - Cameroon-specific calculations
"""

import json
from typing import Dict, List, Tuple

def calculate_credit_score(data: Dict) -> Tuple[int, str, Dict, List[str]]:
    """
    Calculate credit score based on Cameroon-specific factors
    Returns: (score, category, breakdown, recommendations)
    """
    
    # Score weights for Cameroon market
    weights = {
        'payment_history': 25,      # 25% - Most important
        'mobile_money': 20,         # 20% - High in Cameroon
        'utility_bills': 15,        # 15% - ENEO, CAMWATER payments
        'income_stability': 15,     # 15% - Monthly income consistency
        'rent_payments': 10,        # 10% - Housing payment history
        'current_loans': 5,         # 5% - Existing debt burden
        'crtv_payments': 5,         # 5% - CRTV license payments
        'savings': 5               # 5% - Savings behavior
    }
    
    scores = {}
    
    # Payment History (25%)
    payment_mapping = {
        'always_on_time': 100,
        'occasionally_late': 70,
        'often_late': 30
    }
    scores['payment_history'] = payment_mapping.get(data['loan_repayment_history'], 50)
    
    # Mobile Money Usage (20%)
    mobile_mapping = {
        'high': 100,
        'medium': 75,
        'low': 40
    }
    scores['mobile_money'] = mobile_mapping.get(data['mobile_money_usage'], 40)
    
    # Utility Bills (15%)
    utility_mapping = {
        'always': 100,
        'sometimes': 60,
        'rarely': 20
    }
    scores['utility_bills'] = utility_mapping.get(data['utility_bill_consistency'], 20)
    
    # Income Stability (15%)
    monthly_income = float(data['monthly_income'])
    if monthly_income >= 500000:  # 500k XAF
        income_score = 100
    elif monthly_income >= 300000:  # 300k XAF
        income_score = 80
    elif monthly_income >= 150000:  # 150k XAF
        income_score = 60
    elif monthly_income >= 75000:   # 75k XAF
        income_score = 40
    else:
        income_score = 20
    scores['income_stability'] = income_score
    
    # Rent Payments (10%)
    rent_mapping = {
        'always_on_time': 100,
        'occasionally_late': 60,
        'often_late': 20,
        'no_rent': 70  # Neutral if owns home
    }
    scores['rent_payments'] = rent_mapping.get(data['rent_payment_consistency'], 50)
    
    # Current Loans (5%)
    loans_mapping = {
        'no_loans': 100,
        'one_loan': 80,
        'multiple_loans': 50,
        'struggling': 10
    }
    scores['current_loans'] = loans_mapping.get(data['current_loans'], 50)
    
    # CRTV Payments (5%)
    crtv_mapping = {
        'always_current': 100,
        'usually_paid': 75,
        'irregular': 40,
        'not_applicable': 70
    }
    scores['crtv_payments'] = crtv_mapping.get(data['crtv_payment_consistency'], 50)
    
    # Savings (5%)
    savings_mapping = {
        'monthly': 100,
        'occasionally': 70,
        'rarely': 40,
        'no_savings': 10
    }
    scores['savings'] = savings_mapping.get(data['savings_frequency'], 10)
    
    # Calculate weighted score
    total_score = 0
    breakdown = {}
    
    for factor, weight in weights.items():
        factor_score = scores[factor]
        weighted_score = (factor_score * weight) / 100
        total_score += weighted_score
        breakdown[factor] = round(weighted_score, 1)
    
    # Scale to 300-850 range (FICO-like)
    final_score = int(300 + (total_score * 5.5))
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
    
    # Generate recommendations
    recommendations = generate_recommendations(scores, monthly_income, final_score)
    
    return final_score, category, breakdown, recommendations

def generate_recommendations(scores: Dict, monthly_income: float, final_score: int) -> List[str]:
    """Generate personalized recommendations based on score factors"""
    recommendations = []
    
    # Payment history recommendations
    if scores['payment_history'] < 80:
        recommendations.append("Set up automatic payments for all loans and bills to improve payment history")
        recommendations.append("Consider using mobile money scheduled payments for consistency")
    
    # Mobile money recommendations
    if scores['mobile_money'] < 80:
        recommendations.append("Increase MTN Mobile Money or Orange Money usage for daily transactions")
        recommendations.append("Use mobile money for utility payments to build transaction history")
    
    # Utility bills recommendations
    if scores['utility_bills'] < 80:
        recommendations.append("Ensure ENEO and CAMWATER bills are paid on time every month")
        recommendations.append("Set up direct debit for utility payments if available")
    
    # Income recommendations
    if scores['income_stability'] < 70:
        recommendations.append("Work on stabilizing monthly income through consistent employment")
        if monthly_income < 200000:
            recommendations.append("Consider additional income sources to reach 200,000 XAF monthly")
    
    # Rent recommendations
    if scores['rent_payments'] < 80:
        recommendations.append("Maintain consistent rent payments or work toward homeownership")
    
    # Loan recommendations
    if scores['current_loans'] < 60:
        recommendations.append("Focus on paying down existing loans before taking new credit")
        recommendations.append("Consider debt consolidation if managing multiple loans")
    
    # CRTV recommendations
    if scores['crtv_payments'] < 80:
        recommendations.append("Keep CRTV license payments current to maintain good standing")
    
    # Savings recommendations
    if scores['savings'] < 70:
        recommendations.append("Start a monthly savings habit, even with small amounts")
        recommendations.append("Aim to save at least 10% of monthly income")
    
    # Overall score recommendations
    if final_score < 600:
        recommendations.append("Focus on payment consistency as your top priority")
        recommendations.append("Consider meeting with a financial advisor for personalized guidance")
    elif final_score < 700:
        recommendations.append("You're on the right track - maintain current good habits")
        recommendations.append("Look for opportunities to increase savings and income")
    else:
        recommendations.append("Excellent credit profile - maintain these habits")
        recommendations.append("Consider exploring investment opportunities")
    
    return recommendations[:6]  # Limit to 6 key recommendations

def simulate_growth(current_score: int, selected_actions: List[str], timeframe_months: int = 24) -> Dict:
    """Simulate credit score growth based on improvement actions"""
    
    action_impacts = {
        'payment_history': {'impact': 45 if current_score < 650 else 25, 'months': 3},
        'mobile_money': {'impact': 20, 'months': 2},
        'utility_bills': {'impact': 35, 'months': 2},
        'income_stability': {'impact': 30, 'months': 9},
        'savings': {'impact': 25, 'months': 18},
        'debt_reduction': {'impact': 50 if current_score < 600 else 30, 'months': 12}
    }
    
    # Timeline projections
    timeline = [0, 1, 3, 6, 12, 24]
    projected_scores = {}
    
    for month in timeline:
        cumulative_gain = 0
        
        for action_id in selected_actions:
            if action_id in action_impacts:
                action = action_impacts[action_id]
                
                if month >= action['months']:
                    # Full impact achieved
                    cumulative_gain += action['impact']
                elif month > 0:
                    # Partial impact based on time elapsed
                    progress_ratio = month / action['months']
                    cumulative_gain += action['impact'] * progress_ratio * 0.7
        
        # Apply diminishing returns for very high scores
        if current_score + cumulative_gain > 800:
            cumulative_gain *= 0.8
        
        projected_score = min(850, max(300, current_score + cumulative_gain))
        projected_scores[f"{month}_months"] = round(projected_score)
    
    # Generate action details
    selected_action_details = []
    for action_id in selected_actions:
        if action_id in action_impacts:
            action = action_impacts[action_id]
            action_names = {
                'payment_history': 'Improve Payment History',
                'mobile_money': 'Increase Mobile Money Usage',
                'utility_bills': 'Pay Utility Bills Consistently',
                'income_stability': 'Stabilize Income Sources',
                'savings': 'Build Emergency Savings',
                'debt_reduction': 'Reduce Outstanding Debt'
            }
            
            selected_action_details.append({
                'id': action_id,
                'name': action_names.get(action_id, action_id.title()),
                'impact': action['impact'],
                'timeline_months': action['months']
            })
    
    # Generate personalized recommendations
    recommendations = []
    if current_score < 600:
        recommendations.extend([
            {'type': 'urgent', 'title': 'Focus on Payment History', 'description': 'Establish consistent payment patterns'},
            {'type': 'quick_win', 'title': 'Clear Outstanding Bills', 'description': 'Pay overdue utility or mobile money bills'}
        ])
    elif current_score < 700:
        recommendations.extend([
            {'type': 'improvement', 'title': 'Diversify Credit Types', 'description': 'Consider different types of credit accounts'},
            {'type': 'stability', 'title': 'Build Savings Habits', 'description': 'Save regularly to show financial stability'}
        ])
    else:
        recommendations.extend([
            {'type': 'optimization', 'title': 'Maintain Excellence', 'description': 'Continue current practices and avoid new debt'},
            {'type': 'growth', 'title': 'Long-term Planning', 'description': 'Focus on financial goals and investments'}
        ])
    
    return {
        'current_score': current_score,
        'projected_scores': projected_scores,
        'total_improvement': projected_scores['24_months'] - current_score,
        'selected_actions': selected_action_details,
        'recommendations': recommendations
    }