"""
Simple fix script for crypto signal bot issues.
"""

def add_legal_disclaimer():
    """Add LEGAL_DISCLAIMER to config.py"""
    
    disclaimer_code = '''

# AUTO-ADDED: Legal disclaimer
LEGAL_DISCLAIMER = """
⚠️ DISCLAIMER: This bot provides educational signals only. 
NOT financial advice. Do your own research. Trading crypto involves high risk.
Past performance doesn't guarantee future results. Never invest more than you can afford to lose.
"""
'''
    
    try:
        with open('config.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'LEGAL_DISCLAIMER' not in content:
            with open('config.py', 'a', encoding='utf-8') as f:
                f.write(disclaimer_code)
            return "✅ Added LEGAL_DISCLAIMER to config.py"
        else:
            return "ℹ️ LEGAL_DISCLAIMER already exists in config.py"
            
    except Exception as e:
        return f"❌ Failed to fix config.py: {e}"

def create_fetcher_fix():
    """Create fetcher fix instructions"""
    
    fix_content = """
# FETCHER.PY FIX - Replace the symbol_map in fetch_coingecko_ticker method:

symbol_map = {
    'BTCUSDT': 'bitcoin',
    'ETHUSDT': 'ethereum', 
    'SOLUSDT': 'solana',
    'XRPUSDT': 'ripple',
    'BNBUSDT': 'binancecoin',
    'ADAUSDT': 'cardano',
    'DOGEUSDT': 'dogecoin',
}

# This fixes the CoinGecko API mapping errors
"""
    
    try:
        with open('FETCHER_FIX.txt', 'w', encoding='utf-8') as f:
            f.write(fix_content)
        return "✅ Created FETCHER_FIX.txt"
    except Exception as e:
        return f"❌ Failed to create fetcher fix: {e}"

def create_persistence_fix():
    """Create persistence fix instructions"""
    
    fix_content = """
# PERSISTENCE.PY FIX - Add this function at the top:

def safe_json_serialize(obj):
    from datetime import datetime
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: safe_json_serialize(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [safe_json_serialize(item) for item in obj]
    else:
        return obj

# Then replace the save_signal method with proper datetime handling.
# Before json.dumps(), use: safe_data = safe_json_serialize(signal_data)
"""
    
    try:
        with open('PERSISTENCE_FIX.txt', 'w', encoding='utf-8') as f:
            f.write(fix_content)
        return "✅ Created PERSISTENCE_FIX.txt"
    except Exception as e:
        return f"❌ Failed to create persistence fix: {e}"

def create_telegram_fix():
    """Create telegram fix instructions"""
    
    fix_content = """
# TELEGRAM_NOTIFY.PY FIX - Install httpx first:
# pip install httpx

# Then replace send_signal_sync method with:

def send_signal_sync(self, signal_data):
    if not self.enabled:
        return False
        
    try:
        import httpx
        
        message = self._format_signal_message(signal_data)
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        
        payload = {
            'chat_id': self.chat_id,
            'text': message,
            'parse_mode': 'HTML',
            'disable_web_page_preview': True
        }
        
        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, data=payload)
            response.raise_for_status()
            
        return True
        
    except Exception as e:
        print(f"Telegram error: {e}")
        return False
"""
    
    try:
        with open('TELEGRAM_FIX.txt', 'w', encoding='utf-8') as f:
            f.write(fix_content)
        return "✅ Created TELEGRAM_FIX.txt"
    except Exception as e:
        return f"❌ Failed to create telegram fix: {e}"

def main():
    print("🔧 SIMPLE CRYPTO BOT FIXES")
    print("=" * 40)
    
    results = []
    results.append(add_legal_disclaimer())
    results.append(create_fetcher_fix())
    results.append(create_persistence_fix())
    results.append(create_telegram_fix())
    
    print("\nResults:")
    for result in results:
        print(result)
    
    print("\n📋 MANUAL STEPS:")
    print("1. Install httpx: pip install httpx")
    print("2. Apply fixes from the .txt files created")
    print("3. Restart Streamlit: streamlit run app.py")
    
    print("\n🎯 PRIORITY FIXES:")
    print("- Fix config.py: DONE automatically")
    print("- Fix fetcher.py: Apply FETCHER_FIX.txt")
    print("- Fix persistence.py: Apply PERSISTENCE_FIX.txt") 
    print("- Fix telegram: Apply TELEGRAM_FIX.txt")

if __name__ == "__main__":
    main()