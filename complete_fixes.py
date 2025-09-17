"""
Complete fixes for all identified issues in the crypto signal bot.
Apply these changes to fix the current problems.
"""

# =============================================================================
# 1. FIX config.py - Add missing LEGAL_DISCLAIMER
# =============================================================================

# Add this to the END of config.py file:

LEGAL_DISCLAIMER = """
⚠️ DISCLAIMER: This bot provides educational signals only. 
NOT financial advice. Do your own research. Trading crypto involves high risk.
Past performance doesn't guarantee future results. Never invest more than you can afford to lose.
"""

# =============================================================================
# 2. FIX fetcher.py - Improve CoinGecko symbol mapping
# =============================================================================

# Replace the fetch_coingecko_ticker method in fetcher.py:

def fetch_coingecko_ticker(self, symbol: str) -> MarketData:
    """Enhanced CoinGecko fetch with better symbol mapping"""
    self._rate_limit_check('coingecko')
    
    # Improved and complete symbol mapping
    symbol_map = {
        'BTCUSDT': 'bitcoin',
        'ETHUSDT': 'ethereum', 
        'ADAUSDT': 'cardano',
        'DOTUSDT': 'polkadot',
        'LINKUSDT': 'chainlink',
        'LTCUSDT': 'litecoin',
        'BCHUSDT': 'bitcoin-cash',
        'XLMUSDT': 'stellar',
        'SOLUSDT': 'solana',           # Fixed: was 'sol'
        'XRPUSDT': 'ripple',           # Fixed: was 'xrp'  
        'BNBUSDT': 'binancecoin',      # Fixed: was 'bnb'
        'DOGEUSDT': 'dogecoin',
        'AVAXUSDT': 'avalanche-2',
        'MATICUSDT': 'matic-network',
        'ATOMUSDT': 'cosmos',
        'UNIUSDT': 'uniswap',
        'AAVEUSDT': 'aave',
        'SUSHIUSDT': 'sushi',
        # Add more as needed
    }
    
    coin_id = symbol_map.get(symbol)
    if not coin_id:
        # Skip unmapped symbols instead of failing
        logger.warning(f"Symbol {symbol} not mapped for CoinGecko, skipping")
        raise Exception(f"Symbol {symbol} not supported by CoinGecko")
    
    url = f"{Config.COINGECKO_BASE_URL}/simple/price"
    params = {
        'ids': coin_id,
        'vs_currencies': 'usd',
        'include_24hr_change': 'true',
        'include_24hr_vol': 'true'
    }
    
    try:
        data = self._make_request(url, params)
        
        if coin_id not in data:
            raise Exception(f"Coin {coin_id} not found in CoinGecko response")
        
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
        logger.error(f"Failed to fetch CoinGecko data for {symbol}: {e}")
        raise

# =============================================================================
# 3. FIX persistence.py - JSON Serialization
# =============================================================================

# Replace the save_signal method in persistence.py:

import json
from datetime import datetime, timezone

