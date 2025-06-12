// CrediQ App JavaScript

class CrediQ {
    constructor() {
        this.form = document.getElementById('creditForm');
        this.resultsSection = document.getElementById('resultsSection');
        this.loadingSection = document.getElementById('loadingSection');
        this.errorSection = document.getElementById('errorSection');
        this.scoreGauge = null;
        
        this.initEventListeners();
    }

    initEventListeners() {
        this.form.addEventListener('submit', (e) => {
            e.preventDefault();
            this.calculateScore();
        });
    }

    async calculateScore() {
        try {
            this.showLoading();
            
            const formData = new FormData(this.form);
            const data = {
                monthly_income: parseFloat(formData.get('monthly_income')),
                loan_repayment_history: formData.get('loan_repayment_history'),
                mobile_money_usage: formData.get('mobile_money_usage'),
                utility_bill_consistency: formData.get('utility_bill_consistency')
            };

            const response = await fetch('/api/calculate-score', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to calculate score');
            }

            const result = await response.json();
            console.log('Score calculation result:', result);
            
            // Ensure we have valid result data
            if (result && typeof result.score !== 'undefined') {
                this.displayResults(result);
            } else {
                throw new Error('Invalid score calculation result');
            }
        } catch (error) {
            console.error('Error calculating score:', error);
            this.showError(error.message);
        }
    }

    showLoading() {
        this.hideAllSections();
        this.loadingSection.classList.remove('hidden');
    }

    showError(message) {
        this.hideAllSections();
        document.getElementById('errorMessage').textContent = message;
        this.errorSection.classList.remove('hidden');
    }

    hideAllSections() {
        this.resultsSection.classList.add('hidden');
        this.loadingSection.classList.add('hidden');
        this.errorSection.classList.add('hidden');
    }

    displayResults(result) {
        this.hideAllSections();
        
        // Ensure we have the score value
        console.log('Displaying results:', result);
        
        // Set initial score value immediately
        const scoreElement = document.getElementById('scoreValue');
        const categoryElement = document.getElementById('scoreCategory');
        
        if (scoreElement && typeof result.score !== 'undefined') {
            // Set initial display immediately
            scoreElement.textContent = result.score;
            scoreElement.className = `text-5xl font-black score-display pulse-score ${this.getCategoryColor(result.category)}`;
            
            // Then animate score number counting up
            setTimeout(() => {
                this.animateScoreCount(result.score);
            }, 100);
        }
        
        if (categoryElement && result.category) {
            categoryElement.textContent = result.category;
            categoryElement.className = `text-lg font-semibold mt-2 bg-gradient-to-r from-indigo-500 to-purple-500 bg-clip-text text-transparent`;
        }
        
        // Create score gauge with animation
        setTimeout(() => {
            this.createScoreGauge(result.score, result.category);
        }, 500);
        
        // Display breakdown with staggered animation
        setTimeout(() => {
            this.displayBreakdown(result.breakdown);
        }, 1000);
        
        // Display recommendations with animation
        setTimeout(() => {
            this.displayRecommendations(result.recommendations);
        }, 1500);
        
        this.resultsSection.classList.remove('hidden');
        
        // Scroll to results with smooth animation
        setTimeout(() => {
            this.resultsSection.scrollIntoView({ behavior: 'smooth' });
        }, 200);
    }

    animateScoreCount(targetScore) {
        const scoreElement = document.getElementById('scoreValue');
        if (!scoreElement || !targetScore) return;
        
        const duration = 2000;
        const startTime = performance.now();
        const startScore = 0;

        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            // Easing function for smooth animation
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const currentScore = Math.floor(startScore + (targetScore - startScore) * easeOutQuart);
            
            scoreElement.textContent = currentScore;
            
            if (progress < 1) {
                requestAnimationFrame(animate);
            } else {
                scoreElement.textContent = targetScore;
            }
        };
        
