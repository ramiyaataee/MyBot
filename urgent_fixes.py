"""
Urgent fixes script to resolve all current issues.
Run this script to automatically fix the main problems.
"""

import os
import shutil
from datetime import datetime

def backup_file(filepath):
    """Create backup of existing file"""
    if os.path.exists(filepath):
        backup_path = f"{filepath}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(filepath, backup_path)
        return backup_path
    return None

def fix_config_py():
    """Fix config.py by adding missing LEGAL_DISCLAIMER"""
    
    config_content = '''
# Add this to the END of your config.py file:

LEGAL_DISCLAIMER = """
⚠️ DISCLAIMER: This bot provides educational signals only. 
NOT financial advice. Do your own research. Trading crypto involves high risk.
Past performance doesn't guarantee future results. Never invest more than you can afford to lose.
"""

# Also fix the SYMBOLS list:
SYMBOLS: List[str] = [
    'BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT', 
    'BNBUSDT', 'ADAUSDT', 'DOGEUSDT'
    # Removed problematic symbols
]
'''
    
    try:
        with open('config.py', 'a', encoding='utf-8') as f:
            f.write('\n\n# AUTO-ADDED FIXES\n')
            f.write('LEGAL_DISCLAIMER = """\n')
            f.write('⚠️ DISCLAIMER: This bot provides educational signals only.\n') 
            f.write('NOT financial advice. Do your own research. Trading crypto involves high risk.\n')
            f.write('Past performance doesn\'t guarantee future results. Never invest more than you can afford to lose.\n')
            f.write('"""\n')
        
        return "✅ Fixed config.py - Added LEGAL_DISCLAIMER"
    except Exception as e:
        return f"❌ Failed to fix config.py: {e}"

def create_fixed_fetcher():
    """Create fixed version of fetcher with better symbol mapping"""
    
    fixed_content = '''
# PASTE THIS into your fetcher.py to replace the fetch_coingecko_ticker method:

def fetch_coingecko_ticker(self, symbol: str) -> MarketData:
    """Fixed CoinGecko fetch with correct symbol mapping"""
    self._rate_limit_check('coingecko')
    
    # CORRECTED symbol mapping
    symbol_map = {
        'BTCUSDT': 'bitcoin',
        'ETHUSDT': 'ethereum', 
        'SOLUSDT': 'solana',           # FIXED: was 'sol'
        'XRPUSDT': 'ripple',           # FIXED: was 'xrp'  
        'BNBUSDT': 'binancecoin',      # FIXED: was 'bnb'
        'ADAUSDT': 'cardano',
        'DOGEUSDT': 'dogecoin',
        'AVAXUSDT': 'avalanche-2',
    }
    
    coin_id = symbol_map.get(symbol)
    if not coin_id:
        logger.warning(f"Symbol {symbol} not mapped for CoinGecko")
        raise Exception(f"Symbol {symbol} not supported")
    
    url = f"{Config.COINGECKO_BASE_URL}/simple/price"
    params = {
        'ids': coin_id,
        'vs_currencies': 'usd',
        'include_24hr_change': 'true',
        'include_24hr_vol': 'true'
    }
    
    try:
        data = self._make_request(url, params)
        coin_data = data[coin_id]
        
        return MarketData(
            symbol=symbol,
            price=float(coin_data['usd']),
            volume_24h=float(coin_data.get('usd_24h_vol', 0)),
            high_24h=0.0,
            low_24h=0.0,
            change_24h_pct=float(coin_data.get('usd_24h_change', 0)),
            source='CoinGecko',
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"CoinGecko error for {symbol}: {e}")
        raise
'''
    
    try:
        with open('fetcher_fixes.txt', 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        return "✅ Created fetcher_fixes.txt - Apply manually to fetcher.py"
    except Exception as e:
        return f"❌ Failed to create fetcher fixes: {e}"

def create_fixed_persistence():
    """Create fixed persistence with JSON serialization"""
    
    fixed_content = '''
# ADD THIS to the TOP of persistence.py:

import json
from datetime import datetime, timezone

def safe_json_serialize(obj):
    """Handle datetime objects in JSON serialization"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: safe_json_serialize(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [safe_json_serialize(item) for item in obj]
    else:
        return obj

# REPLACE the save_signal method with this FIXED version:

def save_signal(self, signal_data: Dict[str, Any]) -> bool:
    """Fixed save_signal with proper datetime handling"""
    try:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Convert datetime objects to strings BEFORE JSON serialization
            safe_data = safe_json_serialize(signal_data.copy())
            
            timestamp = signal_data.get('timestamp', datetime.now(timezone.utc))
            timestamp_str = timestamp.isoformat() if isinstance(timestamp, datetime) else str(timestamp)
            
            cursor.execute('''
                INSERT OR REPLACE INTO signals (
                    uuid, symbol, timeframe, side, entry_price, stop_loss, targets,
                    risk_pct, reward_pct, risk_reward_ratio, confidence, confidence_explanation,
                    indicators, volume_24h_usd, volume_spike_pct, price_deviation_pct,
                    high_24h, low_24h, change_24h_pct, fear_greed_index, trend, signal_strength,
                    is_valid, validation_reasons, failed_filters, llm_verdict,
                    data_sources, primary_source, position_size_recommendation,
                    timestamp, generated_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                safe_data['uuid'], safe_data['symbol'], safe_data['timeframe'], safe_data['side'],
                safe_data['entry_price'], safe_data['stop_loss'], json.dumps(safe_data['targets']),
                safe_data['risk_pct'], safe_data['reward_pct'], safe_data['risk_reward_ratio'],
                safe_data['confidence'], safe_data.get('confidence_explanation', ''),
                json.dumps(safe_data['indicators']), safe_data['volume_24h_usd'],
                safe_data['volume_spike_pct'], safe_data['price_deviation_pct'],
                safe_data.get('high_24h'), safe_data.get('low_24h'), safe_data.get('change_24h_pct'),
                json.dumps(safe_data.get('fear_greed_index', {})), safe_data['trend'],
                safe_data.get('signal_strength', 0), safe_data['is_valid'],
                json.dumps(safe_data.get('validation_reasons', [])),
                json.dumps(safe_data.get('failed_filters', [])), safe_data.get('llm_verdict', ''),
                json.dumps(safe_data.get('data_sources', [])), safe_data.get('primary_source', ''),
                safe_data.get('position_size_recommendation', 0), timestamp_str,
                safe_data.get('generated_by', 'CryptoSignalBot')
            ))
            
            conn.commit()
            logger.info(f"Successfully saved signal {safe_data['uuid']}")
            return True
            
    except Exception as e:
        logger.error(f"Error saving signal: {e}")
        return False
