"""
Utility functions for the crypto signal bot.
"""

import logging
import time
import functools
from typing import Any, Callable, Dict, List, Optional, Union
from datetime import datetime, timezone, timedelta
import json
import hashlib
import os
import sys

logger = logging.getLogger(__name__)

def setup_logging(log_level: str = "INFO") -> None:
    """Setup logging configuration"""
    
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=[
            # Console handler
            logging.StreamHandler(sys.stdout),
            # File handler
            logging.FileHandler(
                f'logs/signal_bot_{datetime.now().strftime("%Y%m%d")}.log',
                encoding='utf-8'
            )
        ]
    )
    
    # Set specific log levels for noisy libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)

def retry_on_exception(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """Decorator to retry function calls on specific exceptions"""
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        logger.error(f"Function {func.__name__} failed after {max_retries + 1} attempts: {e}")
                        raise
                    
                    wait_time = delay * (backoff ** attempt)
                    logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {e}. Retrying in {wait_time:.2f}s...")
                    time.sleep(wait_time)
            
            raise last_exception
        return wrapper
    return decorator

def timing_decorator(func: Callable) -> Callable:
    """Decorator to measure function execution time"""
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.debug(f"{func.__name__} executed in {execution_time:.4f}s")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"{func.__name__} failed after {execution_time:.4f}s: {e}")
            raise
    return wrapper

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default if denominator is zero"""
    try:
        if denominator == 0:
            return default
        return numerator / denominator
    except (TypeError, ZeroDivisionError):
        return default

def format_number(number: Union[int, float], decimals: int = 2, currency: bool = False) -> str:
    """Format number with proper decimal places and optional currency symbol"""
    try:
        if currency:
            return f"${number:,.{decimals}f}"
        return f"{number:,.{decimals}f}"
    except (TypeError, ValueError):
        return "N/A"

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change between two values"""
    try:
        if old_value == 0:
            return 0.0
        return ((new_value - old_value) / abs(old_value)) * 100
    except (TypeError, ZeroDivisionError):
        return 0.0

def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate string to specified length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def create_hash(data: Union[str, dict]) -> str:
    """Create MD5 hash from string or dictionary"""
    try:
        if isinstance(data, dict):
            data_str = json.dumps(data, sort_keys=True)
        else:
            data_str = str(data)
        
        return hashlib.md5(data_str.encode()).hexdigest()
    except Exception as e:
        logger.error(f"Error creating hash: {e}")
        return ""

def is_market_hours(timezone_str: str = "UTC") -> bool:
    """Check if current time is within market hours"""
    try:
        now = datetime.now(timezone.utc)
        # Crypto markets are 24/7, so always return True
        # This function is kept for future traditional market integration
        return True
    except Exception:
        return True

def validate_symbol_format(symbol: str) -> bool:
    """Validate if symbol follows expected format (e.g., BTCUSDT)"""
    try:
        if not symbol or len(symbol) < 6:
            return False
        
        # Check if it ends with USDT, BUSD, or other common quote currencies
        valid_quotes = ['USDT', 'BUSD', 'USD', 'BTC', 'ETH']
        return any(symbol.endswith(quote) for quote in valid_quotes)
    except Exception:
        return False