        requestAnimationFrame(animate);
    }

    getCategoryColor(category) {
        const colors = {
            'Excellent': 'text-green-600',
            'Good': 'text-blue-600',
            'Fair': 'text-yellow-600',
            'Poor': 'text-red-600'
        };
        return colors[category] || 'text-gray-600';
    }

    getCategoryColorHex(category) {
        const colors = {
            'Excellent': '#22c55e',
            'Good': '#3b82f6',
            'Fair': '#f59e0b',
            'Poor': '#ef4444'
        };
        return colors[category] || '#6b7280';
    }

    createScoreGauge(score, category) {
        const canvas = document.getElementById('scoreGauge');
        const ctx = canvas.getContext('2d');
        
        // Clear canvas
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        
        const centerX = canvas.width / 2;
        const centerY = canvas.height / 2;
        const radius = 80;
        const startAngle = Math.PI;
        const endAngle = 2 * Math.PI;
        
        // Background arc with gradient
        const bgGradient = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
        bgGradient.addColorStop(0, '#f1f5f9');
        bgGradient.addColorStop(1, '#e2e8f0');
        
        ctx.beginPath();
        ctx.arc(centerX, centerY, radius, startAngle, endAngle);
        ctx.lineWidth = 14;
        ctx.strokeStyle = bgGradient;
        ctx.stroke();
        
        // Score arc with enhanced gradient and glow
        const scoreAngle = startAngle + (score / 850) * Math.PI;
        const scoreGradient = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
        const categoryColors = this.getCategoryGradientColors(category);
        scoreGradient.addColorStop(0, categoryColors.start);
        scoreGradient.addColorStop(1, categoryColors.end);
        
        // Add glow effect
        ctx.shadowColor = categoryColors.shadow;
        ctx.shadowBlur = 20;
        
        ctx.beginPath();
        ctx.arc(centerX, centerY, radius, startAngle, scoreAngle);
        ctx.lineWidth = 14;
        ctx.strokeStyle = scoreGradient;
        ctx.lineCap = 'round';
        ctx.stroke();
        
        // Reset shadow
        ctx.shadowBlur = 0;
        
        // Add inner glow
        ctx.beginPath();
        ctx.arc(centerX, centerY, radius - 6, startAngle, scoreAngle);
        ctx.lineWidth = 4;
        ctx.strokeStyle = categoryColors.glow;
        ctx.lineCap = 'round';
        ctx.stroke();
        
        // Add tick marks
        this.addGaugeTicks(ctx, centerX, centerY, radius);
    }

    getCategoryGradientColors(category) {
        const colors = {
            'Excellent': {
                start: '#10b981',
                end: '#059669',
                shadow: 'rgba(16, 185, 129, 0.5)',
                glow: 'rgba(16, 185, 129, 0.3)'
            },
            'Good': {
                start: '#3b82f6',
                end: '#1d4ed8',
                shadow: 'rgba(59, 130, 246, 0.5)',
                glow: 'rgba(59, 130, 246, 0.3)'
            },
            'Fair': {
                start: '#f59e0b',
                end: '#d97706',
                shadow: 'rgba(245, 158, 11, 0.5)',
                glow: 'rgba(245, 158, 11, 0.3)'
            },
            'Poor': {
                start: '#ef4444',
                end: '#dc2626',
                shadow: 'rgba(239, 68, 68, 0.5)',
                glow: 'rgba(239, 68, 68, 0.3)'
            }
        };
        return colors[category] || colors['Fair'];
    }

    addGaugeTicks(ctx, centerX, centerY, radius) {
        const tickMarks = [0, 150, 300, 450, 600, 750, 850];
        
        tickMarks.forEach(mark => {
            const angle = Math.PI + (mark / 850) * Math.PI;
            const x1 = centerX + (radius - 15) * Math.cos(angle);
            const y1 = centerY + (radius - 15) * Math.sin(angle);
            const x2 = centerX + (radius - 5) * Math.cos(angle);
            const y2 = centerY + (radius - 5) * Math.sin(angle);
            
            ctx.beginPath();
            ctx.moveTo(x1, y1);
            ctx.lineTo(x2, y2);
            ctx.lineWidth = 2;
            ctx.strokeStyle = '#9ca3af';
            ctx.stroke();
        });
    }

    displayBreakdown(breakdown) {
        const container = document.getElementById('scoreBreakdown');
        container.innerHTML = '';
        
        Object.entries(breakdown).forEach(([key, data], index) => {
            const item = document.createElement('div');
            item.className = 'breakdown-item p-4 bg-gradient-to-r from-gray-50 to-gray-100 rounded-xl border border-gray-200 hover:shadow-lg transition-all duration-300';
            item.style.opacity = '0';
            item.style.transform = 'translateY(20px)';
            
            const percentage = (data.score / 100) * 100;
            
            item.innerHTML = `
                <div class="flex-1">
                    <div class="flex justify-between items-center mb-3">
                        <span class="breakdown-label font-semibold text-gray-900">${data.description}</span>
                        <span class="breakdown-score font-bold text-indigo-600">${data.score}/100 (${data.weight}%)</span>
                    </div>
                    <div class="progress-bar h-3 bg-gray-200 rounded-full overflow-hidden">
                        <div class="progress-fill bg-gradient-to-r from-indigo-500 to-purple-500 h-3 rounded-full transition-all duration-1000 ease-out" 
                             style="width: 0%" data-width="${percentage}%"></div>
                    </div>
                </div>
            `;
            
            container.appendChild(item);
            
            // Animate item appearance with staggered timing
            setTimeout(() => {
                item.style.opacity = '1';
                item.style.transform = 'translateY(0)';
                
                // Animate progress bar fill after item appears
                setTimeout(() => {
                    const progressFill = item.querySelector('.progress-fill');
                    progressFill.style.width = progressFill.dataset.width;
                }, 200);
            }, index * 150);
        });
    }

    displayRecommendations(recommendations) {
        const container = document.getElementById('recommendationsList');
        container.innerHTML = '';
        
        recommendations.forEach((recommendation, index) => {
            const item = document.createElement('li');
            item.className = 'recommendation-item flex items-start space-x-3 p-3 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-200 hover:shadow-md transition-all duration-300';
            item.style.opacity = '0';
            item.style.transform = 'translateX(-20px)';
            
            item.innerHTML = `
                <div class="flex-shrink-0 w-6 h-6 bg-gradient-to-r from-blue-500 to-indigo-500 rounded-full flex items-center justify-center mt-0.5">
                    <i data-feather="check" class="w-3 h-3 text-white"></i>
                </div>
                <span class="text-gray-700 font-medium leading-relaxed">${recommendation}</span>
            `;
            container.appendChild(item);
            
            // Animate recommendations with staggered timing
            setTimeout(() => {
                item.style.opacity = '1';
                item.style.transform = 'translateX(0)';
            }, index * 100);
        });
        
        // Re-initialize feather icons
        setTimeout(() => {
            feather.replace();
        }, recommendations.length * 100 + 100);
    }

    formatCurrency(amount) {
        return new Intl.NumberFormat('fr-CM', {
            style: 'currency',
            currency: 'XAF',
            minimumFractionDigits: 0
        }).format(amount);
    }
}

// Reset form function
function resetForm() {
    document.getElementById('creditForm').reset();
    document.getElementById('resultsSection').classList.add('hidden');
    document.getElementById('loadingSection').classList.add('hidden');
    document.getElementById('errorSection').classList.add('hidden');
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new CrediQ();
});

// Add some helper functions for better UX
document.addEventListener('DOMContentLoaded', () => {
    // Add tooltips for form fields
    const incomeInput = document.getElementById('monthlyIncome');
    incomeInput.addEventListener('input', (e) => {
        const value = parseFloat(e.target.value);
        if (value > 0) {
            let hint = '';
            if (value >= 500000) hint = 'High income bracket';
            else if (value >= 250000) hint = 'Good income bracket';
            else if (value >= 100000) hint = 'Average income bracket';
            else if (value >= 50000) hint = 'Lower-middle income bracket';
            else hint = 'Low income bracket';
            
            // You could add a small hint display here
        }
    });
    
    // Add smooth animations
    const cards = document.querySelectorAll('.bg-white');
    cards.forEach(card => {
        card.addEventListener('mouseenter', () => {
            card.classList.add('transform', 'scale-105');
        });
        card.addEventListener('mouseleave', () => {
            card.classList.remove('transform', 'scale-105');
        });
    });
});
