"""
Signal validation module with 10+ filters for quality control.
"""

import logging
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import numpy as np

from config import Config, LLM_VERIFICATION_PROMPT
from fetcher import MarketData

logger = logging.getLogger(__name__)

@dataclass 
class ValidationResult:
    """Result of signal validation"""
    is_valid: bool
    confidence: int
    validation_reasons: List[str]
    failed_filters: List[str]
    llm_verdict: str

class SignalValidator:
    """Validates trading signals with multiple quality filters"""
    
    def __init__(self):
        self.config = Config.validation
        self.validation_history = {}
        
    def validate_signal(self, signal_data: Dict[str, Any]) -> ValidationResult:
        """Main validation function that applies all filters"""
        passed_filters = []
        failed_filters = []
        confidence_score = 0
        
        # Filter 1: Minimum volume check
        if self._check_min_volume(signal_data):
            passed_filters.append("min_volume")
            confidence_score += 10
        else:
            failed_filters.append("min_volume")
        
        # Filter 2: Multi-source price agreement  
        if self._check_price_agreement(signal_data):
            passed_filters.append("price_agreement")
            confidence_score += 15
        else:
            failed_filters.append("price_agreement")
        
        # Filter 3: Volume spike detection
        if self._check_volume_spike(signal_data):
            passed_filters.append("volume_spike")
            confidence_score += 10
        else:
            failed_filters.append("volume_spike")
        
        # Filter 4: On-chain sentiment
        if self._check_sentiment_filter(signal_data):
            passed_filters.append("sentiment")
            confidence_score += 8
        else:
            failed_filters.append("sentiment")
        
        # Filter 5: Price action breakout
        if self._check_price_breakout(signal_data):
            passed_filters.append("price_breakout")
            confidence_score += 12
        else:
            failed_filters.append("price_breakout")
        
        # Filter 6: Risk/Reward ratio
        if self._check_rr_ratio(signal_data):
            passed_filters.append("rr_ratio")
            confidence_score += 15
        else:
            failed_filters.append("rr_ratio")
        
        # Filter 7: Technical indicator ensemble
        if self._check_indicator_ensemble(signal_data):
            passed_filters.append("indicator_ensemble")
            confidence_score += 12
        else:
            failed_filters.append("indicator_ensemble")
        
        # Filter 8: Market structure
        if self._check_market_structure(signal_data):
            passed_filters.append("market_structure")
            confidence_score += 10
        else:
            failed_filters.append("market_structure")
        
        # Filter 9: Volatility check
        if self._check_volatility(signal_data):
            passed_filters.append("volatility")
            confidence_score += 8
        else:
            failed_filters.append("volatility")
        
        # Filter 10: Conflict of interest
        if self._check_conflict_of_interest(signal_data):
            passed_filters.append("no_conflict")
            confidence_score += 5
        else:
            failed_filters.append("conflict_detected")
        
        # Filter 11: Historical performance
        if self._check_historical_performance(signal_data):
            passed_filters.append("historical_performance")
            confidence_score += 10
        else:
            failed_filters.append("poor_historical_performance")
        
        # Filter 12: Liquidity check
        if self._check_liquidity(signal_data):
            passed_filters.append("liquidity_check")
            confidence_score += 5
        else:
            failed_filters.append("low_liquidity")
        
        # LLM verification (if available)
        llm_verdict = self._get_llm_verification(signal_data)
        if "APPROVE" in llm_verdict:
            confidence_score += 10
        elif "REJECT" in llm_verdict:
            confidence_score -= 20
        
        # Final confidence calculation
        final_confidence = min(100, max(0, confidence_score))
        
        # Signal is valid if confidence meets minimum threshold
        is_valid = (
            final_confidence >= self.config.min_confidence and
            len(failed_filters) <= 3 and  # Allow some failures
            "rr_ratio" in passed_filters and  # Must have good R/R
            "price_agreement" in passed_filters  # Must have price consensus
        )
        
        return ValidationResult(
            is_valid=is_valid,
            confidence=final_confidence,
            validation_reasons=passed_filters,
            failed_filters=failed_filters,
            llm_verdict=llm_verdict
        )
    
    def _check_min_volume(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 1: Check minimum 24h volume requirement"""
        try:
            volume_24h = signal_data.get('volume_24h_usd', 0)
            return volume_24h >= self.config.min_volume_24h_usd
        except Exception as e:
            logger.warning(f"Volume check failed: {e}")
            return False
    
    def _check_price_agreement(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 2: Check price agreement between sources"""
        try:
            price_deviation = signal_data.get('price_deviation_pct', 100.0)
            return price_deviation <= self.config.max_price_deviation_pct
        except Exception as e:
            logger.warning(f"Price agreement check failed: {e}")
            return False
    
    def _check_volume_spike(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 3: Check for volume spike"""
        try:
            volume_spike = signal_data.get('volume_spike_pct', 0)
            return volume_spike >= self.config.min_volume_spike_pct
        except Exception as e:
            logger.warning(f"Volume spike check failed: {e}")
            return False
    
    def _check_sentiment_filter(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 4: Check market sentiment (Fear & Greed)"""
        try:
            sentiment_value = signal_data.get('fear_greed_index', {}).get('value', 50)
            side = signal_data.get('side', 'BUY')
            
            # Don't buy in extreme fear, don't sell in extreme greed
            if side == 'BUY' and sentiment_value < self.config.max_sentiment_fear:
                return False
            elif side == 'SELL' and sentiment_value > self.config.min_sentiment_greed:
                return False
            
            return True
        except Exception as e:
            logger.warning(f"Sentiment check failed: {e}")
            return True  # Default to pass if data unavailable
    
    def _check_price_breakout(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 5: Check for valid price action breakout"""
        try:
            indicators = signal_data.get('indicators', {})
            current_price = signal_data.get('entry_price', 0)
            side = signal_data.get('side', 'BUY')
            
            if side == 'BUY':
                # For buy signals, check bullish breakout conditions
                bb_upper = indicators.get('bb_upper', 0)
                bb_lower = indicators.get('bb_lower', 0)
                vwap = indicators.get('vwap', 0)
                
                # Price above VWAP or bouncing from lower BB
                return current_price > vwap or current_price <= bb_lower * 1.01
            else:
                # For sell signals, check bearish breakdown conditions  
                bb_upper = indicators.get('bb_upper', 0)
                vwap = indicators.get('vwap', 0)
                
                # Price below VWAP or hitting upper BB
                return current_price < vwap or current_price >= bb_upper * 0.99
                
        except Exception as e:
            logger.warning(f"Price breakout check failed: {e}")
            return False
    
    def _check_rr_ratio(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 6: Check risk/reward ratio"""
        try:
            rr_ratio = signal_data.get('risk_reward_ratio', 0)
            return rr_ratio >= self.config.min_rr_ratio
        except Exception as e:
            logger.warning(f"R/R ratio check failed: {e}")
            return False
    
    def _check_indicator_ensemble(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 7: Check ensemble of technical indicators"""
        try:
            indicators = signal_data.get('indicators', {})
            side = signal_data.get('side', 'BUY')
            
            bullish_signals = 0
            bearish_signals = 0
            
            # RSI signals
            rsi = indicators.get('rsi', 50)
            if rsi < 35:
                bullish_signals += 1
            elif rsi > 65:
                bearish_signals += 1
            
            # MACD signals
            macd_line = indicators.get('macd_line', 0)
            macd_signal = indicators.get('macd_signal', 0)
            if macd_line > macd_signal:
                bullish_signals += 1
            else:
                bearish_signals += 1
            
            # Moving average signals
            ema_12 = indicators.get('ema_12', 0)
            ema_26 = indicators.get('ema_26', 0)
            if ema_12 > ema_26:
                bullish_signals += 1
            else:
                bearish_signals += 1
            
            # Stochastic signals
            stoch_k = indicators.get('stoch_k', 50)
            if stoch_k < 25:
                bullish_signals += 1
            elif stoch_k > 75:
                bearish_signals += 1
            
            # Check if ensemble agrees with signal direction
            if side == 'BUY':
                return bullish_signals >= 2
            else:
                return bearish_signals >= 2
                
        except Exception as e:
            logger.warning(f"Indicator ensemble check failed: {e}")
            return False
    
    def _check_market_structure(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 8: Check market structure and trend alignment"""
        try:
            trend = signal_data.get('trend', 'NEUTRAL')
            side = signal_data.get('side', 'BUY')
            
            # Buy signals should align with bullish/neutral trends
            # Sell signals should align with bearish/neutral trends
            if side == 'BUY':
                return trend in ['BULLISH', 'NEUTRAL']
            else:
                return trend in ['BEARISH', 'NEUTRAL']
                
        except Exception as e:
            logger.warning(f"Market structure check failed: {e}")
            return True  # Default to pass
    
    def _check_volatility(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 9: Check volatility is within acceptable range"""
        try:
            atr = signal_data.get('indicators', {}).get('atr', 0)
            entry_price = signal_data.get('entry_price', 0)
            
            if entry_price == 0:
                return False
            
            # ATR should be reasonable (not too high volatility)
            volatility_pct = (atr / entry_price) * 100
            return 0.5 <= volatility_pct <= 5.0  # Between 0.5% and 5% volatility
            
        except Exception as e:
            logger.warning(f"Volatility check failed: {e}")
            return True  # Default to pass
    
    def _check_conflict_of_interest(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 10: Check for potential conflicts of interest"""
        try:
            symbol = signal_data.get('symbol', '')
            timestamp = signal_data.get('timestamp', datetime.now())
            
            # Check if too many signals for same symbol recently
            recent_signals = self.validation_history.get(symbol, [])
            recent_signals = [t for t in recent_signals if (timestamp - t).seconds < 3600]  # Last hour
            
            if len(recent_signals) > 3:  # Max 3 signals per hour per symbol
                return False
            
            # Record this signal
            if symbol not in self.validation_history:
                self.validation_history[symbol] = []
            self.validation_history[symbol].append(timestamp)
            
            return True
            
        except Exception as e:
            logger.warning(f"Conflict of interest check failed: {e}")
            return True  # Default to pass
    
    def _check_historical_performance(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 11: Check historical performance of similar signals"""
        # This is a simplified version - in production would check actual historical data
        try:
            confidence = signal_data.get('confidence', 50)
            # Assume signals with higher confidence have better historical performance
            return confidence >= 60
        except Exception as e:
            logger.warning(f"Historical performance check failed: {e}")
            return True
    
    def _check_liquidity(self, signal_data: Dict[str, Any]) -> bool:
        """Filter 12: Check market liquidity"""
        try:
            volume_24h = signal_data.get('volume_24h_usd', 0)
            # Higher volume generally means better liquidity
            return volume_24h >= 1_000_000  # At least $1M daily volume
        except Exception as e:
            logger.warning(f"Liquidity check failed: {e}")
            return True
    
    def _get_llm_verification(self, signal_data: Dict[str, Any]) -> str:
        """Get LLM verification (fallback to rule-based if LLM unavailable)"""
        try:
            # In production, this would call an LLM API
            # For now, return a rule-based verdict
            
            confidence = signal_data.get('confidence', 50)
            rr_ratio = signal_data.get('risk_reward_ratio', 0)
            volume_spike = signal_data.get('volume_spike_pct', 0)
            
            if confidence >= 70 and rr_ratio >= 2.0 and volume_spike >= 25:
                return "APPROVE - Strong technical setup with volume confirmation"
            elif confidence < 50 or rr_ratio < 1.5:
                return "REJECT - Weak setup or poor risk/reward"
            else:
                return "NEUTRAL - Moderate setup, proceed with caution"
                
        except Exception as e:
            logger.error(f"LLM verification failed: {e}")
            return "FALLBACK - Unable to verify, use with caution"