"""
Data fetcher module for crypto signal bot.
Handles all external API calls to free public endpoints.
"""

import asyncio
import aiohttp
import requests
import logging
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from config import Config

logger = logging.getLogger(__name__)

@dataclass
class MarketData:
    """Market data structure"""
    symbol: str
    price: float
    volume_24h: float
    high_24h: float
    low_24h: float
    change_24h_pct: float
    source: str
    timestamp: datetime

@dataclass
class OHLCVData:
    """OHLCV data structure"""
    open: List[float]
    high: List[float]
    low: List[float]
    close: List[float]
    volume: List[float]
    timestamps: List[datetime]

class DataFetcher:
    """Fetches market data from multiple free APIs"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(Config.get_api_headers())
        self._rate_limit_cache = {}
    
    def _rate_limit_check(self, api_name: str) -> None:
        """Simple rate limiting"""
        last_call = self._rate_limit_cache.get(api_name, 0)
        elapsed = time.time() - last_call
        if elapsed < Config.RATE_LIMIT_DELAY:
            time.sleep(Config.RATE_LIMIT_DELAY - elapsed)
        self._rate_limit_cache[api_name] = time.time()
    
    def _make_request(self, url: str, params: Dict = None, timeout: int = None) -> Dict:
        """Make HTTP request with retries and error handling"""
        timeout = timeout or Config.REQUEST_TIMEOUT
        
        for attempt in range(Config.MAX_RETRIES):
            try:
                response = self.session.get(url, params=params, timeout=timeout)
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request attempt {attempt + 1} failed: {e}")
                if attempt == Config.MAX_RETRIES - 1:
                    raise
                time.sleep(2 ** attempt)  # Exponential backoff
    
    def fetch_binance_ticker(self, symbol: str) -> MarketData:
        """Fetch ticker data from Binance"""
        self._rate_limit_check('binance')
        
        url = f"{Config.BINANCE_BASE_URL}/ticker/24hr"
        params = {'symbol': symbol}
        
        try:
            data = self._make_request(url, params)
            return MarketData(
                symbol=symbol,
                price=float(data['lastPrice']),
                volume_24h=float(data['quoteVolume']),
                high_24h=float(data['highPrice']),
                low_24h=float(data['lowPrice']),
                change_24h_pct=float(data['priceChangePercent']),
                source='Binance',
                timestamp=datetime.now()
            )
        except Exception as e:
            logger.error(f"Failed to fetch Binance data for {symbol}: {e}")
            raise
    
    def fetch_coinbase_ticker(self, symbol: str) -> MarketData:
        """Fetch ticker data from Coinbase"""
        self._rate_limit_check('coinbase')
        
        # Convert symbol format (BTCUSDT -> BTC-USD)
        if symbol.endswith('USDT'):
            cb_symbol = f"{symbol[:-4]}-USD"
        else:
            cb_symbol = symbol
        
        url = f"{Config.COINBASE_BASE_URL}/exchange-rates"
        
        try:
            data = self._make_request(url)
            rates = data['data']['rates']
            base_currency = cb_symbol.split('-')[0]
            
            if base_currency in rates:
                price = 1.0 / float(rates[base_currency])
                return MarketData(
                    symbol=symbol,
                    price=price,
                    volume_24h=0.0,  # Coinbase API doesn't provide volume in this endpoint
                    high_24h=0.0,
                    low_24h=0.0,
                    change_24h_pct=0.0,
                    source='Coinbase',
                    timestamp=datetime.now()
                )
        except Exception as e:
            logger.error(f"Failed to fetch Coinbase data for {symbol}: {e}")
            raise
    
    def fetch_coingecko_ticker(self, symbol: str) -> MarketData:
        """Fetch ticker data from CoinGecko"""
        self._rate_limit_check('coingecko')
        
        # Map symbol to CoinGecko ID
        symbol_map = {
            'BTCUSDT': 'bitcoin',
            'ETHUSDT': 'ethereum', 
            'SOLUSDT': 'solana',      # این خط رو تغییر بده
            'XRPUSDT': 'ripple',      # این خط رو تغییر بده
            'BNBUSDT': 'binancecoin', # این خط رو تغییر بده
            'ADAUSDT': 'cardano',
            'DOGEUSDT': 'dogecoin',
        }
        
        coin_id = symbol_map.get(symbol, symbol.lower().replace('usdt', ''))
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
                high_24h=0.0,  # Not available in this endpoint
                low_24h=0.0,
                change_24h_pct=float(coin_data.get('usd_24h_change', 0)),
                source='CoinGecko',
                timestamp=datetime.now()
            )
        except Exception as e:
            logger.error(f"Failed to fetch CoinGecko data for {symbol}: {e}")
            raise
    
    def fetch_binance_klines(self, symbol: str, interval: str, limit: int = 200) -> OHLCVData:
        """Fetch OHLCV data from Binance"""
        self._rate_limit_check('binance_klines')
        
        url = f"{Config.BINANCE_BASE_URL}/klines"
        params = {
            'symbol': symbol,
            'interval': interval,
            'limit': limit
        }
        
        try:
            data = self._make_request(url, params)
            
            timestamps = [datetime.fromtimestamp(item[0] / 1000) for item in data]
            opens = [float(item[1]) for item in data]
            highs = [float(item[2]) for item in data]
            lows = [float(item[3]) for item in data]
            closes = [float(item[4]) for item in data]
            volumes = [float(item[5]) for item in data]
            
            return OHLCVData(
                open=opens,
                high=highs,
                low=lows,
                close=closes,
                volume=volumes,
                timestamps=timestamps
            )
        except Exception as e:
            logger.error(f"Failed to fetch Binance OHLCV for {symbol}: {e}")
            raise
    
    def fetch_fear_greed_index(self) -> Dict[str, Any]:
        """Fetch Fear & Greed index"""
        self._rate_limit_check('feargreed')
        
        try:
            data = self._make_request(Config.FEARGREED_URL)
            return {
                'value': int(data['data'][0]['value']),
                'value_classification': data['data'][0]['value_classification'],
                'timestamp': datetime.fromtimestamp(int(data['data'][0]['timestamp']))
            }
        except Exception as e:
            logger.error(f"Failed to fetch Fear & Greed index: {e}")
            return {'value': 50, 'value_classification': 'Neutral', 'timestamp': datetime.now()}
    
    def get_multi_source_price(self, symbol: str) -> Tuple[List[MarketData], float]:
        """Get price from multiple sources and calculate deviation"""
        sources = []
        
        # Fetch from different sources
        try:
            binance_data = self.fetch_binance_ticker(symbol)
            sources.append(binance_data)
        except Exception as e:
            logger.warning(f"Binance fetch failed for {symbol}: {e}")
        
        try:
            coingecko_data = self.fetch_coingecko_ticker(symbol)
            sources.append(coingecko_data)
        except Exception as e:
            logger.warning(f"CoinGecko fetch failed for {symbol}: {e}")
        
        if len(sources) < 2:
            logger.warning(f"Only got data from {len(sources)} source(s) for {symbol}")
            return sources, 0.0
        
        # Calculate price deviation
        prices = [data.price for data in sources]
        avg_price = np.mean(prices)
        max_deviation = max(abs(price - avg_price) / avg_price * 100 for price in prices)
        
        return sources, max_deviation
    
    def calculate_volume_spike(self, symbol: str, current_volume: float, days: int = 7) -> float:
        """Calculate volume spike percentage vs moving average"""
        try:
            # Get historical data
            ohlcv = self.fetch_binance_klines(symbol, '1d', limit=days + 1)
            
            if len(ohlcv.volume) < days:
                return 0.0
            
            # Calculate average volume (excluding today)
            avg_volume = np.mean(ohlcv.volume[:-1])
            
            if avg_volume == 0:
                return 0.0
            
            spike_pct = (current_volume - avg_volume) / avg_volume * 100
            return max(0, spike_pct)  # Only positive spikes
            
        except Exception as e:
            logger.error(f"Failed to calculate volume spike for {symbol}: {e}")
            return 0.0
    
    def __del__(self):
        """Cleanup session"""
        if hasattr(self, 'session'):
            self.session.close()