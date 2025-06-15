# Google Translate Testing Instructions for CrediQ Cameroon

## Overview
Complete testing guide for the French/English Google Translate integration implemented in CrediQ. This system provides automatic language detection, mobile-friendly switching, and financial terminology preservation.

## Features Implemented

### 1. Automatic Language Detection
- Browser language detection (French/English priority)
- Geographic detection for Cameroon regions
- Cookie/session preference storage
- URL parameter override (`?lang=fr` or `?lang=en`)

### 2. Mobile-Friendly Language Switcher
- Responsive dropdown in navigation bar
- Flag icons (🇫🇷 for French, 🇬🇧 for English)
- Touch-optimized interface for mobile devices
- Automatic dropdown positioning

### 3. Financial Terminology Preservation
- Key terms protected from translation:
  - Credit Score → Score de Crédit
  - Financial Health → Santé Financière
  - Mobile Money → Mobile Money (unchanged)
  - MTN Mobile Money → MTN Mobile Money (unchanged)
  - Orange Money → Orange Money (unchanged)
  - BEAC → BEAC (unchanged)
  - XAF → XAF (unchanged)

## Testing Procedures

### Pre-Testing Setup

1. **Clear Browser Data**
   ```javascript
   // Run in browser console
   localStorage.clear();
   sessionStorage.clear();
   document.cookie.split(";").forEach(function(c) { 
       document.cookie = c.replace(/^ +/, "").replace(/=.*/, "=;expires=" + new Date().toUTCString() + ";path=/"); 
   });
   ```

2. **Test Environment URLs**
   - Homepage: `http://localhost:5000/`
   - Assessment: `http://localhost:5000/assessment`
   - Dashboard: `http://localhost:5000/dashboard`

### Test Case 1: Automatic Language Detection

#### Test 1A: Browser Language Detection
1. Set browser language to French (Chrome: Settings → Languages → Add French, move to top)
2. Open CrediQ homepage in private/incognito window
3. **Expected**: Page should detect French and show French content
4. **Verify**: Language switcher shows "🇫🇷 Français" as selected

#### Test 1B: URL Parameter Override
1. Visit: `http://localhost:5000/?lang=fr`
2. **Expected**: Page switches to French regardless of browser settings
3. Visit: `http://localhost:5000/?lang=en`
4. **Expected**: Page switches to English
5. **Verify**: Language preference is stored for subsequent visits

#### Test 1C: Geographic Detection (Simulated)
1. Use browser dev tools → Network → Add custom header:
   - Header: `CF-IPCountry`
   - Value: `CM` (Cameroon)
2. Refresh page
3. **Expected**: Should default to French for Cameroon

### Test Case 2: Language Switcher Interface

#### Test 2A: Desktop Interface
1. Navigate to homepage
2. Locate language switcher in top navigation
3. Click the dropdown button
4. **Expected**: 
   - Dropdown opens with smooth animation
   - Shows both English and French options with flags
   - Current language highlighted

#### Test 2B: Mobile Interface
1. Resize browser to mobile view (< 768px) or use mobile device
2. Click language switcher
3. **Expected**:
   - Dropdown appears properly positioned
   - Touch targets are at least 48x48px
   - Easy to interact with on mobile

#### Test 2C: Language Switching
1. Select "Français" from dropdown
2. **Expected**:
   - Page translates to French
   - Success notification appears: "Langue changée en Français"
   - Language preference saved
3. Select "English"
4. **Expected**:
   - Page translates back to English
   - Success notification: "Language changed to English"

### Test Case 3: Financial Terminology Preservation

#### Test 3A: Key Terms Verification
1. Switch to French
2. Check these terms remain properly translated:
   ```
   English → French
   Credit Score → Score de Crédit
   Financial Health → Santé Financière
   Mobile Money → Mobile Money (unchanged)
   Assessment → Évaluation
   Dashboard → Tableau de Bord
   ```

#### Test 3B: Assessment Page Terms
1. Navigate to `/assessment` page
2. Switch to French
3. **Verify preserved terms**:
   - Form labels translate correctly
   - Financial terminology maintains consistency
   - Navigation buttons translate appropriately

### Test Case 4: Dynamic Content Support

#### Test 4A: AJAX Content Translation
1. Complete a credit assessment (generates dynamic content)
2. Switch languages during/after assessment
3. **Expected**: Newly generated content translates appropriately
4. **Verify**: Financial terms in results maintain consistency

