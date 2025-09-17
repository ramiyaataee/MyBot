"""
Quick fix for current issues:
1. CoinGecko rate limiting
2. JSON serialization error
"""

# تنظیمات جدید برای فایل config.py
NEW_SYMBOLS = [
    'BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT'  # کم کردن symbols برای کم کردن rate limit
]

# Rate limiting بهتر
COINGECKO_DELAY = 3.0  # 3 ثانیه بین هر request
BINANCE_DELAY = 0.5    # نیم ثانیه برای Binance

# حل مشکل datetime serialization
import json
from datetime import datetime
from typing import Any

def safe_json_dumps(obj: Any) -> str:
    """JSON serialization with datetime handling"""
    def default_serializer(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")
    
    return json.dumps(obj, default=default_serializer, ensure_ascii=False)

# Patch کردن تابع get_multi_source_price برای کم کردن API calls
def patched_get_multi_source_price(self, symbol: str):
    """نسخه بهینه شده که کمتر API call میزنه"""
    sources = []
    
    # فقط Binance رو امتحان کن
    try:
        binance_data = self.fetch_binance_ticker(symbol)
        sources.append(binance_data)
        
        # اگر تیرتایم هست، CoinGecko رو هم امتحان کن
        # ولی با delay بیشتر
        import time
        time.sleep(2.0)  # 2 second delay
        
        try:
            coingecko_data = self.fetch_coingecko_ticker(symbol)
            sources.append(coingecko_data)
        except:
            pass  # اگر fail شد، فقط با Binance ادامه بده
            
    except Exception as e:
        raise Exception(f"Could not fetch price data for {symbol}")
    
    # محاسبه deviation
    if len(sources) > 1:
        prices = [data.price for data in sources]
        avg_price = sum(prices) / len(prices)
        max_deviation = max(abs(price - avg_price) / avg_price * 100 for price in prices)
    else:
        max_deviation = 0.0
    
    return sources, max_deviation

# کم کردن تعداد symbols در config
def reduce_symbols():
    """کم کردن symbols برای جلوگیری از rate limit"""
    symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
    print("Reduced symbols to:", symbols)
    return symbols

if __name__ == "__main__":
    print("🔧 Quick fixes available:")
    print("1. Reduce symbols to avoid rate limits")
    print("2. Add delays between API calls")
    print("3. Fix JSON serialization")
    print("\nManual steps:")
    print("1. In config.py, change SYMBOLS to:", reduce_symbols())
    print("2. In fetcher.py, add time.sleep(2.0) before CoinGecko calls")
    print("3. In persistence.py, convert datetime to string before JSON")