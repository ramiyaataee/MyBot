"""
Configuration management for crypto signal bot.
All environment variables and constants defined here.
"""

import os
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
@dataclass
class TelegramConfig:
    """Telegram bot configuration"""
    bot_token: Optional[str] = None
    chat_id: Optional[str] = None
    enabled: bool = False

    def __post_init__(self):
        self.bot_token = "8136421090:AAFrb8RI6BQ2tH49YXX_5S32_W0yWfT04Cg"
        self.chat_id = "570096331"
        self.enabled = bool(self.bot_token and self.chat_id)
@dataclass
class DatabaseConfig:
    """Database configuration"""
    db_path: str = "signals.db"
    backup_enabled: bool = True
    
    def __post_init__(self):
        self.db_path = os.getenv('DATABASE_PATH', self.db_path)

@dataclass
class ValidationConfig:
    """Signal validation thresholds"""
    min_volume_24h_usd: float = 10_000_000  # $10M minimum volume
    max_price_deviation_pct: float = 1.0     # Max 1% deviation between sources
    min_volume_spike_pct: float = 20.0       # Min 20% volume spike
    min_rr_ratio: float = 1.5                # Min 1.5:1 risk/reward
    min_confidence: int = 60                 # Min 60% confidence
    max_sentiment_fear: int = 25             # Don't trade in extreme fear
    min_sentiment_greed: int = 75            # Don't trade in extreme greed

# در فایل config.py این تغییرات رو اعمال کن:

class Config:
    """Main configuration class"""
    
    # API Endpoints
    BINANCE_BASE_URL = "https://api.binance.com/api/v3"
    COINBASE_BASE_URL = "https://api.coinbase.com/v2"
    KRAKEN_BASE_URL = "https://api.kraken.com/0/public"
    COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
    FEARGREED_URL = "https://api.alternative.me/fng/"
    
    # Trading pairs to monitor - reduced list for better performance
    SYMBOLS: List[str] = [
        'BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'DOTUSDT', 
        'SOLUSDT', 'XRPUSDT', 'LINKUSDT', 'LTCUSDT'
    ]
    
    # Timeframes for analysis
    TIMEFRAMES: List[str] = ['1h', '4h', '1d']
    
    # Request timeouts and retries
    REQUEST_TIMEOUT: int = 30
    MAX_RETRIES: int = 3
    RATE_LIMIT_DELAY: float = 1.0
    COINGECKO_RATE_LIMIT: float = 2.0  # CoinGecko needs more delay
    
    # Signal generation intervals (minutes)
    SCAN_INTERVAL_MINUTES: int = int(os.getenv('SCAN_INTERVAL_MINUTES', '30'))
    
    # Configuration instances
    telegram = TelegramConfig()
    database = DatabaseConfig()
    validation = ValidationConfig()
    
    @classmethod
    def get_api_headers(cls) -> Dict[str, str]:
        """Get common headers for API requests"""
        return {
            'User-Agent': 'CryptoSignalBot/1.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
    @classmethod
    def is_production(cls) -> bool:
        """Check if running in production environment"""
        return os.getenv('ENVIRONMENT', 'development').lower() == 'production'
    
    @classmethod
    def get_log_level(cls) -> str:
        """Get logging level from environment"""
        return os.getenv('LOG_LEVEL', 'INFO').upper()

# LLM Verification prompt template
LLM_VERIFICATION_PROMPT = """
You are a senior crypto trading analyst. Analyze this signal data and provide a verdict:

Symbol: {symbol}
Side: {side}
Entry: ${entry_price}
Stop Loss: ${stop_loss}
Targets: {targets}
Risk/Reward: {rr_ratio}
Confidence: {confidence}%

Technical Indicators:
- RSI: {rsi}
- MACD: {macd_signal}
- EMA trend: {ema_trend}
- Volume spike: {volume_spike}%

Market Context:
- 24h Volume: ${volume_24h}
- Fear & Greed: {sentiment}
- Price action: {price_action}

Respond with ONLY: "APPROVE" or "REJECT" followed by a brief 1-sentence reason.
Example: "APPROVE - Strong bullish divergence with volume confirmation"
"""

# Legal disclaimer
LEGAL_DISCLAIMER = """
⚠️ DISCLAIMER: This bot provides educational signals only. 
NOT financial advice. Do your own research. Trading crypto involves high risk.
Past performance doesn't guarantee future results. Never invest more than you can afford to lose.
"""