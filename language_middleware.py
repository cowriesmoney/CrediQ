"""
Language Detection Middleware for CrediQ Cameroon
Handles automatic French/English detection and preference management
"""

from flask import request, session, g
import re
from typing import Optional, Tuple

class LanguageMiddleware:
    """
    Middleware for handling language detection and preferences in CrediQ
    Supports French and English with Cameroon-specific defaults
    """
    
    SUPPORTED_LANGUAGES = ['en', 'fr']
    DEFAULT_LANGUAGE = 'en'
    CAMEROON_FRENCH_REGIONS = [
        'CM',  # Cameroon country code
        'CF',  # Central African Republic (French influence)
        'TD',  # Chad (French influence)
        'GA',  # Gabon (French influence)
    ]
    
    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize the middleware with Flask app"""
        app.before_request(self.before_request)
        app.after_request(self.after_request)
    
    def before_request(self):
        """Process language detection before each request"""
        g.language = self.detect_language()
        g.is_mobile = self.is_mobile_request()
    
    def after_request(self, response):
        """Add language headers to response"""
        if hasattr(g, 'language'):
            response.headers['Content-Language'] = g.language
            response.headers['X-CrediQ-Language'] = g.language
        return response
    
    def detect_language(self) -> str:
        """
        Detect user's preferred language using multiple sources
        Priority: URL param > Cookie > Browser header > Geolocation > Default
        """
        
        # 1. Check URL parameter (highest priority)
        url_lang = request.args.get('lang')
        if url_lang and url_lang in self.SUPPORTED_LANGUAGES:
            self.set_language_preference(url_lang)
            return url_lang
        
        # 2. Check stored preference in cookies/session
        stored_lang = self.get_stored_language()
        if stored_lang:
            return stored_lang
        
        # 3. Check browser Accept-Language header
        browser_lang = self.parse_accept_language()
        if browser_lang:
            self.set_language_preference(browser_lang)
            return browser_lang
        
        # 4. Check geolocation/IP-based detection
        geo_lang = self.detect_geo_language()
        if geo_lang:
            self.set_language_preference(geo_lang)
            return geo_lang
        
        # 5. Default fallback
        return self.DEFAULT_LANGUAGE
    
    def get_stored_language(self) -> Optional[str]:
        """Get language preference from cookies or session"""
        # Check session first (user login)
        if 'language' in session:
            lang = session['language']
            if lang in self.SUPPORTED_LANGUAGES:
                return lang
        
        # Check cookies (anonymous users)
        cookie_lang = request.cookies.get('crediq_language')
        if cookie_lang and cookie_lang in self.SUPPORTED_LANGUAGES:
            return cookie_lang
        
        return None
    
    def set_language_preference(self, language: str):
        """Store language preference in session"""
        if language in self.SUPPORTED_LANGUAGES:
            session['language'] = language
            g.language = language
    
    def parse_accept_language(self) -> Optional[str]:
        """Parse browser Accept-Language header"""
        accept_lang = request.headers.get('Accept-Language', '')
        
        # Parse Accept-Language header (e.g., "fr-FR,fr;q=0.9,en;q=0.8")
        languages = []
        for lang_entry in accept_lang.split(','):
            lang_entry = lang_entry.strip()
            if ';q=' in lang_entry:
                lang, quality = lang_entry.split(';q=', 1)
                try:
                    quality = float(quality)
                except ValueError:
                    quality = 1.0
            else:
                lang = lang_entry
                quality = 1.0
            
            # Extract base language (fr-FR -> fr)
            base_lang = lang.split('-')[0].lower()
            if base_lang in self.SUPPORTED_LANGUAGES:
                languages.append((base_lang, quality))
        
        # Sort by quality score (highest first)
        languages.sort(key=lambda x: x[1], reverse=True)
        
        return languages[0][0] if languages else None
    
    def detect_geo_language(self) -> Optional[str]:
        """
        Detect language based on geographic location
        Uses CloudFlare headers or other IP-based detection
        """
        # Check CloudFlare country header
        country = request.headers.get('CF-IPCountry')
        if not country:
            # Check other common headers
            country = request.headers.get('X-Country-Code')
        
        if country:
            # French-speaking regions in Central/West Africa
            if country in self.CAMEROON_FRENCH_REGIONS:
                return 'fr'
            # Cameroon specifically - check for French regions
            elif country == 'CM':
                # For Cameroon, default to French in most regions
                # English is primarily in Northwest and Southwest regions
                return 'fr'
        
        return None
    
    def is_mobile_request(self) -> bool:
        """Detect if request is from mobile device"""
        user_agent = request.headers.get('User-Agent', '').lower()
        mobile_patterns = [
            'mobile', 'android', 'iphone', 'ipad', 'tablet',
            'samsung', 'huawei', 'xiaomi', 'oppo', 'vivo'
        ]
        return any(pattern in user_agent for pattern in mobile_patterns)
    
    def get_language_context(self) -> dict:
        """Get language context for templates"""
        return {
            'current_language': getattr(g, 'language', self.DEFAULT_LANGUAGE),
            'supported_languages': self.SUPPORTED_LANGUAGES,
            'is_mobile': getattr(g, 'is_mobile', False),
            'language_labels': {
                'en': 'English',
                'fr': 'Français'
            },
            'language_flags': {
                'en': '🇬🇧',
                'fr': '🇫🇷'
            }
        }

# Flask template functions
def create_language_functions(app):
    """Create template functions for language handling"""
    
    @app.template_global()
    def get_language():
        """Get current language in templates"""
        return getattr(g, 'language', 'en')
    
    @app.template_global()
    def is_french():
        """Check if current language is French"""
        return getattr(g, 'language', 'en') == 'fr'
    
    @app.template_global()
    def language_url(lang):
        """Generate URL with language parameter"""
        args = request.args.copy()
        args['lang'] = lang
        return request.base_url + '?' + '&'.join(f'{k}={v}' for k, v in args.items())
    
    @app.template_filter()
    def translate_term(term):
        """Translate financial terms"""
        translations = {
            'en': {
                'Credit Score': 'Credit Score',
                'Financial Health': 'Financial Health',
                'Mobile Money': 'Mobile Money',
                'Assessment': 'Assessment',
                'Dashboard': 'Dashboard',
                'Sign In': 'Sign In',
                'Sign Up': 'Sign Up',
                'Get Started': 'Get Started'
            },
            'fr': {
                'Credit Score': 'Score de Crédit',
                'Financial Health': 'Santé Financière',
                'Mobile Money': 'Mobile Money',
                'Assessment': 'Évaluation',
                'Dashboard': 'Tableau de Bord',
                'Sign In': 'Se Connecter',
                'Sign Up': 'S\'inscrire',
                'Get Started': 'Commencer'
            }
        }
        
        current_lang = getattr(g, 'language', 'en')
        return translations.get(current_lang, {}).get(term, term)

# Usage example for Flask app integration:
"""
from language_middleware import LanguageMiddleware, create_language_functions

app = Flask(__name__)
language_middleware = LanguageMiddleware(app)
create_language_functions(app)

# In routes:
@app.route('/')
def index():
    lang_context = language_middleware.get_language_context()
    return render_template('index.html', **lang_context)
"""