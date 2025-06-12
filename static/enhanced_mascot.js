/**
 * Enhanced Mascot System with Animated Personalities
 * Provides interactive, animated credit score guidance
 */

class EnhancedMascot {
    constructor() {
        this.currentPersonality = null;
        this.animationQueue = [];
        this.isAnimating = false;
        this.mascotContainer = null;
        this.speechBubble = null;
        this.personalities = this.initializePersonalities();
        this.animationFrameId = null;
        
        this.init();
    }

    init() {
        this.createMascotContainer();
        this.createSpeechBubble();
        this.bindEvents();
    }

    initializePersonalities() {
        return {
            cautious_saver: {
                name: "Sage the Owl",
                avatar: "🦉",
                colors: { primary: "#4F46E5", secondary: "#E0E7FF", accent: "#6366F1" },
                animations: {
                    idle: "gentle-bob",
                    excited: "wing-flutter",
                    thinking: "head-tilt",
                    celebrating: "wise-nod"
                }
            },
            ambitious_builder: {
                name: "Flex the Lion",
                avatar: "🦁",
                colors: { primary: "#EF4444", secondary: "#FEE2E2", accent: "#F87171" },
                animations: {
                    idle: "confident-stance",
                    excited: "roar-celebration",
                    thinking: "strategic-pace",
                    celebrating: "victory-pose"
                }
            },
            balanced_achiever: {
                name: "Harmony the Elephant",
                avatar: "🐘",
                colors: { primary: "#059669", secondary: "#D1FAE5", accent: "#34D399" },
                animations: {
                    idle: "steady-sway",
                    excited: "trunk-wave",
                    thinking: "thoughtful-pause",
                    celebrating: "balanced-dance"
                }
            },
            recovery_hero: {
                name: "Phoenix the Eagle",
                avatar: "🦅",
                colors: { primary: "#F59E0B", secondary: "#FEF3C7", accent: "#FBBF24" },
                animations: {
                    idle: "inspiring-hover",
                    excited: "soaring-flight",
                    thinking: "determined-focus",
                    celebrating: "triumphant-rise"
                }
            },
            financial_ninja: {
                name: "Stealth the Panther",
                avatar: "🐾",
                colors: { primary: "#6B7280", secondary: "#F3F4F6", accent: "#9CA3AF" },
                animations: {
                    idle: "stealth-crouch",
                    excited: "ninja-strike",
                    thinking: "tactical-analysis",
                    celebrating: "shadow-victory"
                }
            }
        };
    }

    createMascotContainer() {
        this.mascotContainer = document.createElement('div');
        this.mascotContainer.id = 'mascot-container';
        this.mascotContainer.className = 'mascot-container';
        
        this.mascotContainer.innerHTML = `
            <div class="mascot-avatar" id="mascot-avatar">
                <div class="avatar-body"></div>
                <div class="avatar-face"></div>
                <div class="avatar-accessories"></div>
            </div>
            <div class="mascot-mood-indicator" id="mood-indicator"></div>
            <div class="mascot-interaction-area" id="interaction-area">
                <button class="mascot-chat-btn" id="chat-btn">💬</button>
                <button class="mascot-tip-btn" id="tip-btn">💡</button>
            </div>
        `;
        
        document.body.appendChild(this.mascotContainer);
    }

    createSpeechBubble() {
        this.speechBubble = document.createElement('div');
        this.speechBubble.id = 'mascot-speech';
        this.speechBubble.className = 'mascot-speech-bubble hidden';
        
        this.speechBubble.innerHTML = `
            <div class="speech-content">
                <div class="speech-header">
                    <span class="mascot-name"></span>
                    <button class="close-speech">×</button>
                </div>
                <div class="speech-message"></div>
                <div class="speech-tips"></div>
                <div class="speech-actions">
                    <button class="action-btn primary" id="next-goal-btn">Next Goal</button>
                    <button class="action-btn secondary" id="more-tips-btn">More Tips</button>
                </div>
            </div>
            <div class="speech-tail"></div>
        `;
        
        document.body.appendChild(this.speechBubble);
    }

