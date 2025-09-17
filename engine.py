"""
Signal generation engine - core logic for producing trading signals.
"""

import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple, Any
import numpy as np

from fetcher import DataFetcher, MarketData
from indicators import TechnicalIndicators, IndicatorValues
from validator import SignalValidator, ValidationResult
from config import Config

logger = logging.getLogger(__name__)

class SignalEngine:
    """Main engine for generating crypto trading signals"""
    
    def __init__(self):
        self.fetcher = DataFetcher()
        self.validator = SignalValidator()
        self.config = Config.validation
        
    def generate_signal(self, symbol: str, timeframe: str = '4h') -> Optional[Dict[str, Any]]:
        """Generate a complete trading signal for a symbol"""
        try:
            logger.info(f"Generating signal for {symbol} on {timeframe}")
            
            # Step 1: Fetch market data
            market_sources, price_deviation = self.fetcher.get_multi_source_price(symbol)
            if not market_sources:
                logger.error(f"No market data available for {symbol}")
                return None
                
            primary_data = market_sources[0]  # Use first source as primary
            
            # Step 2: Get OHLCV data for technical analysis
            ohlcv_data = self.fetcher.fetch_binance_klines(symbol, timeframe, limit=200)
            if not ohlcv_data.close:
                logger.error(f"No OHLCV data available for {symbol}")
                return None
            
            # Step 3: Calculate technical indicators
            indicators = TechnicalIndicators.calculate_all_indicators(ohlcv_data)
            
            # Step 4: Determine signal direction and parameters
            signal_params = self._determine_signal_parameters(
                primary_data, indicators, ohlcv_data
            )
            if not signal_params:
                logger.info(f"No valid signal parameters found for {symbol}")
                return None
            
            # Step 5: Get additional market context
            fear_greed = self.fetcher.fetch_fear_greed_index()
            volume_spike = self.fetcher.calculate_volume_spike(symbol, primary_data.volume_24h)
            trend = TechnicalIndicators.detect_trend(indicators, primary_data.price)
            
            # Step 6: Build signal data structure
            signal_data = self._build_signal_data(
                symbol=symbol,
                timeframe=timeframe,
                primary_data=primary_data,
                indicators=indicators,
                signal_params=signal_params,
                price_deviation=price_deviation,
                volume_spike=volume_spike,
                fear_greed=fear_greed,
                trend=trend,
                market_sources=market_sources
            )
            
            # Step 7: Validate signal
            validation_result = self.validator.validate_signal(signal_data)
            signal_data.update({
                'is_valid': validation_result.is_valid,
                'confidence': validation_result.confidence,
                'validation_reasons': validation_result.validation_reasons,
                'failed_filters': validation_result.failed_filters,
                'llm_verdict': validation_result.llm_verdict
            })
            
            if validation_result.is_valid:
                logger.info(f"Valid signal generated for {symbol}: {signal_params['side']} at {signal_params['entry_price']}")
                return signal_data
            else:
                logger.info(f"Signal rejected for {symbol}: {validation_result.failed_filters}")
                return signal_data  # Return even invalid signals for analysis
                
        except Exception as e:
            logger.error(f"Error generating signal for {symbol}: {e}")
            return None
    
    def _determine_signal_parameters(
        self, 
        market_data: MarketData, 
        indicators: IndicatorValues, 
        ohlcv_data
    ) -> Optional[Dict[str, Any]]:
        """Determine buy/sell signal and calculate entry, stop loss, targets"""
        
        current_price = market_data.price
        signals = TechnicalIndicators.detect_signals(indicators, current_price)
        
        # Scoring system for signal strength
        buy_score = 0
        sell_score = 0
        
        # RSI signals
        if signals['rsi_oversold']:
            buy_score += 2
        elif signals['rsi_overbought']:
            sell_score += 2
        
        # MACD signals
        if signals['macd_bullish']:
            buy_score += 2
        elif signals['macd_bearish']:
            sell_score += 2
        
        # Moving average signals
        if signals['golden_cross']:
            buy_score += 3
        elif signals['death_cross']:
            sell_score += 3
        
        # Bollinger Band signals
        if signals['bb_bounce_lower']:
            buy_score += 2
        elif signals['bb_squeeze_upper']:
            sell_score += 2
        
        # Stochastic signals
        if signals['stoch_oversold']:
            buy_score += 1
        elif signals['stoch_overbought']:
            sell_score += 1
        
        # Determine signal direction
        if buy_score >= 3 and buy_score > sell_score:
            side = 'BUY'
            signal_strength = buy_score
        elif sell_score >= 3 and sell_score > buy_score:
            side = 'SELL' 
            signal_strength = sell_score
        else:
            return None  # No clear signal
        
        # Calculate entry, stop loss, and targets
        entry_price = current_price
        atr = indicators.atr if indicators.atr > 0 else current_price * 0.02
        
        if side == 'BUY':
            # Buy signal parameters
            stop_loss = entry_price - (2.0 * atr)  # 2 ATR stop loss
            target_1 = entry_price + (3.0 * atr)   # 3 ATR first target
            target_2 = entry_price + (5.0 * atr)   # 5 ATR second target
            target_3 = entry_price + (8.0 * atr)   # 8 ATR third target
            
        else:  # SELL
            # Sell signal parameters  
            stop_loss = entry_price + (2.0 * atr)  # 2 ATR stop loss
            target_1 = entry_price - (3.0 * atr)   # 3 ATR first target
            target_2 = entry_price - (5.0 * atr)   # 5 ATR second target
            target_3 = entry_price - (8.0 * atr)   # 8 ATR third target
        
        # Calculate risk and reward
        risk_amount = abs(entry_price - stop_loss)
        reward_amount = abs(target_1 - entry_price)
        risk_pct = (risk_amount / entry_price) * 100
        reward_pct = (reward_amount / entry_price) * 100
        rr_ratio = reward_amount / risk_amount if risk_amount > 0 else 0
        
        return {
            'side': side,
            'entry_price': round(entry_price, 6),
            'stop_loss': round(stop_loss, 6),
            'targets': [round(target_1, 6), round(target_2, 6), round(target_3, 6)],
            'risk_pct': round(risk_pct, 2),
            'reward_pct': round(reward_pct, 2),
            'risk_reward_ratio': round(rr_ratio, 2),
            'signal_strength': signal_strength,
            'atr_value': round(atr, 6)
        }
    
    def _build_signal_data(
        self,
        symbol: str,
        timeframe: str,
        primary_data: MarketData,
        indicators: IndicatorValues,
        signal_params: Dict[str, Any],
        price_deviation: float,
        volume_spike: float,
        fear_greed: Dict[str, Any],
        trend: str,
        market_sources: List[MarketData]
    ) -> Dict[str, Any]:
        """Build complete signal data structure"""
        
        # Calculate position size recommendation (2% risk rule)
        account_size = 10000  # Default $10k account size
        risk_per_trade = account_size * 0.02  # 2% risk
        risk_amount = abs(signal_params['entry_price'] - signal_params['stop_loss'])
        position_size = risk_per_trade / risk_amount if risk_amount > 0 else 0
        
        return {
            # Core signal info
            'uuid': str(uuid.uuid4()),
            'symbol': symbol,
            'timeframe': timeframe,
            'side': signal_params['side'],
            'entry_price': signal_params['entry_price'],
            'stop_loss': signal_params['stop_loss'],
            'targets': signal_params['targets'],
            'risk_pct': signal_params['risk_pct'],
            'reward_pct': signal_params['reward_pct'],
            'risk_reward_ratio': signal_params['risk_reward_ratio'],
            
            # Indicator values
            'indicators': {
                'rsi': round(indicators.rsi, 2),
                'macd_line': round(indicators.macd_line, 6),
                'macd_signal': round(indicators.macd_signal, 6),
                'macd_histogram': round(indicators.macd_histogram, 6),
                'ema_12': round(indicators.ema_12, 6),
                'ema_26': round(indicators.ema_26, 6),
                'sma_50': round(indicators.sma_50, 6),
                'sma_200': round(indicators.sma_200, 6),
                'atr': round(indicators.atr, 6),
                'obv': round(indicators.obv, 0),
                'vwap': round(indicators.vwap, 6),
                'bb_upper': round(indicators.bb_upper, 6),
                'bb_middle': round(indicators.bb_middle, 6),
                'bb_lower': round(indicators.bb_lower, 6),
                'stoch_k': round(indicators.stoch_k, 2),
                'stoch_d': round(indicators.stoch_d, 2)
            },
            
            # Market data
            'volume_24h_usd': primary_data.volume_24h,
            'volume_spike_pct': round(volume_spike, 2),
            'price_deviation_pct': round(price_deviation, 2),
            'high_24h': primary_data.high_24h,
            'low_24h': primary_data.low_24h,
            'change_24h_pct': primary_data.change_24h_pct,
            
            # Market context
            'fear_greed_index': fear_greed,
            'trend': trend,
            'signal_strength': signal_params['signal_strength'],
            
            # Data sources
            'data_sources': [source.source for source in market_sources],
            'primary_source': primary_data.source,
            
            # Recommendations
            'position_size_recommendation': round(position_size, 2),
            'confidence_explanation': self._generate_confidence_explanation(signal_params, indicators, volume_spike),
            
            # Metadata
            'timestamp': datetime.now(timezone.utc),
            'generated_by': 'CryptoSignalBot v1.0'
        }
    
    def _generate_confidence_explanation(
        self, 
        signal_params: Dict[str, Any], 
        indicators: IndicatorValues,
        volume_spike: float
    ) -> str:
        """Generate explanation for signal confidence"""
        
        explanations = []
        
        # Signal strength
        strength = signal_params['signal_strength']
        if strength >= 6:
            explanations.append("Strong technical confluence")
        elif strength >= 4:
            explanations.append("Moderate technical setup")
        else:
            explanations.append("Weak technical setup")
        
        # RSI condition
        if indicators.rsi < 30:
            explanations.append("RSI oversold condition")
        elif indicators.rsi > 70:
            explanations.append("RSI overbought condition")
        
        # MACD condition
        if indicators.macd_line > indicators.macd_signal:
            explanations.append("MACD bullish crossover")
        else:
            explanations.append("MACD bearish crossover")
        
        # Volume condition
        if volume_spike > 50:
            explanations.append("High volume spike")
        elif volume_spike > 20:
            explanations.append("Moderate volume increase")
        
        # Risk/reward
        rr = signal_params['risk_reward_ratio']
        if rr > 3:
            explanations.append("Excellent risk/reward ratio")
        elif rr > 2:
            explanations.append("Good risk/reward ratio")
        elif rr > 1.5:
            explanations.append("Acceptable risk/reward ratio")
        
        return " | ".join(explanations)
    
    def scan_all_symbols(self, timeframe: str = '4h') -> List[Dict[str, Any]]:
        """Scan all configured symbols for signals"""
        signals = []
        
        for symbol in Config.SYMBOLS:
            try:
                signal = self.generate_signal(symbol, timeframe)
                if signal:
                    signals.append(signal)
            except Exception as e:
                logger.error(f"Error scanning {symbol}: {e}")
                continue
        
        # Sort by confidence score (highest first)
        signals.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        
        return signals
    
    def get_signal_summary(self, signal: Dict[str, Any]) -> str:
        """Generate a human-readable summary of the signal"""
        try:
            summary_parts = [
                f"🎯 {signal['symbol']} {signal['side']}",
                f"Entry: ${signal['entry_price']}",
                f"SL: ${signal['stop_loss']} (-{signal['risk_pct']}%)",
                f"TP1: ${signal['targets'][0]} (+{signal['reward_pct']}%)",
                f"R/R: {signal['risk_reward_ratio']}",
                f"Confidence: {signal['confidence']}%",
                f"Volume: ${signal['volume_24h_usd']:,.0f}",
                f"Trend: {signal['trend']}"
            ]
            
            return " | ".join(summary_parts)
            
        except Exception as e:
            logger.error(f"Error generating signal summary: {e}")
            return f"Signal for {signal.get('symbol', 'Unknown')}"
    
    def __del__(self):
        """Cleanup resources"""
        if hasattr(self, 'fetcher'):
            del self.fetcher