def clean_price_data(prices: List[float]) -> List[float]:
    """Clean price data by removing outliers and invalid values"""
    try:
        # Remove None, NaN, and zero values
        cleaned = [p for p in prices if p is not None and p > 0]
        
        if len(cleaned) < 3:
            return cleaned
        
        # Simple outlier removal using IQR method
        sorted_prices = sorted(cleaned)
        n = len(sorted_prices)
        
        q1 = sorted_prices[n // 4]
        q3 = sorted_prices[3 * n // 4]
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        filtered = [p for p in cleaned if lower_bound <= p <= upper_bound]
        
        return filtered if filtered else cleaned
    except Exception as e:
        logger.error(f"Error cleaning price data: {e}")
        return prices

def get_timeframe_minutes(timeframe: str) -> int:
    """Convert timeframe string to minutes"""
    timeframe_map = {
        '1m': 1,
        '5m': 5,
        '15m': 15,
        '30m': 30,
        '1h': 60,
        '2h': 120,
        '4h': 240,
        '6h': 360,
        '8h': 480,
        '12h': 720,
        '1d': 1440,
        '3d': 4320,
        '1w': 10080
    }
    
    return timeframe_map.get(timeframe.lower(), 60)  # Default to 1 hour

def calculate_position_size(
    account_balance: float,
    risk_percentage: float,
    entry_price: float,
    stop_loss: float
) -> Dict[str, float]:
    """Calculate position size based on risk management rules"""
    try:
        risk_amount = account_balance * (risk_percentage / 100)
        price_risk = abs(entry_price - stop_loss)
        
        if price_risk == 0:
            return {'position_size': 0, 'risk_amount': 0, 'shares': 0}
        
        shares = risk_amount / price_risk
        position_size = shares * entry_price
        
        return {
            'position_size': round(position_size, 2),
            'risk_amount': round(risk_amount, 2),
            'shares': round(shares, 6)
        }
        
    except Exception as e:
        logger.error(f"Error calculating position size: {e}")
        return {'position_size': 0, 'risk_amount': 0, 'shares': 0}

def get_risk_level(risk_reward_ratio: float, confidence: int) -> str:
    """Determine risk level based on R/R ratio and confidence"""
    if confidence >= 80 and risk_reward_ratio >= 3.0:
        return "LOW"
    elif confidence >= 70 and risk_reward_ratio >= 2.0:
        return "MEDIUM"
    elif confidence >= 60 and risk_reward_ratio >= 1.5:
        return "HIGH"
    else:
        return "VERY HIGH"

def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S UTC") -> str:
    """Format datetime object to string"""
    try:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.strftime(format_str)
    except Exception:
        return "Invalid Date"

def health_check() -> Dict[str, Any]:
    """Perform basic health check of the system"""
    return {
        'status': 'healthy',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'version': '1.0.0',
        'python_version': sys.version.split()[0],
        'uptime_seconds': time.time() - getattr(health_check, '_start_time', time.time())
    }

# Initialize start time for uptime calculation
health_check._start_time = time.time()

def load_json_file(filepath: str, default: Any = None) -> Any:
    """Load JSON data from file with error handling"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logger.warning(f"Could not load JSON file {filepath}: {e}")
        return default

def save_json_file(data: Any, filepath: str) -> bool:
    """Save data to JSON file with error handling"""
    try:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        return True
    except Exception as e:
        logger.error(f"Error saving JSON file {filepath}: {e}")
        return False

class RateLimiter:
    """Simple rate limiter for API calls"""
    
    def __init__(self, max_calls: int = 60, time_window: int = 60):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
    
    def can_make_call(self) -> bool:
        """Check if we can make another API call"""
        now = time.time()
        # Remove old calls outside the time window
        self.calls = [call_time for call_time in self.calls if now - call_time < self.time_window]
        
        return len(self.calls) < self.max_calls
    
    def record_call(self) -> None:
        """Record an API call"""
        self.calls.append(time.time())
    
    def wait_time(self) -> float:
        """Calculate how long to wait before next call"""
        if not self.calls:
            return 0.0
        
        oldest_call = min(self.calls)
        return max(0.0, self.time_window - (time.time() - oldest_call))

def mask_sensitive_data(text: str, patterns: List[str] = None) -> str:
    """Mask sensitive data in text for logging"""
    if patterns is None:
        patterns = [
            r'token["\']?\s*[:=]\s*["\']?([^"\'&\s]+)',
            r'key["\']?\s*[:=]\s*["\']?([^"\'&\s]+)',
            r'password["\']?\s*[:=]\s*["\']?([^"\'&\s]+)',
            r'secret["\']?\s*[:=]\s*["\']?([^"\'&\s]+)'
        ]
    
    import re
    masked_text = text
    
    for pattern in patterns:
        matches = re.finditer(pattern, masked_text, re.IGNORECASE)
        for match in matches:
            sensitive_value = match.group(1)
            if len(sensitive_value) > 4:
                masked_value = sensitive_value[:2] + '*' * (len(sensitive_value) - 4) + sensitive_value[-2:]
            else:
                masked_value = '*' * len(sensitive_value)
            masked_text = masked_text.replace(sensitive_value, masked_value)
    
    return masked_text