    bindEvents() {
        // Chat button
        document.getElementById('chat-btn')?.addEventListener('click', () => {
            this.showDailyCheckin();
        });

        // Tips button
        document.getElementById('tip-btn')?.addEventListener('click', () => {
            this.showRandomTip();
        });

        // Close speech bubble
        document.querySelector('.close-speech')?.addEventListener('click', () => {
            this.hideSpeechBubble();
        });

        // Action buttons
        document.getElementById('next-goal-btn')?.addEventListener('click', () => {
            this.showNextGoal();
        });

        document.getElementById('more-tips-btn')?.addEventListener('click', () => {
            this.showMoreTips();
        });

        // Mascot click interaction
        document.getElementById('mascot-avatar')?.addEventListener('click', () => {
            this.playRandomAnimation();
        });
    }

    setPersonality(personalityType, personalityData) {
        this.currentPersonality = {
            type: personalityType,
            ...this.personalities[personalityType],
            ...personalityData
        };
        
        this.updateMascotAppearance();
        this.updateMascotColors();
    }

    updateMascotAppearance() {
        if (!this.currentPersonality) return;

        const avatar = document.getElementById('mascot-avatar');
        const avatarBody = avatar.querySelector('.avatar-body');
        const avatarFace = avatar.querySelector('.avatar-face');

        // Set avatar emoji/character
        avatarFace.textContent = this.currentPersonality.avatar;
        avatarFace.style.fontSize = '3rem';

        // Apply personality-specific styling
        avatar.className = `mascot-avatar ${this.currentPersonality.type}`;
        
        // Add personality traits to body
        avatarBody.className = `avatar-body ${this.currentPersonality.type}-body`;
    }

    updateMascotColors() {
        if (!this.currentPersonality) return;

        const colors = this.currentPersonality.colors;
        const root = document.documentElement;

        root.style.setProperty('--mascot-primary', colors.primary);
        root.style.setProperty('--mascot-secondary', colors.secondary);
        root.style.setProperty('--mascot-accent', colors.accent);
    }

    showMascotResponse(response) {
        if (!response || !response.mascot_name) return;

        this.setPersonality(response.personality_type, {
            name: response.mascot_name
        });

        this.displaySpeechBubble({
            name: response.mascot_name,
            message: response.message,
            tips: response.tips || [],
            nextGoal: response.next_goal,
            mood: response.mood
        });

        this.playAnimation(response.animation);
        this.updateMoodIndicator(response.mood);
    }

    displaySpeechBubble(content) {
        const bubble = this.speechBubble;
        const nameElement = bubble.querySelector('.mascot-name');
        const messageElement = bubble.querySelector('.speech-message');
        const tipsElement = bubble.querySelector('.speech-tips');

        nameElement.textContent = content.name;
        messageElement.textContent = content.message;

        // Display tips
        if (content.tips && content.tips.length > 0) {
            tipsElement.innerHTML = `
                <h4>💡 Personalized Tips:</h4>
                <ul>
                    ${content.tips.map(tip => `<li>${tip}</li>`).join('')}
                </ul>
            `;
        } else {
            tipsElement.innerHTML = '';
        }

        // Store next goal data
        if (content.nextGoal) {
            document.getElementById('next-goal-btn').dataset.goal = JSON.stringify(content.nextGoal);
        }

        this.showSpeechBubble();
    }

    showSpeechBubble() {
        this.speechBubble.classList.remove('hidden');
        this.speechBubble.classList.add('show');
        
        // Position bubble relative to mascot
        this.positionSpeechBubble();
        
        // Auto-hide after 10 seconds
        setTimeout(() => {
            if (this.speechBubble.classList.contains('show')) {
                this.hideSpeechBubble();
            }
        }, 10000);
    }

    hideSpeechBubble() {
        this.speechBubble.classList.remove('show');
        this.speechBubble.classList.add('hidden');
    }

