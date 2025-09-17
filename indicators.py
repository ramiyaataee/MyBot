"""
Technical indicators module for crypto signal bot.
Implements RSI, MACD, EMA, SMA, ATR, OBV, VWAP and other indicators.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
import logging
from dataclasses import dataclass

from fetcher import OHLCVData

logger = logging.getLogger(__name__)

@dataclass
class IndicatorValues:
    """Container for all technical indicator values"""
    rsi: float
    macd_line: float
    macd_signal: float
    macd_histogram: float
    ema_12: float
    ema_26: float
    sma_50: float
    sma_200: float
    atr: float
    obv: float
    vwap: float
    bb_upper: float
    bb_middle: float
    bb_lower: float
    stoch_k: float
    stoch_d: float

class TechnicalIndicators:
    """Calculate technical indicators from OHLCV data"""
    
    @staticmethod
    def calculate_rsi(closes: List[float], period: int = 14) -> float:
        """Calculate RSI (Relative Strength Index)"""
        if len(closes) < period + 1:
            return 50.0  # Neutral RSI if insufficient data
        
        closes = np.array(closes)
        deltas = np.diff(closes)
        
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return float(rsi)
    
    @staticmethod
    def calculate_macd(closes: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[float, float, float]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(closes) < slow + signal:
            return 0.0, 0.0, 0.0
        
        closes = np.array(closes)
        
        # Calculate EMAs
        ema_fast = TechnicalIndicators._calculate_ema(closes, fast)
        ema_slow = TechnicalIndicators._calculate_ema(closes, slow)
        
        # MACD line
        macd_line = ema_fast - ema_slow
        
        # Signal line (EMA of MACD line)
        if len(closes) >= slow + signal:
            macd_values = []
            for i in range(slow - 1, len(closes)):
                ema_f = TechnicalIndicators._calculate_ema(closes[:i+1], fast)
                ema_s = TechnicalIndicators._calculate_ema(closes[:i+1], slow)
                macd_values.append(ema_f - ema_s)
            
            signal_line = TechnicalIndicators._calculate_ema(np.array(macd_values), signal)
            histogram = macd_line - signal_line
        else:
            signal_line = 0.0
            histogram = 0.0
        
        return float(macd_line), float(signal_line), float(histogram)
    
    @staticmethod
    def _calculate_ema(values: np.ndarray, period: int) -> float:
        """Calculate Exponential Moving Average"""
        if len(values) < period:
            return np.mean(values)
        
        alpha = 2 / (period + 1)
        ema = values[0]
        
        for value in values[1:]:
            ema = alpha * value + (1 - alpha) * ema
        
        return float(ema)
    
    @staticmethod
    def calculate_sma(values: List[float], period: int) -> float:
        """Calculate Simple Moving Average"""
        if len(values) < period:
            return np.mean(values)
        return float(np.mean(values[-period:]))
    
    @staticmethod
    def calculate_atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
        """Calculate Average True Range"""
        if len(highs) < period + 1:
            return 0.0
        
        highs = np.array(highs)
        lows = np.array(lows)
        closes = np.array(closes)
        
        # True Range calculation
        tr1 = highs[1:] - lows[1:]
        tr2 = np.abs(highs[1:] - closes[:-1])
        tr3 = np.abs(lows[1:] - closes[:-1])
        
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        
        # ATR is the moving average of True Range
        atr = np.mean(tr[-period:])
        return float(atr)
    
    @staticmethod
    def calculate_obv(closes: List[float], volumes: List[float]) -> float:
        """Calculate On-Balance Volume"""
        if len(closes) < 2 or len(volumes) < 2:
            return 0.0
        
        obv = 0.0
        for i in range(1, len(closes)):
            if closes[i] > closes[i-1]:
                obv += volumes[i]
            elif closes[i] < closes[i-1]:
                obv -= volumes[i]
        
        return float(obv)
    
    @staticmethod
    def calculate_vwap(highs: List[float], lows: List[float], closes: List[float], volumes: List[float]) -> float:
        """Calculate Volume Weighted Average Price"""
        if not all([highs, lows, closes, volumes]) or len(highs) != len(volumes):
            return 0.0
        
        typical_prices = [(h + l + c) / 3 for h, l, c in zip(highs, lows, closes)]
        vwap_sum = sum(tp * v for tp, v in zip(typical_prices, volumes))
        volume_sum = sum(volumes)
        
        if volume_sum == 0:
            return 0.0
        
        return float(vwap_sum / volume_sum)
    
    @staticmethod
    def calculate_bollinger_bands(closes: List[float], period: int = 20, std_dev: float = 2.0) -> Tuple[float, float, float]:
        """Calculate Bollinger Bands (Upper, Middle, Lower)"""
        if len(closes) < period:
            mid = np.mean(closes)
            return mid, mid, mid
        
        closes = np.array(closes)
        middle = np.mean(closes[-period:])
        std = np.std(closes[-period:])
        
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)
        
        return float(upper), float(middle), float(lower)
    
    @staticmethod
    def calculate_stochastic(highs: List[float], lows: List[float], closes: List[float], k_period: int = 14, d_period: int = 3) -> Tuple[float, float]:
        """Calculate Stochastic Oscillator (%K and %D)"""
        if len(highs) < k_period:
            return 50.0, 50.0
        
        highest_high = max(highs[-k_period:])
        lowest_low = min(lows[-k_period:])
        current_close = closes[-1]
        
        if highest_high == lowest_low:
            k_percent = 50.0
        else:
            k_percent = ((current_close - lowest_low) / (highest_high - lowest_low)) * 100
        
        # For %D, we need multiple %K values, simplified here
        d_percent = k_percent  # In practice, this would be SMA of %K values
        
        return float(k_percent), float(d_percent)
    
    @classmethod
    def calculate_all_indicators(cls, ohlcv_data: OHLCVData) -> IndicatorValues:
        """Calculate all technical indicators from OHLCV data"""
        try:
            # Basic validation
            if not ohlcv_data.close or len(ohlcv_data.close) < 2:
                logger.warning("Insufficient OHLCV data for indicator calculation")
                return cls._get_default_indicators()
            
            # RSI
            rsi = cls.calculate_rsi(ohlcv_data.close)
            
            # MACD
            macd_line, macd_signal, macd_histogram = cls.calculate_macd(ohlcv_data.close)
            
            # EMAs
            ema_12 = cls._calculate_ema(np.array(ohlcv_data.close), 12)
            ema_26 = cls._calculate_ema(np.array(ohlcv_data.close), 26)
            
            # SMAs
            sma_50 = cls.calculate_sma(ohlcv_data.close, 50)
            sma_200 = cls.calculate_sma(ohlcv_data.close, 200)
            
            # ATR
            atr = cls.calculate_atr(ohlcv_data.high, ohlcv_data.low, ohlcv_data.close)
            
            # OBV
            obv = cls.calculate_obv(ohlcv_data.close, ohlcv_data.volume)
            
            # VWAP
            vwap = cls.calculate_vwap(ohlcv_data.high, ohlcv_data.low, ohlcv_data.close, ohlcv_data.volume)
            
            # Bollinger Bands
            bb_upper, bb_middle, bb_lower = cls.calculate_bollinger_bands(ohlcv_data.close)
            
            # Stochastic
            stoch_k, stoch_d = cls.calculate_stochastic(ohlcv_data.high, ohlcv_data.low, ohlcv_data.close)
            
            return IndicatorValues(
                rsi=rsi,
                macd_line=macd_line,
                macd_signal=macd_signal,
                macd_histogram=macd_histogram,
                ema_12=ema_12,
                ema_26=ema_26,
                sma_50=sma_50,
                sma_200=sma_200,
                atr=atr,
                obv=obv,
                vwap=vwap,
                bb_upper=bb_upper,
                bb_middle=bb_middle,
                bb_lower=bb_lower,
                stoch_k=stoch_k,
                stoch_d=stoch_d
            )
            
        except Exception as e:
            logger.error(f"Error calculating indicators: {e}")
            return cls._get_default_indicators()
    
    @staticmethod
    def _get_default_indicators() -> IndicatorValues:
        """Return default indicator values when calculation fails"""
        return IndicatorValues(
            rsi=50.0,
            macd_line=0.0,
            macd_signal=0.0,
            macd_histogram=0.0,
            ema_12=0.0,
            ema_26=0.0,
            sma_50=0.0,
            sma_200=0.0,
            atr=0.0,
            obv=0.0,
            vwap=0.0,
            bb_upper=0.0,
            bb_middle=0.0,
            bb_lower=0.0,
            stoch_k=50.0,
            stoch_d=50.0
        )
    
    @staticmethod
    def detect_trend(indicators: IndicatorValues, current_price: float) -> str:
        """Detect overall trend from indicators"""
        trend_signals = []
        
        # EMA trend
        if indicators.ema_12 > indicators.ema_26:
            trend_signals.append(1)  # Bullish
        else:
            trend_signals.append(-1)  # Bearish
        
        # Price vs SMA
        if current_price > indicators.sma_50:
            trend_signals.append(1)
        else:
            trend_signals.append(-1)
        
        # MACD trend
        if indicators.macd_line > indicators.macd_signal:
            trend_signals.append(1)
        else:
            trend_signals.append(-1)
        
        # RSI momentum
        if indicators.rsi > 55:
            trend_signals.append(1)
        elif indicators.rsi < 45:
            trend_signals.append(-1)
        else:
            trend_signals.append(0)  # Neutral
        
        trend_score = sum(trend_signals)
        
        if trend_score >= 2:
            return "BULLISH"
        elif trend_score <= -2:
            return "BEARISH"
        else:
            return "NEUTRAL"
    
    @staticmethod
    def detect_signals(indicators: IndicatorValues, current_price: float) -> Dict[str, bool]:
        """Detect buy/sell signals from indicators"""
        signals = {
            'rsi_oversold': indicators.rsi < 30,
            'rsi_overbought': indicators.rsi > 70,
            'macd_bullish': indicators.macd_line > indicators.macd_signal and indicators.macd_histogram > 0,
            'macd_bearish': indicators.macd_line < indicators.macd_signal and indicators.macd_histogram < 0,
            'golden_cross': indicators.ema_12 > indicators.ema_26 and indicators.sma_50 > indicators.sma_200,
            'death_cross': indicators.ema_12 < indicators.ema_26 and indicators.sma_50 < indicators.sma_200,
            'bb_bounce_lower': current_price <= indicators.bb_lower,
            'bb_squeeze_upper': current_price >= indicators.bb_upper,
            'stoch_oversold': indicators.stoch_k < 20 and indicators.stoch_d < 20,
            'stoch_overbought': indicators.stoch_k > 80 and indicators.stoch_d > 80
        }
        
        return signals