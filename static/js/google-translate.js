/**
 * Google Translate Integration for CrediQ Cameroon
 * Automatic French/English detection with mobile-friendly interface
 */

// Configuration
const CONFIG = {
    defaultLanguage: 'en',
    supportedLanguages: ['en', 'fr'],
    preserveTerms: true,
    mobileBreakpoint: 768,
    translationDelay: 500,
    cookieName: 'crediq_language',
    cookieExpiry: 30 // days
};

// Financial terms to preserve accuracy
const financialTerms = {
    'en': {
        'Credit Score': 'Credit Score',
        'Financial Health': 'Financial Health',
        'Mobile Money': 'Mobile Money',
        'MTN Mobile Money': 'MTN Mobile Money',
        'Orange Money': 'Orange Money',
        'BEAC': 'BEAC',
        'COBAC': 'COBAC',
        'XAF': 'XAF',
        'CrediQ': 'CrediQ',
        'Assessment': 'Assessment',
        'Dashboard': 'Dashboard'
    },
    'fr': {
        'Credit Score': 'Score de Crédit',
        'Financial Health': 'Santé Financière',
        'Mobile Money': 'Mobile Money',
        'MTN Mobile Money': 'MTN Mobile Money',
        'Orange Money': 'Orange Money',
        'BEAC': 'BEAC',
        'COBAC': 'COBAC',
        'XAF': 'XAF',
        'CrediQ': 'CrediQ',
        'Assessment': 'Évaluation',
        'Dashboard': 'Tableau de Bord'
    }
};

// Language labels and flags
const languageConfig = {
    'en': { label: 'English', flag: '🇬🇧', code: 'en' },
    'fr': { label: 'Français', flag: '🇫🇷', code: 'fr' }
};

class GoogleTranslateManager {
    constructor() {
        this.currentLanguage = this.detectInitialLanguage();
        this.isInitialized = false;
        this.translationInProgress = false;
        this.observer = null;
        
        this.init();
    }
    
