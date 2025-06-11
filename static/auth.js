// Authentication and User Management JavaScript

class AuthManager {
    constructor() {
        this.token = localStorage.getItem('auth_token');
        this.user = JSON.parse(localStorage.getItem('user_data') || 'null');
        this.initEventListeners();
        this.checkAuthState();
    }

    initEventListeners() {
        // Registration form
        const registerForm = document.getElementById('registerForm');
        if (registerForm) {
            registerForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.register();
            });
        }

        // Login form
        const loginForm = document.getElementById('loginForm');
        if (loginForm) {
            loginForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.login();
            });
        }

        // Logout button
        const logoutBtn = document.getElementById('logoutBtn');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', () => this.logout());
        }

        // Tab navigation
        const loginTab = document.getElementById('loginTab');
        const registerTab = document.getElementById('registerTab');
        
        if (loginTab) {
            loginTab.addEventListener('click', () => this.showLogin());
        }
        
        if (registerTab) {
            registerTab.addEventListener('click', () => this.showRegister());
        }

        // Demo credentials button
        const fillDemoBtn = document.getElementById('fillDemoCredentials');
        if (fillDemoBtn) {
            fillDemoBtn.addEventListener('click', () => this.fillDemoCredentials());
        }
    }

    async register() {
        const formData = new FormData(document.getElementById('registerForm'));
        const userData = {
            username: formData.get('username'),
            email: formData.get('email'),
            password: formData.get('password')
        };

        const confirmPassword = formData.get('confirmPassword');
        if (userData.password !== confirmPassword) {
            this.showError('Passwords do not match');
            return;
        }

        try {
            this.showLoading('register');
            
            const response = await fetch('/api/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(userData)
            });

            const data = await response.json();

            if (response.ok) {
                this.showSuccess('Registration successful! Please log in.');
                this.showLogin();
            } else {
                this.showError(data.detail || 'Registration failed');
            }
        } catch (error) {
            this.showError('Network error. Please try again.');
        } finally {
            this.hideLoading('register');
        }
    }

    async login() {
        const formData = new FormData(document.getElementById('loginForm'));
        const credentials = {
            username: formData.get('username'),
            password: formData.get('password')
        };

        try {
            this.showLoading('login');
            
            const response = await fetch('/api/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(credentials)
            });

            const data = await response.json();

            if (response.ok) {
                this.token = data.access_token;
                localStorage.setItem('auth_token', this.token);
                
                // Get user info
                await this.getCurrentUser();
                this.showDashboard();
            } else {
                this.showError(data.detail || 'Login failed');
            }
        } catch (error) {
            this.showError('Network error. Please try again.');
        } finally {
            this.hideLoading('login');
        }
    }

    async getCurrentUser() {
        try {
            const response = await fetch('/api/me', {
                headers: {
                    'Authorization': `Bearer ${this.token}`
                }
            });

            if (response.ok) {
                this.user = await response.json();
                localStorage.setItem('user_data', JSON.stringify(this.user));
                this.updateUserDisplay();
            }
        } catch (error) {
            console.error('Failed to get user info:', error);
        }
    }

    logout() {
        this.token = null;
        this.user = null;
        localStorage.removeItem('auth_token');
        localStorage.removeItem('user_data');
        this.showAuthForms();
    }

    checkAuthState() {
        if (this.token && this.user) {
            this.showDashboard();
        } else {
            this.showAuthForms();
        }
    }

    showLogin() {
        document.getElementById('registerSection').classList.add('hidden');
        document.getElementById('loginSection').classList.remove('hidden');
        
        // Update tab styles
        document.getElementById('loginTab').className = 'flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors duration-200 bg-white text-indigo-600 shadow-sm';
        document.getElementById('registerTab').className = 'flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors duration-200 text-gray-500 hover:text-gray-700';
    }

    showRegister() {
        document.getElementById('loginSection').classList.add('hidden');
        document.getElementById('registerSection').classList.remove('hidden');
        
        // Update tab styles
        document.getElementById('registerTab').className = 'flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors duration-200 bg-white text-indigo-600 shadow-sm';
        document.getElementById('loginTab').className = 'flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors duration-200 text-gray-500 hover:text-gray-700';
    }

    fillDemoCredentials() {
        document.getElementById('loginUsername').value = 'demo_user';
        document.getElementById('loginPassword').value = 'demo123';
    }

    showAuthForms() {
        document.getElementById('authContainer').classList.remove('hidden');
        document.getElementById('dashboardContainer').classList.add('hidden');
        document.getElementById('adminContainer').classList.add('hidden');
    }

    showDashboard() {
        document.getElementById('authContainer').classList.add('hidden');
        document.getElementById('dashboardContainer').classList.remove('hidden');
        
        if (this.user && this.user.is_admin) {
            document.getElementById('adminNavBtn').classList.remove('hidden');
        }
        
        this.updateUserDisplay();
        this.loadUserScores();
    }

    showAdmin() {
        if (!this.user || !this.user.is_admin) {
            this.showError('Access denied');
            return;
        }
        
        document.getElementById('dashboardContainer').classList.add('hidden');
        document.getElementById('adminContainer').classList.remove('hidden');
        this.loadAdminData();
    }

    updateUserDisplay() {
        const userNameElements = document.querySelectorAll('.user-name');
        userNameElements.forEach(el => {
            el.textContent = this.user ? this.user.username : '';
        });

        const userEmailElements = document.querySelectorAll('.user-email');
        userEmailElements.forEach(el => {
            el.textContent = this.user ? this.user.email : '';
        });
    }

    async loadUserScores() {
        try {
            const response = await fetch('/api/user/scores', {
                headers: {
                    'Authorization': `Bearer ${this.token}`
                }
            });

            if (response.ok) {
                const data = await response.json();
                this.displayUserScores(data.scores);
            }
        } catch (error) {
            console.error('Failed to load user scores:', error);
        }
    }

    displayUserScores(scores) {
        const container = document.getElementById('userScoresHistory');
        container.innerHTML = '';

        if (scores.length === 0) {
            container.innerHTML = `
                <div class="text-center py-8 text-gray-500">
                    <i data-feather="bar-chart" class="w-12 h-12 mx-auto mb-4"></i>
                    <p>No credit scores yet. Calculate your first score!</p>
                </div>
            `;
            feather.replace();
            return;
        }

        scores.forEach(score => {
            const scoreCard = document.createElement('div');
            scoreCard.className = 'bg-white p-4 rounded-lg shadow-sm border';
            scoreCard.innerHTML = `
                <div class="flex justify-between items-center mb-2">
                    <span class="text-2xl font-bold ${this.getCategoryColor(score.category)}">${score.score}</span>
                    <span class="text-sm text-gray-500">${new Date(score.created_at).toLocaleDateString()}</span>
                </div>
                <div class="text-sm font-medium ${this.getCategoryColor(score.category)} mb-2">${score.category}</div>
                <div class="text-xs text-gray-600">
                    Income: ${this.formatCurrency(score.breakdown.income_stability.score * 1000)} XAF |
                    Payment: ${score.breakdown.payment_history.score}/100 |
                    Mobile: ${score.breakdown.mobile_money.score}/100
                </div>
            `;
            container.appendChild(scoreCard);
        });

        feather.replace();
    }

    async loadAdminData() {
        try {
            const [usersResponse, scoresResponse, statsResponse] = await Promise.all([
                fetch('/api/admin/users', {
                    headers: { 'Authorization': `Bearer ${this.token}` }
                }),
                fetch('/api/admin/scores', {
                    headers: { 'Authorization': `Bearer ${this.token}` }
                }),
                fetch('/api/admin/stats', {
                    headers: { 'Authorization': `Bearer ${this.token}` }
                })
            ]);

            if (usersResponse.ok && scoresResponse.ok && statsResponse.ok) {
                const users = await usersResponse.json();
                const scores = await scoresResponse.json();
                const stats = await statsResponse.json();

                this.displayAdminStats(stats);
                this.displayAdminUsers(users);
                this.displayAdminScores(scores);
            }
        } catch (error) {
            console.error('Failed to load admin data:', error);
        }
    }

    displayAdminStats(stats) {
        document.getElementById('totalUsers').textContent = stats.total_users;
        document.getElementById('totalScores').textContent = stats.total_scores;
        document.getElementById('averageScore').textContent = stats.average_score;
        document.getElementById('recentRegistrations').textContent = stats.recent_registrations;

        // Score distribution chart
        const ctx = document.getElementById('scoreDistributionChart');
        if (ctx && window.Chart) {
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: Object.keys(stats.score_distribution),
                    datasets: [{
                        data: Object.values(stats.score_distribution),
                        backgroundColor: ['#22c55e', '#3b82f6', '#f59e0b', '#ef4444']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });
        }
    }

    displayAdminUsers(users) {
        const container = document.getElementById('adminUsersTable');
        container.innerHTML = '';

        users.forEach(user => {
            const row = document.createElement('tr');
            row.className = 'border-b border-gray-200';
            row.innerHTML = `
                <td class="py-3 px-4">${user.username}</td>
                <td class="py-3 px-4">${user.email}</td>
                <td class="py-3 px-4">${user.is_admin ? 'Admin' : 'User'}</td>
                <td class="py-3 px-4">${user.score_count}</td>
                <td class="py-3 px-4">${new Date(user.created_at).toLocaleDateString()}</td>
                <td class="py-3 px-4">
                    ${!user.is_admin ? `<button onclick="authManager.deleteUser(${user.id})" class="text-red-600 hover:text-red-800">Delete</button>` : ''}
                </td>
            `;
            container.appendChild(row);
        });
    }

    displayAdminScores(scores) {
        const container = document.getElementById('adminScoresTable');
        container.innerHTML = '';

        scores.slice(0, 50).forEach(score => {
            const row = document.createElement('tr');
            row.className = 'border-b border-gray-200';
            row.innerHTML = `
                <td class="py-3 px-4">${score.username}</td>
                <td class="py-3 px-4 font-bold ${this.getCategoryColor(score.category)}">${score.score}</td>
                <td class="py-3 px-4">${score.category}</td>
                <td class="py-3 px-4">${this.formatCurrency(score.monthly_income)}</td>
                <td class="py-3 px-4">${new Date(score.created_at).toLocaleDateString()}</td>
            `;
            container.appendChild(row);
        });
    }

    async deleteUser(userId) {
        if (!confirm('Are you sure you want to delete this user and all their scores?')) {
            return;
        }

        try {
            const response = await fetch(`/api/admin/users/${userId}`, {
                method: 'DELETE',
                headers: {
                    'Authorization': `Bearer ${this.token}`
                }
            });

            if (response.ok) {
                this.showSuccess('User deleted successfully');
                this.loadAdminData();
            } else {
                const data = await response.json();
                this.showError(data.detail || 'Failed to delete user');
            }
        } catch (error) {
            this.showError('Network error. Please try again.');
        }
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

    formatCurrency(amount) {
        return new Intl.NumberFormat('fr-CM', {
            style: 'currency',
            currency: 'XAF',
            minimumFractionDigits: 0
        }).format(amount);
    }

    showLoading(form) {
        const btn = document.querySelector(`#${form}Form button[type="submit"]`);
        btn.disabled = true;
        btn.innerHTML = '<i class="animate-spin w-4 h-4 mr-2" data-feather="loader"></i>Loading...';
        feather.replace();
    }

    hideLoading(form) {
        const btn = document.querySelector(`#${form}Form button[type="submit"]`);
        btn.disabled = false;
        if (form === 'login') {
            btn.innerHTML = '<i data-feather="log-in" class="w-4 h-4 mr-2"></i>Sign In';
        } else {
            btn.innerHTML = '<i data-feather="user-plus" class="w-4 h-4 mr-2"></i>Create Account';
        }
        feather.replace();
    }

    showError(message) {
        this.showMessage(message, 'error');
    }

    showSuccess(message) {
        this.showMessage(message, 'success');
    }

    showMessage(message, type) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 ${
            type === 'error' ? 'bg-red-500 text-white' : 'bg-green-500 text-white'
        }`;
        alertDiv.textContent = message;
        
        document.body.appendChild(alertDiv);
        
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }

    // Enhanced score calculation with authentication
    async calculateScore() {
        if (!this.token) {
            this.showError('Please log in to calculate your credit score');
            return;
        }

        const formData = new FormData(document.getElementById('creditForm'));
        const data = {
            monthly_income: parseFloat(formData.get('monthly_income')),
            loan_repayment_history: formData.get('loan_repayment_history'),
            mobile_money_usage: formData.get('mobile_money_usage'),
            utility_bill_consistency: formData.get('utility_bill_consistency')
        };

        try {
            this.showCalculationLoading();
            
            const response = await fetch('/api/calculate-score', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${this.token}`
                },
                body: JSON.stringify(data)
            });

            if (response.ok) {
                const result = await response.json();
                this.displayScoreResults(result);
                this.loadUserScores(); // Refresh history
            } else {
                const errorData = await response.json();
                this.showError(errorData.detail || 'Failed to calculate score');
            }
        } catch (error) {
            this.showError('Network error. Please try again.');
        } finally {
            this.hideCalculationLoading();
        }
    }

    showCalculationLoading() {
        document.getElementById('scoreResultsSection').classList.add('hidden');
        document.getElementById('scoreLoadingSection').classList.remove('hidden');
    }

    hideCalculationLoading() {
        document.getElementById('scoreLoadingSection').classList.add('hidden');
    }

    displayScoreResults(result) {
        // Use existing CrediQ displayResults method but update for authenticated user
        if (window.crediQ) {
            window.crediQ.displayResults(result);
        }
        document.getElementById('scoreResultsSection').classList.remove('hidden');
    }
}

// Initialize auth manager when DOM is loaded
let authManager;
document.addEventListener('DOMContentLoaded', () => {
    authManager = new AuthManager();
});