#### Test 4B: Modal and Popup Translation
1. Trigger payment modal or other popups
2. Switch languages
3. **Expected**: Modal content translates while preserving financial terms

### Test Case 5: Persistence and Memory

#### Test 5A: Session Persistence
1. Select French language
2. Navigate between pages (home → assessment → dashboard)
3. **Expected**: Language preference maintained across navigation
4. **Verify**: No need to reselect language on each page

#### Test 5B: Cookie Persistence
1. Select preferred language
2. Close browser completely
3. Reopen and visit CrediQ
4. **Expected**: Previous language preference restored

### Test Case 6: Mobile Responsiveness

#### Test 6A: Mobile Navigation
1. Test on actual mobile device or mobile emulation
2. **Expected**:
   - Language switcher easily accessible
   - Dropdown doesn't extend beyond screen
   - Touch interactions work smoothly

#### Test 6B: Orientation Changes
1. Switch between portrait and landscape on mobile
2. **Expected**: Language switcher adapts to orientation changes

### Test Case 7: Error Handling

#### Test 7A: Google Translate Unavailable
1. Block Google Translate domains in network tab
2. **Expected**: 
   - Page remains functional
   - Language switcher shows fallback behavior
   - No JavaScript errors in console

#### Test 7B: Invalid Language Parameters
1. Visit: `http://localhost:5000/?lang=invalid`
2. **Expected**: Falls back to default language (English)

## Performance Testing

### Test Case 8: Loading Performance

#### Test 8A: Initial Load
1. Measure page load times with Google Translate
2. **Expected**: Minimal impact on page performance
3. **Benchmark**: < 2 second additional load time

#### Test 8B: Translation Speed
1. Time language switching operations
2. **Expected**: Translation completes within 1-2 seconds

## Browser Compatibility Testing

### Test Case 9: Cross-Browser Support

Test the complete flow in:
- ✅ Chrome (latest)
- ✅ Firefox (latest)
- ✅ Safari (if available)
- ✅ Edge (latest)
- ✅ Mobile browsers (Chrome Mobile, Safari Mobile)

## Troubleshooting Common Issues

### Issue 1: Language Switcher Not Appearing
**Symptoms**: Dropdown doesn't show in navigation
**Solutions**:
1. Check CSS file is loaded: `/static/css/google-translate.css`
2. Verify JavaScript file loaded: `/static/js/google-translate.js`
3. Check browser console for errors

### Issue 2: Translations Not Working
**Symptoms**: Clicking language options has no effect
**Solutions**:
1. Verify Google Translate API loads (check Network tab)
2. Check for JavaScript errors in console
3. Ensure internet connectivity

### Issue 3: Financial Terms Not Preserved
**Symptoms**: Key terms translate incorrectly
**Solutions**:
1. Check `financialTerms` object in `google-translate.js`
2. Verify `preserveFinancialTerms()` function executes
3. Increase timeout in preservation function

### Issue 4: Mobile Interface Issues
**Symptoms**: Dropdown doesn't work on mobile
**Solutions**:
1. Check viewport meta tag
2. Verify touch event handlers
3. Test CSS media queries

## Integration Verification

### Flask Middleware Testing

1. **Language Detection API**
   ```bash
   curl -H "Accept-Language: fr-FR,fr;q=0.9" http://localhost:5000/
   # Should detect French preference
   ```

2. **Cookie Setting**
   ```bash
   curl -b "crediq_language=fr" http://localhost:5000/
   # Should respect cookie preference
   ```

3. **Template Functions**
   ```python
   # In Flask shell
   from language_middleware import LanguageMiddleware
   middleware = LanguageMiddleware()
   print(middleware.get_language_context())
   ```

## Success Criteria

✅ **Complete Success** if all tests pass:
- Automatic language detection works
- Manual language switching functions
- Mobile interface is fully responsive
- Financial terminology preserved correctly
- Preferences persist across sessions
- No JavaScript errors in console
- Performance impact is minimal

## Reporting Issues

When reporting issues, include:
1. Browser and version
2. Device type (desktop/mobile)
3. Steps to reproduce
4. Expected vs actual behavior
5. Console error messages
6. Network connectivity status

## Post-Testing Cleanup

```javascript
// Reset to default state
localStorage.removeItem('crediq_language');
sessionStorage.removeItem('landscape-success-shown');
window.location.reload();
```

This comprehensive testing ensures the Google Translate integration works reliably for CrediQ users in Cameroon, supporting both French and English with proper financial terminology preservation.