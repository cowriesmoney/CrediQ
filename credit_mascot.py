"""
Credit Score Personality System with Animated Mascot
Creates engaging, educational financial guidance with personality-based interactions
"""

import json
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class PersonalityType(Enum):
    CAUTIOUS_SAVER = "cautious_saver"
    AMBITIOUS_BUILDER = "ambitious_builder"
    BALANCED_ACHIEVER = "balanced_achiever"
    RECOVERY_HERO = "recovery_hero"
    FINANCIAL_NINJA = "financial_ninja"

class MoodState(Enum):
    EXCITED = "excited"
    ENCOURAGING = "encouraging"
    CONCERNED = "concerned"
    PROUD = "proud"
    MOTIVATIONAL = "motivational"
    CELEBRATING = "celebrating"

@dataclass
class MascotPersonality:
    name: str
    personality_type: PersonalityType
    base_traits: List[str]
    catchphrases: List[str]
    motivational_quotes: List[str]
    celebration_messages: List[str]
    concern_messages: List[str]
    tips_style: str

class CrediQMascot:
    """
    Animated mascot system for CrediQ with dynamic personality
    """
    
    def __init__(self):
        self.personalities = self._initialize_personalities()
        self.current_personality = None
        self.mood_history = []
        self.interaction_count = 0
        
    def _initialize_personalities(self) -> Dict[PersonalityType, MascotPersonality]:
        """Initialize different mascot personalities"""
        return {
            PersonalityType.CAUTIOUS_SAVER: MascotPersonality(
                name="Sage the Owl",
                personality_type=PersonalityType.CAUTIOUS_SAVER,
                base_traits=["wise", "careful", "methodical", "protective"],
                catchphrases=[
                    "Slow and steady builds the best credit!",
                    "Every franc saved is a point earned!",
                    "Wisdom comes from consistent choices!",
                    "Let's build your credit fortress together!"
                ],
                motivational_quotes=[
                    "Your financial future is written one payment at a time.",
                    "Small steps today create giant leaps tomorrow.",
                    "Consistency is the mother of all credit scores!"
                ],
                celebration_messages=[
                    "Excellent! Your patience is paying off beautifully!",
                    "Look at that steady progress - I'm so proud!",
                    "Your disciplined approach is truly inspiring!"
                ],
                concern_messages=[
                    "Let's pause and review this together, shall we?",
                    "I see some areas where we can improve - no worries!",
                    "Every challenge is a learning opportunity!"
                ],
                tips_style="detailed_explanations"
            ),
            
            PersonalityType.AMBITIOUS_BUILDER: MascotPersonality(
                name="Flex the Lion",
                personality_type=PersonalityType.AMBITIOUS_BUILDER,
                base_traits=["confident", "goal-oriented", "energetic", "ambitious"],
                catchphrases=[
                    "Let's crush those credit goals!",
                    "Your score is about to ROAR!",
                    "Time to unleash your financial power!",
                    "Champions don't settle for average!"
                ],
                motivational_quotes=[
                    "Great credit scores are built by great dreamers!",
                    "Your ambition today shapes your opportunities tomorrow!",
                    "Elite credit status is within your reach!"
                ],
                celebration_messages=[
                    "BOOM! You're absolutely crushing it!",
                    "That's champion-level financial management!",
                    "Your score is roaring with success!"
                ],
                concern_messages=[
                    "Champions face setbacks too - let's strategize!",
                    "Time to channel that lion energy into a comeback!",
                    "Every champion has a comeback story!"
                ],
                tips_style="action_oriented"
            ),
            
            PersonalityType.BALANCED_ACHIEVER: MascotPersonality(
                name="Harmony the Elephant",
                personality_type=PersonalityType.BALANCED_ACHIEVER,
                base_traits=["balanced", "reliable", "steady", "thoughtful"],
                catchphrases=[
                    "Balance is the key to credit success!",
                    "Steady progress never goes out of style!",
                    "Let's find the perfect financial rhythm!",
                    "Harmony in habits, harmony in scores!"
                ],
                motivational_quotes=[
                    "Balance creates the strongest financial foundation.",
                    "Consistent progress trumps perfect moments.",
                    "Your steady approach is your greatest strength."
                ],
                celebration_messages=[
                    "Beautiful balance! Your approach is working perfectly!",
                    "This steady progress shows real financial maturity!",
                    "Your balanced strategy is paying dividends!"
                ],
                concern_messages=[
                    "Let's recalibrate and find our balance again.",
                    "Sometimes we need to adjust our approach - that's normal!",
                    "Together we'll restore your financial harmony."
                ],
                tips_style="balanced_approach"
            ),
            
            PersonalityType.RECOVERY_HERO: MascotPersonality(
                name="Phoenix the Eagle",
                personality_type=PersonalityType.RECOVERY_HERO,
                base_traits=["resilient", "inspiring", "determined", "supportive"],
                catchphrases=[
                    "Every setback is a setup for a comeback!",
                    "You're stronger than any credit challenge!",
                    "Rise up - your best days are ahead!",
                    "Phoenix rising to financial freedom!"
                ],
                motivational_quotes=[
                    "From every financial ashes, a stronger you emerges.",
                    "Your recovery story will inspire others.",
                    "The best time to plant a tree was yesterday. The second best time is now."
                ],
                celebration_messages=[
                    "YES! Look at this incredible transformation!",
                    "Your resilience is absolutely inspiring!",
                    "This comeback story is legendary!"
                ],
                concern_messages=[
                    "Recovery has ups and downs - you've got this!",
                    "Every hero faces challenges - that's what makes them heroes!",
                    "Your strength has carried you this far - it will carry you further!"
                ],
                tips_style="encouraging_recovery"
            ),
            
            PersonalityType.FINANCIAL_NINJA: MascotPersonality(
                name="Stealth the Panther",
                personality_type=PersonalityType.FINANCIAL_NINJA,
                base_traits=["strategic", "precise", "efficient", "skilled"],
                catchphrases=[
                    "Precision and strategy = credit mastery!",
                    "Every move calculated, every point earned!",
                    "Silent but deadly... to debt!",
                    "Financial stealth mode: ACTIVATED!"
                ],
                motivational_quotes=[
                    "Master your money before it masters you.",
                    "Precision in payments, perfection in scores.",
                    "The way of the financial ninja: swift, silent, successful."
                ],
                celebration_messages=[
                    "Flawless execution! True ninja mastery!",
                    "Your strategic precision is paying off!",
                    "Stealth level: EXPERT ACHIEVED!"
                ],
                concern_messages=[
                    "Time to sharpen our financial weapons!",
                    "Every ninja needs to recalibrate their strategy sometimes.",
                    "Let's channel this into ninja-level focus!"
                ],
                tips_style="strategic_tactical"
            )
        }
    
    def assign_personality(self, user_data: Dict, score_history: List[Dict]) -> PersonalityType:
        """Assign personality based on user behavior and preferences"""
        
        # Analyze user patterns
        if not score_history:
            # Default for new users
            return PersonalityType.BALANCED_ACHIEVER
        
        latest_score = score_history[0].get('score', 500)
        score_trend = self._calculate_score_trend(score_history)
        consistency = self._calculate_consistency(score_history)
        
        # Decision logic
        if latest_score < 500 and score_trend > 0:
            return PersonalityType.RECOVERY_HERO
        elif latest_score >= 750:
            return PersonalityType.FINANCIAL_NINJA
        elif latest_score >= 650 and consistency > 0.8:
            return PersonalityType.CAUTIOUS_SAVER
        elif score_trend > 20:  # Rapidly improving
            return PersonalityType.AMBITIOUS_BUILDER
        else:
            return PersonalityType.BALANCED_ACHIEVER
    
    def _calculate_score_trend(self, history: List[Dict]) -> float:
        """Calculate score improvement trend"""
        if len(history) < 2:
            return 0
        
        recent_scores = [h.get('score', 0) for h in history[:3]]
        if len(recent_scores) < 2:
            return 0
        
        return recent_scores[0] - recent_scores[-1]
    
    def _calculate_consistency(self, history: List[Dict]) -> float:
        """Calculate payment consistency score"""
        if len(history) < 3:
            return 0.5
        
        payment_scores = [h.get('breakdown', {}).get('payment_history', {}).get('score', 50) 
                         for h in history[:5]]
        
        if not payment_scores:
            return 0.5
        
        avg_score = sum(payment_scores) / len(payment_scores)
        variance = sum((score - avg_score) ** 2 for score in payment_scores) / len(payment_scores)
        
        return max(0, min(1, 1 - (variance / 1000)))  # Normalize variance
    
    def get_personality_response(self, context: str, user_score: int, 
                               score_change: float = 0, user_data: Dict = None) -> Dict:
        """Generate personality-appropriate response"""
        
        if not self.current_personality:
            return {"error": "No personality assigned"}
        
        personality = self.personalities[self.current_personality]
        mood = self._determine_mood(user_score, score_change, context)
        
        response = {
            "mascot_name": personality.name,
            "personality_type": personality.personality_type.value,
            "mood": mood.value,
            "message": self._generate_message(personality, mood, context, user_score, score_change),
            "animation": self._get_animation_directive(mood, personality.personality_type),
            "tips": self._generate_personalized_tips(personality, user_score, user_data),
            "encouragement": self._get_encouragement_level(user_score, score_change),
            "next_goal": self._suggest_next_goal(user_score, personality),
            "celebration_level": self._get_celebration_level(score_change),
            "interaction_id": self.interaction_count
        }
        
        self.interaction_count += 1
        self.mood_history.append(mood)
        
        return response
    
    def _determine_mood(self, score: int, score_change: float, context: str) -> MoodState:
        """Determine mascot's current mood"""
        
        if score_change > 20:
            return MoodState.CELEBRATING
        elif score_change > 5:
            return MoodState.EXCITED
        elif score >= 700:
            return MoodState.PROUD
        elif score < 500:
            return MoodState.CONCERNED
        elif context in ['first_visit', 'new_calculation']:
            return MoodState.ENCOURAGING
        else:
            return MoodState.MOTIVATIONAL
    
    def _generate_message(self, personality: MascotPersonality, mood: MoodState, 
                         context: str, score: int, score_change: float) -> str:
        """Generate contextual message"""
        
        base_message = ""
        
        # Start with mood-appropriate greeting
        if mood == MoodState.CELEBRATING:
            base_message = random.choice(personality.celebration_messages)
        elif mood == MoodState.CONCERNED:
            base_message = random.choice(personality.concern_messages)
        else:
            base_message = random.choice(personality.catchphrases)
        
        # Add score-specific context
        if score >= 750:
            context_msg = " You're in the elite credit zone - absolutely magnificent!"
        elif score >= 650:
            context_msg = " Your credit health is looking strong and steady!"
        elif score >= 550:
            context_msg = " We're making solid progress together!"
        else:
            context_msg = " Every step forward is a victory worth celebrating!"
        
        # Add personality-specific motivation
        motivation = random.choice(personality.motivational_quotes)
        
        return f"{base_message}{context_msg} {motivation}"
    
    def _get_animation_directive(self, mood: MoodState, personality_type: PersonalityType) -> Dict:
        """Get animation instructions for the mascot"""
        
        base_animations = {
            MoodState.CELEBRATING: {
                "type": "celebration",
                "actions": ["jump", "sparkle", "dance"],
                "duration": 3000,
                "intensity": "high"
            },
            MoodState.EXCITED: {
                "type": "excitement",
                "actions": ["bounce", "glow", "thumbs_up"],
                "duration": 2000,
                "intensity": "medium"
            },
            MoodState.PROUD: {
                "type": "pride",
                "actions": ["chest_out", "smile", "nod"],
                "duration": 2000,
                "intensity": "medium"
            },
            MoodState.CONCERNED: {
                "type": "concern",
                "actions": ["think", "gentle_gesture", "reassuring_smile"],
                "duration": 2500,
                "intensity": "low"
            },
            MoodState.ENCOURAGING: {
                "type": "encouragement",
                "actions": ["wave", "point_forward", "smile"],
                "duration": 2000,
                "intensity": "medium"
            },
            MoodState.MOTIVATIONAL: {
                "type": "motivation",
                "actions": ["flex", "determined_look", "fist_pump"],
                "duration": 2000,
                "intensity": "medium"
            }
        }
        
        animation = base_animations.get(mood, base_animations[MoodState.ENCOURAGING])
        
        # Add personality-specific touches
        personality_effects = {
            PersonalityType.CAUTIOUS_SAVER: {"style": "gentle", "speed": "slow"},
            PersonalityType.AMBITIOUS_BUILDER: {"style": "bold", "speed": "fast"},
            PersonalityType.BALANCED_ACHIEVER: {"style": "smooth", "speed": "medium"},
            PersonalityType.RECOVERY_HERO: {"style": "inspiring", "speed": "medium"},
            PersonalityType.FINANCIAL_NINJA: {"style": "precise", "speed": "quick"}
        }
        
        animation.update(personality_effects.get(personality_type, {"style": "friendly", "speed": "medium"}))
        
        return animation
    
    def _generate_personalized_tips(self, personality: MascotPersonality, 
                                  score: int, user_data: Dict = None) -> List[str]:
        """Generate personality-appropriate financial tips"""
        
        tips_pool = {
            "detailed_explanations": [
                "Consider setting up automatic bill payments to ensure consistency",
                "Review your mobile money transaction patterns for optimization opportunities",
                "Maintain a buffer of 20% of your monthly income in savings",
                "Document all your financial improvements for future reference"
            ],
            "action_oriented": [
                "BOOST your score by increasing mobile money activity this month!",
                "ATTACK late payments with automated reminders!",
                "DOMINATE your debt by paying more than the minimum!",
                "ACCELERATE progress with bi-weekly instead of monthly payments!"
            ],
            "balanced_approach": [
                "Balance saving and spending by following the 50/30/20 rule",
                "Maintain steady payment patterns while gradually increasing amounts",
                "Diversify your financial activities across different platforms",
                "Create a harmonious mix of short-term and long-term financial goals"
            ],
            "encouraging_recovery": [
                "Every on-time payment is rebuilding your financial foundation",
                "Focus on small, achievable goals that build momentum",
                "Your past doesn't define your financial future",
                "Celebrate every improvement, no matter how small"
            ],
            "strategic_tactical": [
                "Execute payments 2-3 days before due dates for maximum impact",
                "Deploy the debt avalanche method for optimal interest savings",
                "Strategically time large purchases to minimize credit utilization",
                "Monitor your credit factors weekly for tactical adjustments"
            ]
        }
        
        base_tips = tips_pool.get(personality.tips_style, tips_pool["balanced_approach"])
        
        # Add score-specific tips
        if score < 550:
            score_tips = [
                "Focus on payment consistency above all else",
                "Start with small, manageable financial commitments"
            ]
        elif score < 650:
            score_tips = [
                "Increase mobile money transaction diversity",
                "Consider additional income verification steps"
            ]
        else:
            score_tips = [
                "Explore premium financial products to enhance your profile",
                "Mentor others in your financial journey"
            ]
        
        combined_tips = base_tips + score_tips
        return random.sample(combined_tips, min(3, len(combined_tips)))
    
    def _suggest_next_goal(self, current_score: int, personality: MascotPersonality) -> Dict:
        """Suggest next achievable goal"""
        
        if current_score < 500:
            target_score = 550
            timeframe = "3-4 months"
            focus_area = "payment consistency"
        elif current_score < 600:
            target_score = 650
            timeframe = "2-3 months"
            focus_area = "mobile money optimization"
        elif current_score < 700:
            target_score = 750
            timeframe = "2-4 months"
            focus_area = "financial diversification"
        else:
            target_score = 850
            timeframe = "4-6 months"
            focus_area = "credit excellence"
        
        personality_goal_styles = {
            PersonalityType.CAUTIOUS_SAVER: "Steadily build toward",
            PersonalityType.AMBITIOUS_BUILDER: "Aggressively target",
            PersonalityType.BALANCED_ACHIEVER: "Systematically reach",
            PersonalityType.RECOVERY_HERO: "Rise up and achieve",
            PersonalityType.FINANCIAL_NINJA: "Strategically attain"
        }
        
        action_phrase = personality_goal_styles.get(
            personality.personality_type, 
            "Work toward"
        )
        
        return {
            "target_score": target_score,
            "current_score": current_score,
            "points_needed": target_score - current_score,
            "timeframe": timeframe,
            "focus_area": focus_area,
            "action_phrase": action_phrase,
            "motivation": f"{action_phrase} {target_score} points by focusing on {focus_area}!"
        }
    
    def _get_encouragement_level(self, score: int, score_change: float) -> str:
        """Determine level of encouragement needed"""
        
        if score_change > 10:
            return "celebration"
        elif score_change > 0:
            return "positive_reinforcement"
        elif score >= 650:
            return "maintain_momentum"
        elif score >= 500:
            return "gentle_motivation"
        else:
            return "strong_support"
    
    def _get_celebration_level(self, score_change: float) -> int:
        """Get celebration intensity (0-10)"""
        
        if score_change > 50:
            return 10  # Major breakthrough
        elif score_change > 20:
            return 8   # Significant improvement
        elif score_change > 10:
            return 6   # Good progress
        elif score_change > 0:
            return 4   # Positive movement
        else:
            return 2   # Encouragement
    
    def get_daily_check_in(self, user_score: int, days_since_last_activity: int) -> Dict:
        """Generate daily check-in message"""
        
        if not self.current_personality:
            return {"error": "No personality assigned"}
        
        personality = self.personalities[self.current_personality]
        
        if days_since_last_activity == 0:
            message = f"Welcome back! {random.choice(personality.catchphrases)}"
            mood = MoodState.ENCOURAGING
        elif days_since_last_activity <= 3:
            message = "Great to see you staying active with your credit journey!"
            mood = MoodState.PROUD
        elif days_since_last_activity <= 7:
            message = "Your credit score misses you! Let's check in together."
            mood = MoodState.ENCOURAGING
        else:
            message = "I've been thinking about your financial goals - let's reconnect!"
            mood = MoodState.MOTIVATIONAL
        
        return {
            "mascot_name": personality.name,
            "message": message,
            "mood": mood.value,
            "daily_tip": random.choice(self._generate_personalized_tips(personality, user_score)),
            "animation": self._get_animation_directive(mood, personality.personality_type)
        }
    
    def set_current_personality(self, personality_type: PersonalityType):
        """Set the current active personality"""
        self.current_personality = personality_type
    
    def get_personality_info(self, personality_type: PersonalityType) -> Dict:
        """Get information about a specific personality"""
        personality = self.personalities[personality_type]
        return {
            "name": personality.name,
            "type": personality.personality_type.value,
            "traits": personality.base_traits,
            "style": personality.tips_style,
            "sample_catchphrase": random.choice(personality.catchphrases)
        }