def safe_json_serialize(obj):
    """Custom JSON serializer for datetime objects"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: safe_json_serialize(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [safe_json_serialize(item) for item in obj]
    else:
        return obj

def save_signal(self, signal_data: Dict[str, Any]) -> bool:
    """Save signal to database with proper datetime handling"""
    try:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Safely serialize all data
            safe_signal = safe_json_serialize(signal_data.copy())
            
            # Handle timestamp specifically
            timestamp = signal_data.get('timestamp', datetime.now(timezone.utc))
            if isinstance(timestamp, datetime):
                timestamp_str = timestamp.isoformat()
            else:
                timestamp_str = str(timestamp)
            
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
                safe_signal['uuid'],
                safe_signal['symbol'],
                safe_signal['timeframe'],
                safe_signal['side'],
                safe_signal['entry_price'],
                safe_signal['stop_loss'],
                json.dumps(safe_signal['targets']),
                safe_signal['risk_pct'],
                safe_signal['reward_pct'],
                safe_signal['risk_reward_ratio'],
                safe_signal['confidence'],
                safe_signal.get('confidence_explanation', ''),
                json.dumps(safe_signal['indicators']),
                safe_signal['volume_24h_usd'],
                safe_signal['volume_spike_pct'],
                safe_signal['price_deviation_pct'],
                safe_signal.get('high_24h'),
                safe_signal.get('low_24h'),
                safe_signal.get('change_24h_pct'),
                json.dumps(safe_signal.get('fear_greed_index', {})),
                safe_signal['trend'],
                safe_signal.get('signal_strength', 0),
                safe_signal['is_valid'],
                json.dumps(safe_signal.get('validation_reasons', [])),
                json.dumps(safe_signal.get('failed_filters', [])),
                safe_signal.get('llm_verdict', ''),
                json.dumps(safe_signal.get('data_sources', [])),
                safe_signal.get('primary_source', ''),
                safe_signal.get('position_size_recommendation', 0),
                timestamp_str,
                safe_signal.get('generated_by', 'CryptoSignalBot')
            ))
            
            conn.commit()
            logger.info(f"Saved signal {safe_signal['uuid']} for {safe_signal['symbol']}")
            return True
            
    except Exception as e:
        logger.error(f"Error saving signal: {e}")
        return False

# =============================================================================
# 4. FIX telegram_notify.py - Connection Pool Issue
# =============================================================================

# Replace the TelegramNotifier class in telegram_notify.py:

import asyncio
import httpx
from typing import Dict, Any, Optional

class TelegramNotifier:
    """Enhanced Telegram notifier with better connection handling"""
    
    def __init__(self):
        self.config = Config.telegram
        self.bot_token = self.config.bot_token
        self.chat_id = self.config.chat_id
        self.enabled = self.config.enabled
        
        # HTTP client configuration
        self.timeout = httpx.Timeout(30.0, connect=10.0)
        self.limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)
    
    async def send_signal(self, signal_data: Dict[str, Any]) -> bool:
        """Send trading signal to Telegram with improved error handling"""
        
        if not self.enabled:
            logger.info("Telegram notifications disabled")
            return False
        
        try:
            message = self._format_signal_message(signal_data)
            
            async with httpx.AsyncClient(timeout=self.timeout, limits=self.limits) as client:
                url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
                
                payload = {
                    'chat_id': self.chat_id,
                    'text': message,
                    'parse_mode': 'HTML',
                    'disable_web_page_preview': True
                }
                
                response = await client.post(url, data=payload)
                response.raise_for_status()
                
                logger.info(f"Signal sent to Telegram: {signal_data['symbol']} {signal_data['side']}")
                return True
                
        except Exception as e:
            logger.error(f"Error sending signal to Telegram: {e}")
            return False
    
    def send_signal_sync(self, signal_data: Dict[str, Any]) -> bool:
        """Synchronous wrapper with better event loop handling"""
        try:
            # Check if there's already a running event loop
            try:
                loop = asyncio.get_running_loop()
                # If we're already in an async context, create a new task
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self.send_signal(signal_data))
                    return future.result(timeout=30)
            except RuntimeError:
                # No running loop, safe to use asyncio.run
                return asyncio.run(self.send_signal(signal_data))
                
        except Exception as e:
            logger.error(f"Error in sync signal send: {e}")
            return False
    
    def _format_signal_message(self, signal: Dict[str, Any]) -> str:
        """Format signal with safe value extraction"""
        try:
            # Safe value extraction
            symbol = signal.get('symbol', 'UNKNOWN')
            side = signal.get('side', 'UNKNOWN')
            confidence = signal.get('confidence', 0)
            entry_price = signal.get('entry_price', 0)
            stop_loss = signal.get('stop_loss', 0)
            targets = signal.get('targets', [])
            risk_pct = signal.get('risk_pct', 0)
            rr_ratio = signal.get('risk_reward_ratio', 0)
            
            # Format targets safely
            targets_text = " | ".join([f"${target:.6f}" for target in targets[:3]]) if targets else "N/A"
            
            # Determine emojis
            side_emoji = "🟢" if side == 'BUY' else "🔴"
            conf_emoji = "⭐⭐⭐" if confidence >= 80 else "⭐⭐" if confidence >= 70 else "⭐"
            
            message = f"""
{side_emoji} <b>{symbol} {side}</b> {conf_emoji}

📊 <b>Entry:</b> ${entry_price:.6f}
🛑 <b>Stop Loss:</b> ${stop_loss:.6f} (-{risk_pct:.2f}%)
🎯 <b>Targets:</b> {targets_text}
⚖️ <b>Risk/Reward:</b> 1:{rr_ratio:.2f}

💡 <b>Confidence:</b> {confidence}%
⏰ <b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}

{LEGAL_DISCLAIMER}
"""
            return message.strip()
            
        except Exception as e:
            logger.error(f"Error formatting message: {e}")
            return f"Signal for {signal.get('symbol', 'Unknown')}: {signal.get('side', 'Unknown')}"

# =============================================================================
# 5. FIX config.py - Clean symbols list
# =============================================================================

# Replace the SYMBOLS list in config.py:

SYMBOLS: List[str] = [
    'BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT', 
    'BNBUSDT', 'ADAUSDT', 'DOGEUSDT', 'AVAXUSDT'
    # Removed invalid symbols like 'USDT.D'
]

# =============================================================================
# 6. CREATE requirements_fixed.txt
# =============================================================================

"""
streamlit==1.28.1
requests==2.31.0
pandas==2.1.3
numpy==1.24.3
plotly==5.17.0
httpx==0.25.0
asyncio-python==3.11.0
sqlalchemy==2.0.23
python-dotenv==1.0.0
pydantic==2.5.0
ta==0.10.2
pytest==7.4.3
scikit-learn==1.3.2
typing-extensions==4.8.0
pytz==2023.3
"""

# =============================================================================
# 7. Quick Fix Script
# =============================================================================

def apply_all_fixes():
    """Apply all fixes automatically"""
    
    fixes_applied = []
    
    try:
        # Fix 1: Add LEGAL_DISCLAIMER to config.py
        with open('config.py', 'a', encoding='utf-8') as f:
            f.write('\n\n# Legal disclaimer\n')
            f.write('LEGAL_DISCLAIMER = """\n')
            f.write('⚠️ DISCLAIMER: This bot provides educational signals only.\n')
            f.write('NOT financial advice. Do your own research. Trading crypto involves high risk.\n')
            f.write('Past performance doesn\'t guarantee future results. Never invest more than you can afford to lose.\n')
            f.write('"""\n')
        fixes_applied.append("✅ Added LEGAL_DISCLAIMER to config.py")
        
    except Exception as e:
        fixes_applied.append(f"❌ Failed to fix config.py: {e}")
    
    return fixes_applied

if __name__ == "__main__":
    print("🔧 Applying fixes...")
    results = apply_all_fixes()
    
    for result in results:
        print(result)
    
    print("\n📋 Manual steps needed:")
    print("1. Update fetcher.py with improved symbol mapping")
    print("2. Update persistence.py with safe JSON serialization")
    print("3. Update telegram_notify.py with better connection handling")
    print("4. Install httpx: pip install httpx")
    print("5. Restart Streamlit application")