/**
 * CrediQ Mobile Optimization Module
 * Optimized for Cameroonian mobile networks (MTN/Orange)
 * Features: Touch interactions, performance optimization, offline support
 */

class MobileOptimizer {
    constructor() {
        this.touchStartTime = 0;
        this.isOnline = navigator.onLine;
        this.connectionType = this.getConnectionType();
        this.isMobile = this.detectMobile();
        this.init();
    }

    init() {
        this.setupTouchEvents();
        this.setupNetworkOptimization();
        this.setupFormOptimization();
        this.setupOfflineSupport();
        this.setupPerformanceMonitoring();
    }

    detectMobile() {
        return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent) ||
               window.innerWidth <= 768;
    }

    getConnectionType() {
        const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
        return connection ? connection.effectiveType : 'unknown';
    }

    setupTouchEvents() {
        // Enhanced touch handling for better responsiveness
        document.addEventListener('touchstart', this.handleTouchStart.bind(this), { passive: true });
        document.addEventListener('touchend', this.handleTouchEnd.bind(this), { passive: true });
        
        // Prevent zoom on double tap for form inputs
        let lastTouchEnd = 0;
        document.addEventListener('touchend', (e) => {
            const now = (new Date()).getTime();
            if (now - lastTouchEnd <= 300) {
                e.preventDefault();
            }
            lastTouchEnd = now;
        }, false);

        // Improve button responsiveness
        this.optimizeButtons();
    }

    handleTouchStart(e) {
        this.touchStartTime = Date.now();
        
        // Add visual feedback for touch
        const target = e.target.closest('button, .btn, a[role="button"]');
        if (target) {
            target.classList.add('touch-active');
        }
    }

    handleTouchEnd(e) {
        const touchDuration = Date.now() - this.touchStartTime;
        
        // Remove visual feedback
        const target = e.target.closest('button, .btn, a[role="button"]');
        if (target) {
            setTimeout(() => target.classList.remove('touch-active'), 150);
        }

        // Log slow touches for performance monitoring
        if (touchDuration > 100) {
            this.logPerformanceMetric('slow_touch', touchDuration);
        }
    }

    optimizeButtons() {
        // Ensure all interactive elements meet 48x48px minimum touch target
        const interactiveElements = document.querySelectorAll('button, a, input[type="submit"], input[type="button"], .btn');
        
        interactiveElements.forEach(element => {
            const rect = element.getBoundingClientRect();
            if (rect.width < 48 || rect.height < 48) {
                element.style.minWidth = '48px';
                element.style.minHeight = '48px';
                element.style.display = 'inline-flex';
                element.style.alignItems = 'center';
                element.style.justifyContent = 'center';
            }
        });
    }

    setupNetworkOptimization() {
        // Monitor network changes
        window.addEventListener('online', () => {
            this.isOnline = true;
            this.handleNetworkChange('online');
        });

        window.addEventListener('offline', () => {
            this.isOnline = false;
            this.handleNetworkChange('offline');
        });

        // Optimize for slow connections (common in Cameroon)
        if (this.connectionType === 'slow-2g' || this.connectionType === '2g') {
            this.enableSlowConnectionMode();
        }
    }

    enableSlowConnectionMode() {
        // Disable animations for slow connections
        document.documentElement.style.setProperty('--transition', 'none');
        
        // Lazy load images
        this.setupLazyLoading();
        
        this.showConnectionNotice('slow');
    }

    handleNetworkChange(status) {
        if (status === 'offline') {
            this.showConnectionNotice('offline');
        } else {
            this.hideConnectionNotice();
        }
    }

    showConnectionNotice(type) {
        let notice = document.getElementById('network-notice');
        if (!notice) {
            notice = document.createElement('div');
            notice.id = 'network-notice';
            notice.className = 'fixed top-0 left-0 right-0 z-50 p-3 text-center text-sm font-medium';
            document.body.appendChild(notice);
        }

        if (type === 'offline') {
            notice.className += ' bg-red-500 text-white';
            notice.textContent = 'No internet connection. Some features may be limited.';
        } else if (type === 'slow') {
            notice.className += ' bg-yellow-500 text-black';
            notice.textContent = 'Slow connection detected. Optimizing for better performance.';
        }

        notice.style.display = 'block';
    }

    hideConnectionNotice() {
        const notice = document.getElementById('network-notice');
        if (notice) {
            notice.style.display = 'none';
        }
    }

    setupFormOptimization() {
        // Optimize forms for mobile input
        const forms = document.querySelectorAll('form');
        
        forms.forEach(form => {
            // Add input type optimizations
            this.optimizeFormInputs(form);
            
            // Add mobile-friendly validation
            this.setupMobileValidation(form);
            
            // Prevent form submission on slow connections if already submitting
            this.preventDoubleSubmission(form);
        });
    }

    optimizeFormInputs(form) {
        const inputs = form.querySelectorAll('input, select, textarea');
        
        inputs.forEach(input => {
            // Set appropriate input types for mobile keyboards
            if (input.name && input.type === 'text') {
                if (input.name.includes('email')) {
                    input.type = 'email';
                    input.autocomplete = 'email';
                } else if (input.name.includes('phone')) {
                    input.type = 'tel';
                    input.autocomplete = 'tel';
                } else if (input.name.includes('income') || input.name.includes('amount')) {
                    input.type = 'number';
                    input.inputMode = 'numeric';
                } else if (input.name.includes('age')) {
                    input.type = 'number';
                    input.min = '18';
                    input.max = '100';
                }
            }

            // Add Cameroonian phone number formatting
            if (input.type === 'tel') {
                input.placeholder = '+237 6XX XXX XXX';
                input.addEventListener('input', this.formatCameroonianPhone.bind(this));
            }

            // Add currency formatting for XAF amounts
            if (input.name && input.name.includes('income')) {
                input.placeholder = 'e.g., 500000 (XAF)';
                input.addEventListener('input', this.formatXAFAmount.bind(this));
            }
        });
    }

    formatCameroonianPhone(e) {
        let value = e.target.value.replace(/\D/g, '');
        
        // Add Cameroon country code if not present
        if (value.length > 0 && !value.startsWith('237')) {
            if (value.startsWith('6') || value.startsWith('2')) {
                value = '237' + value;
            }
        }

        // Format: +237 6XX XXX XXX
        if (value.length >= 3) {
            value = value.replace(/(\d{3})(\d{1})(\d{2})(\d{3})(\d{3})/, '+$1 $2$3 $4 $5');
        }

        e.target.value = value.substring(0, 17); // Limit length
    }

    formatXAFAmount(e) {
        let value = e.target.value.replace(/\D/g, '');
        
        // Add thousand separators
        if (value.length > 3) {
            value = value.replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
        }

        e.target.value = value;
    }

    setupMobileValidation(form) {
        const submitButton = form.querySelector('button[type="submit"], input[type="submit"]');
        
        if (submitButton) {
            form.addEventListener('submit', (e) => {
                if (!this.isOnline && !this.hasOfflineCapability(form)) {
                    e.preventDefault();
                    this.showToast('Please check your internet connection and try again.', 'error');
                    return false;
                }

                // Show loading state
                this.setButtonLoading(submitButton, true);
            });
        }
    }

    preventDoubleSubmission(form) {
        let isSubmitting = false;
        
        form.addEventListener('submit', (e) => {
            if (isSubmitting) {
                e.preventDefault();
                return false;
            }
            
            isSubmitting = true;
            
            // Reset after 10 seconds (in case of network issues)
            setTimeout(() => {
                isSubmitting = false;
                const submitButton = form.querySelector('button[type="submit"], input[type="submit"]');
                if (submitButton) {
                    this.setButtonLoading(submitButton, false);
                }
            }, 10000);
        });
    }

    setButtonLoading(button, isLoading) {
        if (isLoading) {
            button.disabled = true;
            button.dataset.originalText = button.textContent;
            button.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Processing...';
        } else {
            button.disabled = false;
            button.textContent = button.dataset.originalText || 'Submit';
        }
    }

    setupLazyLoading() {
        const images = document.querySelectorAll('img[data-src]');
        
        if ('IntersectionObserver' in window) {
            const imageObserver = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        img.src = img.dataset.src;
                        img.removeAttribute('data-src');
                        imageObserver.unobserve(img);
                    }
                });
            });

            images.forEach(img => imageObserver.observe(img));
        } else {
            // Fallback for older browsers
            images.forEach(img => {
                img.src = img.dataset.src;
                img.removeAttribute('data-src');
            });
        }
    }

    setupOfflineSupport() {
        // Simple offline form caching
        if ('localStorage' in window) {
            this.setupFormCaching();
        }
    }

    setupFormCaching() {
        const forms = document.querySelectorAll('form[data-cache="true"]');
        
        forms.forEach(form => {
            const formId = form.id || 'anonymous-form';
            
            // Load cached data
            this.loadCachedFormData(form, formId);
            
            // Cache data on input
            form.addEventListener('input', this.debounce(() => {
                this.cacheFormData(form, formId);
            }, 1000));
            
            // Clear cache on successful submission
            form.addEventListener('submit', () => {
                setTimeout(() => {
                    localStorage.removeItem(`form-cache-${formId}`);
                }, 2000);
            });
        });
    }

    loadCachedFormData(form, formId) {
        const cachedData = localStorage.getItem(`form-cache-${formId}`);
        if (cachedData) {
            try {
                const data = JSON.parse(cachedData);
                Object.keys(data).forEach(key => {
                    const input = form.querySelector(`[name="${key}"]`);
                    if (input && !input.value) {
                        input.value = data[key];
                    }
                });
            } catch (e) {
                console.warn('Failed to load cached form data:', e);
            }
        }
    }

    cacheFormData(form, formId) {
        const formData = new FormData(form);
        const data = {};
        
        for (let [key, value] of formData.entries()) {
            if (value && !key.includes('password')) { // Don't cache passwords
                data[key] = value;
            }
        }

        try {
            localStorage.setItem(`form-cache-${formId}`, JSON.stringify(data));
        } catch (e) {
            console.warn('Failed to cache form data:', e);
        }
    }

    hasOfflineCapability(form) {
        return form.hasAttribute('data-offline') || false;
    }

    setupPerformanceMonitoring() {
        // Monitor touch responsiveness
        this.monitorTouchPerformance();
    }

    monitorTouchPerformance() {
        let touchCount = 0;
        let slowTouches = 0;

        document.addEventListener('touchend', () => {
            touchCount++;
            if (touchCount % 10 === 0) {
                const slowTouchRatio = slowTouches / touchCount;
                if (slowTouchRatio > 0.3) {
                    this.logPerformanceMetric('poor_touch_performance', slowTouchRatio);
                }
            }
        });
    }

    logPerformanceMetric(metric, value) {
        // Log performance metrics (could be sent to analytics)
        if (console && console.log) {
            console.log(`Performance metric - ${metric}: ${value}`);
        }
    }

    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast show toast-${type}`;
        toast.innerHTML = `
            <div class="flex items-center">
                <i class="fas fa-${type === 'error' ? 'exclamation-circle' : 'info-circle'} mr-2"></i>
                <span>${message}</span>
            </div>
        `;
        
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 5000);
    }

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
}

// Initialize mobile optimization when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.mobileOptimizer = new MobileOptimizer();
});

// Add touch-active styles
const style = document.createElement('style');
style.textContent = `
    .touch-active {
        opacity: 0.7;
        transform: scale(0.98);
        transition: all 0.1s ease;
    }
    
    .toast {
        position: fixed;
        top: 1rem;
        left: 1rem;
        right: 1rem;
        z-index: 9999;
        background: white;
        border-radius: 0.5rem;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        padding: 1rem;
        transform: translateY(-100px);
        opacity: 0;
        transition: all 0.3s ease;
    }
    
    .toast.show {
        transform: translateY(0);
        opacity: 1;
    }
    
    @media (min-width: 768px) {
        .toast {
            left: auto;
            right: 1rem;
            max-width: 400px;
        }
    }
`;
document.head.appendChild(style);