    positionSpeechBubble() {
        const mascotRect = this.mascotContainer.getBoundingClientRect();
        const bubbleWidth = 320;
        const bubbleHeight = 200;

        let left = mascotRect.right + 20;
        let top = mascotRect.top - 50;

        // Adjust if bubble goes off screen
        if (left + bubbleWidth > window.innerWidth) {
            left = mascotRect.left - bubbleWidth - 20;
        }

        if (top < 20) {
            top = 20;
        }

        this.speechBubble.style.left = `${left}px`;
        this.speechBubble.style.top = `${top}px`;
    }

    playAnimation(animationConfig) {
        if (!animationConfig || this.isAnimating) return;

        this.isAnimating = true;
        const avatar = document.getElementById('mascot-avatar');
        
        // Clear existing animations
        avatar.classList.remove(...Array.from(avatar.classList).filter(c => c.startsWith('anim-')));
        
        // Apply new animation
        const animationClass = `anim-${animationConfig.type}`;
        avatar.classList.add(animationClass);
        
        // Set animation properties
        if (animationConfig.duration) {
            avatar.style.animationDuration = `${animationConfig.duration}ms`;
        }
        
        if (animationConfig.intensity) {
            avatar.dataset.intensity = animationConfig.intensity;
        }

        // Clean up after animation
        setTimeout(() => {
            avatar.classList.remove(animationClass);
            this.isAnimating = false;
            
            // Return to idle animation
            this.playIdleAnimation();
        }, animationConfig.duration || 2000);
    }

    playIdleAnimation() {
        if (!this.currentPersonality || this.isAnimating) return;
        
        const avatar = document.getElementById('mascot-avatar');
        const idleAnimation = this.currentPersonality.animations.idle;
        
        avatar.classList.add(`anim-${idleAnimation}`);
    }

    playRandomAnimation() {
        if (!this.currentPersonality) return;

        const animations = Object.values(this.currentPersonality.animations);
        const randomAnimation = animations[Math.floor(Math.random() * animations.length)];
        
        this.playAnimation({
            type: randomAnimation,
            duration: 1500,
            intensity: 'medium'
        });
    }

    updateMoodIndicator(mood) {
        const indicator = document.getElementById('mood-indicator');
        if (!indicator) return;

        const moodEmojis = {
            excited: '🎉',
            encouraging: '👍',
            concerned: '🤔',
            proud: '😊',
            motivational: '💪',
            celebrating: '🎊'
        };

        const moodColors = {
            excited: '#10B981',
            encouraging: '#3B82F6',
            concerned: '#F59E0B',
            proud: '#8B5CF6',
            motivational: '#EF4444',
            celebrating: '#EC4899'
        };

        indicator.textContent = moodEmojis[mood] || '😐';
        indicator.style.backgroundColor = moodColors[mood] || '#6B7280';
        
        // Add pulse animation for active moods
        indicator.classList.remove('pulse');
        if (['excited', 'celebrating', 'motivational'].includes(mood)) {
            indicator.classList.add('pulse');
        }
    }

    async showDailyCheckin() {
        try {
            const response = await fetch('/api/mascot/daily-checkin', {
                headers: {
                    'Authorization': `Bearer ${localStorage.getItem('access_token')}`
                }
            });

            if (response.ok) {
                const data = await response.json();
                this.showMascotResponse(data.daily_message);
            }
        } catch (error) {
            console.error('Failed to get daily checkin:', error);
            this.showFallbackMessage();
        }
    }

    showRandomTip() {
        const tips = [
            "Set up automatic payments to never miss a due date!",
            "Use mobile money regularly to show active financial engagement.",
            "Keep your utility bills consistent to build trust.",
            "Monitor your credit score monthly to track progress.",
            "Build an emergency fund of 3-6 months expenses."
        ];

        const randomTip = tips[Math.floor(Math.random() * tips.length)];
        
        this.displaySpeechBubble({
            name: this.currentPersonality?.name || "CrediQ Assistant",
            message: randomTip,
            tips: []
        });

        this.playAnimation({
            type: 'excited',
            duration: 2000,
            intensity: 'medium'
        });
    }