    init() {
        // Wait for DOM to be ready
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => this.setup());
        } else {
            this.setup();
        }
    }
    
    setup() {
        this.createLanguageSwitcher();
        this.loadGoogleTranslate();
        this.setupMutationObserver();
        this.bindEvents();
        
        // Apply stored language preference
        const storedLang = this.getStoredLanguage();
        if (storedLang && storedLang !== 'en') {
            setTimeout(() => this.switchLanguage(storedLang), 1000);
        }
    }
    
    detectInitialLanguage() {
        // Priority: URL param > Cookie > Browser > Geo > Default
        
        // 1. URL parameter
        const urlParams = new URLSearchParams(window.location.search);
        const urlLang = urlParams.get('lang');
        if (urlLang && CONFIG.supportedLanguages.includes(urlLang)) {
            this.setStoredLanguage(urlLang);
            return urlLang;
        }
        
        // 2. Stored preference
        const stored = this.getStoredLanguage();
        if (stored) return stored;
        
        // 3. Browser language
        const browserLang = this.detectBrowserLanguage();
        if (browserLang) {
            this.setStoredLanguage(browserLang);
            return browserLang;
        }
        
        // 4. Geographic detection (if available)
        const geoLang = this.detectGeographicLanguage();
        if (geoLang) {
            this.setStoredLanguage(geoLang);
            return geoLang;
        }
        
        return CONFIG.defaultLanguage;
    }
    
    detectBrowserLanguage() {
        const langs = navigator.languages || [navigator.language];
        
        for (let lang of langs) {
            const baseLang = lang.split('-')[0].toLowerCase();
            if (CONFIG.supportedLanguages.includes(baseLang)) {
                return baseLang;
            }
        }
        
        return null;
    }
    
    detectGeographicLanguage() {
        // Check for Cameroon and French-speaking regions
        // This would typically be done server-side, but we can use client hints
        try {
            const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
            if (timezone && (timezone.includes('Africa/Douala') || timezone.includes('Africa/Kinshasa'))) {
                return 'fr';
            }
        } catch (e) {
            console.debug('Timezone detection failed:', e);
        }
        
        return null;
    }
    
    getStoredLanguage() {
        // Check localStorage first, then cookies
        try {
            const stored = localStorage.getItem(CONFIG.cookieName);
            if (stored && CONFIG.supportedLanguages.includes(stored)) {
                return stored;
            }
        } catch (e) {
            console.debug('localStorage not available');
        }
        
        // Fallback to cookies
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            const [name, value] = cookie.trim().split('=');
            if (name === CONFIG.cookieName && CONFIG.supportedLanguages.includes(value)) {
                return value;
            }
        }
        
        return null;
    }
    
    setStoredLanguage(lang) {
        if (!CONFIG.supportedLanguages.includes(lang)) return;
        
        try {
            localStorage.setItem(CONFIG.cookieName, lang);
        } catch (e) {
            console.debug('localStorage not available');
        }
        
        // Set cookie as fallback
        const expiry = new Date();
        expiry.setTime(expiry.getTime() + (CONFIG.cookieExpiry * 24 * 60 * 60 * 1000));
        document.cookie = `${CONFIG.cookieName}=${lang};expires=${expiry.toUTCString()};path=/`;
        
        this.currentLanguage = lang;
    }
    
    createLanguageSwitcher() {
        // Ensure DOM is ready before manipulating elements
        if (!document.body) {
            setTimeout(() => this.createLanguageSwitcher(), 100);
            return;
        }
        
        // Check if we're on the homepage to determine placement
        const isHomepage = window.location.pathname === '/' || window.location.pathname === '/static/index.html';
        let container;
        
        if (isHomepage) {
            // For homepage: place in footer bottom right
            container = document.querySelector('footer') || 
                       document.querySelector('.footer');
            
            if (!container) {
                // Create footer container if not found
                container = document.createElement('div');
                container.style.cssText = `
                    position: fixed;
                    bottom: 20px;
                    right: 20px;
                    z-index: 9999;
                `;
                if (document.body) {
                    document.body.appendChild(container);
                } else {
                    setTimeout(() => this.createLanguageSwitcher(), 100);
                    return;
                }
            }
        } else {
            // For other pages: keep in navigation
            container = document.querySelector('nav .navbar-nav') || 
                       document.querySelector('nav') || 
                       document.querySelector('.navbar') ||
                       document.querySelector('header');
            
            if (!container) {
                // Create floating language switcher if no navbar found
                container = document.createElement('div');
                container.style.cssText = `
                    position: fixed;
                    top: 20px;
                    right: 20px;
                    z-index: 9999;
                `;
                if (document.body) {
                    document.body.appendChild(container);
                } else {
                    setTimeout(() => this.createLanguageSwitcher(), 100);
                    return;
                }
            }
        }
        
        // Create language switcher HTML
        const switcherHTML = `
            <div id="language-switcher" class="relative">
                <button id="language-dropdown-btn" 
                        class="inline-flex items-center px-3 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500">
                    <span class="flag-icon">${languageConfig[this.currentLanguage].flag}</span>
                    <span class="ml-2">${languageConfig[this.currentLanguage].label}</span>
                    <svg class="ml-2 -mr-1 h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
                        <path fill-rule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clip-rule="evenodd"/>
                    </svg>
                </button>
                
                <div id="language-dropdown-menu" 
                     class="hidden absolute right-0 mt-2 w-48 rounded-md shadow-lg bg-white ring-1 ring-black ring-opacity-5 focus:outline-none z-50">
                    <div class="py-1" role="menu">
                        ${CONFIG.supportedLanguages.map(lang => `
                            <button class="language-option ${lang === this.currentLanguage ? 'bg-gray-100' : ''} 
                                   text-gray-900 block px-4 py-2 text-sm w-full text-left hover:bg-gray-50 transition-colors duration-150"
                                   data-lang="${lang}" role="menuitem">
                                <span class="flag-icon">${languageConfig[lang].flag}</span>
                                <span class="ml-3">${languageConfig[lang].label}</span>
                                ${lang === this.currentLanguage ? '<span class="ml-auto text-blue-600">✓</span>' : ''}
                            </button>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;
        
        // Insert at the end of the navbar
        container.insertAdjacentHTML('beforeend', switcherHTML);
        
        // Adjust positioning for different container types
        this.adjustSwitcherPosition(isHomepage);
    }
    
    adjustSwitcherPosition(isHomepage = false) {
        const switcher = document.getElementById('language-switcher');
        const container = switcher?.parentElement;
        
        if (!switcher || !container) return;
        
        if (isHomepage) {
            // Homepage footer positioning
            if (container.tagName === 'FOOTER' || container.classList.contains('footer')) {
                // Position in bottom right of footer
                switcher.style.cssText = `
                    position: absolute;
                    bottom: 20px;
                    right: 20px;
                    z-index: 1000;
                `;
                // Ensure footer has relative positioning
                container.style.position = 'relative';
            } else {
                // Fixed positioning if no footer found
                switcher.style.cssText = `
                    position: fixed;
                    bottom: 20px;
                    right: 20px;
                    z-index: 9999;
                `;
            }
        } else {
            // Other pages - navigation positioning
            if (container.classList.contains('navbar-nav')) {
                switcher.classList.add('nav-item', 'ml-auto');
            } else if (container.tagName === 'NAV') {
                switcher.style.marginLeft = 'auto';
            }
        }
        
        // Mobile adjustments
        if (window.innerWidth <= CONFIG.mobileBreakpoint) {
            const dropdown = document.getElementById('language-dropdown-menu');
            if (dropdown) {
                if (isHomepage) {
                    // Dropdown positioning for footer placement
                    dropdown.style.cssText = `
                        position: absolute;
                        bottom: 100%;
                        right: 0;
                        margin-bottom: 8px;
                        min-width: 160px;
                    `;
                } else {
                    dropdown.classList.add('right-0', 'left-auto');
                    dropdown.style.minWidth = '160px';
                }
            }
        }
    }
    
    bindEvents() {
        // Dropdown toggle
        const dropdownBtn = document.getElementById('language-dropdown-btn');
        const dropdownMenu = document.getElementById('language-dropdown-menu');
        
        if (dropdownBtn && dropdownMenu) {
            dropdownBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                dropdownMenu.classList.toggle('hidden');
            });
            
            // Close dropdown when clicking outside
            document.addEventListener('click', (e) => {
                if (!dropdownBtn.contains(e.target)) {
                    dropdownMenu.classList.add('hidden');
                }
            });
        }
        
        // Language selection
        document.addEventListener('click', (e) => {
            if (e.target.closest('.language-option')) {
                const option = e.target.closest('.language-option');
                const lang = option.dataset.lang;
                this.switchLanguage(lang);
                dropdownMenu?.classList.add('hidden');
            }
        });
        
        // Keyboard accessibility
        dropdownBtn?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                dropdownMenu?.classList.toggle('hidden');
            }
        });
        
        // Window resize handler
        window.addEventListener('resize', () => {
            this.adjustSwitcherPosition();
        });
    }
    
    loadGoogleTranslate() {
        // Check if already loaded
        if (window.google && window.google.translate) {
            this.initializeGoogleTranslate();
            return;
        }
        
        // Add Google Translate script
        const script = document.createElement('script');
        script.src = 'https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit';
        script.onerror = () => {
            console.warn('Google Translate failed to load');
            this.showNotification('Translation service unavailable', 'warning');
        };
        
        // Define global callback
        window.googleTranslateElementInit = () => {
            this.initializeGoogleTranslate();
        };
        
        document.head.appendChild(script);
    }
    
    initializeGoogleTranslate() {
        try {
            new google.translate.TranslateElement({
                pageLanguage: 'en',
                includedLanguages: CONFIG.supportedLanguages.join(','),
                layout: google.translate.TranslateElement.InlineLayout.SIMPLE,
                autoDisplay: false,
                multilanguagePage: true
            }, 'google-translate-hidden');
            
            this.isInitialized = true;
            this.hideGoogleElements();
            
            // Apply current language if not English
            if (this.currentLanguage !== 'en') {
                setTimeout(() => this.applyTranslation(this.currentLanguage), 500);
            }
            
        } catch (error) {
            console.error('Google Translate initialization failed:', error);
        }
    }
    
    hideGoogleElements() {
        // Hide Google's UI elements
        const elementsToHide = [
            '.goog-te-banner-frame',
            '.goog-te-gadget',
            '#google-translate-hidden'
        ];
        
        elementsToHide.forEach(selector => {
            const elements = document.querySelectorAll(selector);
            elements.forEach(el => {
                el.style.display = 'none';
                el.style.visibility = 'hidden';
            });
        });
        
        // Remove body margin added by Google Translate
        document.body.style.top = '0px';
    }
    
    switchLanguage(targetLang) {
        if (!CONFIG.supportedLanguages.includes(targetLang) || 
            this.translationInProgress || 
            targetLang === this.currentLanguage) {
            return;
        }
        
        this.translationInProgress = true;
        this.updateSwitcherUI(targetLang);
        this.setStoredLanguage(targetLang);
        
        if (this.isInitialized) {
            this.applyTranslation(targetLang);
        } else {
            // Wait for Google Translate to initialize
            const checkInitialized = setInterval(() => {
                if (this.isInitialized) {
                    clearInterval(checkInitialized);
                    this.applyTranslation(targetLang);
                }
            }, 100);
            
            // Timeout after 5 seconds
            setTimeout(() => {
                clearInterval(checkInitialized);
                if (!this.isInitialized) {
                    this.translationInProgress = false;
                    this.showNotification('Translation service unavailable', 'error');
                }
            }, 5000);
        }
    }
    
    applyTranslation(targetLang) {
        try {
            const selectElement = document.querySelector('.goog-te-combo');
            if (selectElement) {
                // Map our language codes to Google's
                const googleLangCode = targetLang === 'en' ? '' : targetLang;
                selectElement.value = googleLangCode;
                selectElement.dispatchEvent(new Event('change'));
                
                // Wait for translation to complete
                setTimeout(() => {
                    if (CONFIG.preserveTerms) {
                        this.preserveFinancialTerms(targetLang);
                    }
                    this.translationInProgress = false;
                    this.showNotification(
                        targetLang === 'fr' ? 'Langue changée en Français' : 'Language changed to English',
                        'success'
                    );
                }, CONFIG.translationDelay);
            } else {
                throw new Error('Google Translate element not found');
            }
        } catch (error) {
            console.error('Translation failed:', error);
            this.translationInProgress = false;
            this.showNotification('Translation failed', 'error');
        }
    }
    
    updateSwitcherUI(targetLang) {
        const btn = document.getElementById('language-dropdown-btn');
        const options = document.querySelectorAll('.language-option');
        
        if (btn) {
            const flagSpan = btn.querySelector('.flag-icon');
            const labelSpan = btn.querySelector('span:not(.flag-icon)');
            
            if (flagSpan) flagSpan.textContent = languageConfig[targetLang].flag;
            if (labelSpan) labelSpan.textContent = languageConfig[targetLang].label;
        }
        
        // Update option states
        options.forEach(option => {
            const lang = option.dataset.lang;
            const isSelected = lang === targetLang;
            
            option.classList.toggle('bg-gray-100', isSelected);
            
            const checkmark = option.querySelector('span:last-child');
            if (checkmark && checkmark.textContent === '✓') {
                checkmark.style.display = isSelected ? 'inline' : 'none';
            } else if (isSelected && !checkmark) {
                option.insertAdjacentHTML('beforeend', '<span class="ml-auto text-blue-600">✓</span>');
            }
        });
        
        this.currentLanguage = targetLang;
    }
    
    preserveFinancialTerms(targetLang) {
        if (!CONFIG.preserveTerms || !financialTerms[targetLang]) return;
        
        const terms = financialTerms[targetLang];
        
        Object.entries(terms).forEach(([english, translation]) => {
            // Skip if it's the same in both languages
            if (english === translation) return;
            
            // Find and replace terms
            const walker = document.createTreeWalker(
                document.body,
                NodeFilter.SHOW_TEXT,
                {
                    acceptNode: (node) => {
                        // Skip script and style elements
                        if (node.parentElement.tagName === 'SCRIPT' || 
                            node.parentElement.tagName === 'STYLE') {
                            return NodeFilter.FILTER_REJECT;
                        }
                        return node.textContent.includes(english) ? 
                               NodeFilter.FILTER_ACCEPT : 
                               NodeFilter.FILTER_REJECT;
                    }
                }
            );
            
            const textNodes = [];
            let node;
            while (node = walker.nextNode()) {
                textNodes.push(node);
            }
            
            textNodes.forEach(textNode => {
                if (textNode.textContent.includes(english)) {
                    textNode.textContent = textNode.textContent.replace(
                        new RegExp(english, 'g'), 
                        translation
                    );
                }
            });
        });
    }
    
    setupMutationObserver() {
        // Watch for dynamic content changes
        this.observer = new MutationObserver((mutations) => {
            let shouldPreserveTerms = false;
            
            mutations.forEach((mutation) => {
                if (mutation.type === 'childList' && mutation.addedNodes.length > 0) {
                    shouldPreserveTerms = true;
                }
            });
            
            if (shouldPreserveTerms && CONFIG.preserveTerms && this.currentLanguage !== 'en') {
                setTimeout(() => this.preserveFinancialTerms(this.currentLanguage), 100);
            }
        });
        
        this.observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }
    
    showNotification(message, type = 'info') {
        // Remove existing notifications
        const existing = document.querySelector('.language-change-toast');
        if (existing) {
            existing.remove();
        }
        
        const toast = document.createElement('div');
        toast.className = 'language-change-toast';
        toast.textContent = message;
        
        // Style based on type
        const colors = {
            success: '#10b981',
            error: '#ef4444',
            warning: '#f59e0b',
            info: '#3b82f6'
        };
        
        toast.style.backgroundColor = colors[type] || colors.info;
        document.body.appendChild(toast);
        
        // Auto remove after 3 seconds
        setTimeout(() => {
            if (toast.parentElement) {
                toast.style.animation = 'slideOut 0.3s ease-in forwards';
                setTimeout(() => toast.remove(), 300);
            }
        }, 3000);
    }
    
    destroy() {
        if (this.observer) {
            this.observer.disconnect();
        }
        
        const switcher = document.getElementById('language-switcher');
        if (switcher) {
            switcher.remove();
        }
    }
}