'''
    
    try:
        with open('persistence_fixes.txt', 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        return "✅ Created persistence_fixes.txt - Apply manually to persistence.py"
    except Exception as e:
        return f"❌ Failed to create persistence fixes: {e}"

def create_fixed_telegram():
    """Create fixed Telegram notifier"""
    
    fixed_content = '''
# INSTALL httpx first: pip install httpx

# REPLACE the send_signal_sync method in telegram_notify.py:

def send_signal_sync(self, signal_data: Dict[str, Any]) -> bool:
    """Fixed sync method with better event loop handling"""
    if not self.enabled:
        return False
        
    try:
        import httpx
        import json
        
        message = self._format_signal_message(signal_data)
        
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            'chat_id': self.chat_id,
            'text': message,
            'parse_mode': 'HTML',
            'disable_web_page_preview': True
        }
        
        # Use httpx synchronous client instead of asyncio
        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, data=payload)
            response.raise_for_status()
            
        logger.info(f"Signal sent to Telegram: {signal_data['symbol']} {signal_data['side']}")
        return True
        
    except Exception as e:
        logger.error(f"Telegram error: {e}")
        return False

def _format_signal_message(self, signal: Dict[str, Any]) -> str:
    """Safe message formatting"""
    try:
        symbol = signal.get('symbol', 'UNKNOWN')
        side = signal.get('side', 'UNKNOWN')
        confidence = signal.get('confidence', 0)
        entry = signal.get('entry_price', 0)
        stop = signal.get('stop_loss', 0)
        risk = signal.get('risk_pct', 0)
        rr = signal.get('risk_reward_ratio', 0)
        
        side_emoji = "🟢" if side == 'BUY' else "🔴"
        
        return f"""
{side_emoji} <b>{symbol} {side}</b>

📊 Entry: ${entry:.6f}
🛑 Stop: ${stop:.6f} (-{risk:.2f}%)
⚖️ R/R: 1:{rr:.2f}
💡 Confidence: {confidence}%

⚠️ Educational signals only. Not financial advice.
"""
    except Exception as e:
        return f"Signal: {signal.get('symbol', 'Unknown')} {signal.get('side', 'Unknown')}"
'''
    
    try:
        with open('telegram_fixes.txt', 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        return "✅ Created telegram_fixes.txt - Apply manually to telegram_notify.py"
    except Exception as e:
        return f"❌ Failed to create telegram fixes: {e}"

def create_requirements_fixed():
    """Create fixed requirements.txt"""
    
    requirements = '''streamlit==1.28.1
requests==2.31.0
pandas==2.1.3
numpy==1.24.3
plotly==5.17.0
httpx==0.25.0
sqlalchemy==2.0.23
python-dotenv==1.0.0
pydantic==2.5.0
ta==0.10.2
pytest==7.4.3
typing-extensions==4.8.0
pytz==2023.3
scikit-learn==1.3.2
'''
    
    try:
        with open('requirements_fixed.txt', 'w', encoding='utf-8') as f:
            f.write(requirements)
        return "✅ Created requirements_fixed.txt - Install with: pip install -r requirements_fixed.txt"
    except Exception as e:
        return f"❌ Failed to create requirements: {e}"

def main():
    """Run all fixes"""
    print("🔧 URGENT FIXES FOR CRYPTO SIGNAL BOT")
    print("="*50)
    
    results = []
    
    # Apply fixes
    results.append(fix_config_py())
    results.append(create_fixed_fetcher())
    results.append(create_fixed_persistence())
    results.append(create_fixed_telegram())
    results.append(create_requirements_fixed())
    
    # Display results
    print("\n📋 FIX RESULTS:")
    for result in results:
        print(result)
    
    print("\n🚀 NEXT STEPS:")
    print("1. pip install httpx")
    print("2. Apply the manual fixes from the .txt files created")
    print("3. Restart your Streamlit app: streamlit run app.py")
    print("4. Test with Manual Scan first")
    
    print("\n⚡ QUICK TEST:")
    print("After applying fixes, test these:")
    print("- Manual scan BTCUSDT should work")
    print("- Database should save without JSON errors") 
    print("- Telegram should send without pool errors")
    print("- CoinGecko should work for SOLUSDT, XRPUSDT")

if __name__ == "__main__":
    main()