    showNextGoal() {
        const goalButton = document.getElementById('next-goal-btn');
        const goalData = goalButton.dataset.goal;
        
        if (goalData) {
            try {
                const goal = JSON.parse(goalData);
                const message = `${goal.action_phrase} ${goal.target_score} points! Focus on ${goal.focus_area} over the next ${goal.timeframe}.`;
                
                this.displaySpeechBubble({
                    name: this.currentPersonality?.name || "CrediQ Assistant",
                    message: message,
                    tips: [`You need ${goal.points_needed} more points to reach your goal!`]
                });
            } catch (error) {
                console.error('Failed to parse goal data:', error);
            }
        }
    }

    showMoreTips() {
        const categoryTips = {
            payment_history: [
                "Set up automatic bill payments",
                "Pay bills 2-3 days before due date",
                "Never skip minimum payments"
            ],
            mobile_money: [
                "Use mobile money for regular transactions",
                "Maintain consistent transaction patterns",
                "Keep some balance in your mobile money account"
            ],
            income_stability: [
                "Document your income sources",
                "Consider additional income streams",
                "Maintain employment records"
            ]
        };

        const allTips = Object.values(categoryTips).flat();
        const randomTips = allTips.sort(() => 0.5 - Math.random()).slice(0, 3);

        this.displaySpeechBubble({
            name: this.currentPersonality?.name || "CrediQ Assistant",
            message: "Here are some additional tips to boost your credit score:",
            tips: randomTips
        });
    }

    showFallbackMessage() {
        this.displaySpeechBubble({
            name: "CrediQ Assistant",
            message: "Keep up the great work on your credit journey! Every positive financial action counts toward building your score.",
            tips: ["Stay consistent with your payments", "Monitor your progress regularly"]
        });
    }

    // Score celebration methods
    celebrateScoreImprovement(scoreChange) {
        if (scoreChange > 50) {
            this.playMegaCelebration();
        } else if (scoreChange > 20) {
            this.playBigCelebration();
        } else if (scoreChange > 0) {
            this.playSmallCelebration();
        }
    }

    playMegaCelebration() {
        this.playAnimation({
            type: 'celebrating',
            duration: 4000,
            intensity: 'high'
        });

        // Add confetti effect
        this.showConfetti();
    }

    playBigCelebration() {
        this.playAnimation({
            type: 'excited',
            duration: 3000,
            intensity: 'high'
        });
    }

    playSmallCelebration() {
        this.playAnimation({
            type: 'excited',
            duration: 2000,
            intensity: 'medium'
        });
    }

    showConfetti() {
        // Create confetti particles
        const confettiContainer = document.createElement('div');
        confettiContainer.className = 'confetti-container';
        document.body.appendChild(confettiContainer);

        for (let i = 0; i < 50; i++) {
            const confetti = document.createElement('div');
            confetti.className = 'confetti-piece';
            confetti.style.left = Math.random() * 100 + '%';
            confetti.style.backgroundColor = ['#FFD700', '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4'][Math.floor(Math.random() * 5)];
            confetti.style.animationDelay = Math.random() * 2 + 's';
            confettiContainer.appendChild(confetti);
        }

        // Remove confetti after animation
        setTimeout(() => {
            confettiContainer.remove();
        }, 4000);
    }

    // Utility methods
    hide() {
        this.mascotContainer.style.display = 'none';
        this.hideSpeechBubble();
    }

    show() {
        this.mascotContainer.style.display = 'block';
        this.playIdleAnimation();
    }

    destroy() {
        if (this.animationFrameId) {
            cancelAnimationFrame(this.animationFrameId);
        }
        
        this.mascotContainer?.remove();
        this.speechBubble?.remove();
    }
}

// Initialize mascot when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    if (typeof window.enhancedMascot === 'undefined') {
        window.enhancedMascot = new EnhancedMascot();
    }
});

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = EnhancedMascot;
}