// Auto-initialize when DOM is ready
let googleTranslateManager;

function initializeGoogleTranslate() {
    if (!googleTranslateManager) {
        googleTranslateManager = new GoogleTranslateManager();
    }
}

// Initialize immediately if DOM is already loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeGoogleTranslate);
} else {
    initializeGoogleTranslate();
}

// Create hidden div for Google Translate element if it doesn't exist
function createHiddenTranslateDiv() {
    if (!document.getElementById('google-translate-hidden') && document.body) {
        const hiddenDiv = document.createElement('div');
        hiddenDiv.id = 'google-translate-hidden';
        hiddenDiv.style.display = 'none';
        document.body.appendChild(hiddenDiv);
    } else if (!document.body) {
        // Wait for body to be available
        setTimeout(createHiddenTranslateDiv, 100);
    }
}

// Call when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', createHiddenTranslateDiv);
} else {
    createHiddenTranslateDiv();
}

// Export for global access
window.googleTranslateManager = googleTranslateManager;

// Additional CSS animations
if (!document.getElementById('google-translate-animations')) {
    const animationStyle = document.createElement('style');
    animationStyle.id = 'google-translate-animations';
    animationStyle.textContent = `
        @keyframes slideOut {
            from {
                transform: translateX(0);
                opacity: 1;
            }
            to {
                transform: translateX(100%);
                opacity: 0;
            }
        }
    `;
    document.head.appendChild(animationStyle);
}