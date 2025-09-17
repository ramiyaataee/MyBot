"""
Unit tests for signal validator module.
"""

import pytest
import sys
import os
from datetime import datetime, timezone
from unittest.mock import Mock, patch

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from validator import SignalValidator, ValidationResult
from config import Config

class TestSignalValidator:
    """Test cases for SignalValidator class"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.validator = SignalValidator()
        
        # Sample valid signal data
        self.valid_signal = {
            'uuid': 'test-uuid-123',
            'symbol': 'BTCUSDT',
            'side': 'BUY',
            'entry_price': 50000.0,
            'stop_loss': 48500.0,
            'targets': [51500.0, 53000.0, 55000.0],
            'risk_pct': 3.0,
            'reward_pct': 3.0,
            'risk_reward_ratio': 2.0,
            'confidence': 75,
            'volume_24h_usd': 15000000000.0,  # $15B
            'volume_spike_pct': 25.0,
            'price_deviation_pct': 0.5,
            'fear_greed_index': {'value': 45, 'value_classification': 'Neutral'},
            'indicators': {
                'rsi': 35.0,
                'macd_line': 0.001,
                'macd_signal': -0.0005,
                'ema_12': 49800.0,
                'ema_26': 49500.0,
                'bb_upper': 51000.0,
                'bb_lower': 48000.0,
                'vwap': 49900.0,
                'atr': 750.0,
                'stoch_k': 25.0,
                'stoch_d': 30.0
            },
            'trend': 'BULLISH',
            'timestamp': datetime.now(timezone.utc)
        }
    
    def test_valid_signal_passes_validation(self):
        """Test that a valid signal passes all validations"""
        
        result = self.validator.validate_signal(self.valid_signal)
        
        assert isinstance(result, ValidationResult)
        assert result.is_valid == True
        assert result.confidence >= Config.validation.min_confidence
        assert len(result.validation_reasons) > 5
        assert 'min_volume' in result.validation_reasons
        assert 'rr_ratio' in result.validation_reasons
    
    def test_low_volume_fails_validation(self):
        """Test that low volume fails validation"""
        
        signal = self.valid_signal.copy()
        signal['volume_24h_usd'] = 1000000.0  # Only $1M
        
        result = self.validator.validate_signal(signal)
        
        assert 'min_volume' in result.failed_filters
        assert result.confidence < 70
    
    def test_poor_rr_ratio_fails_validation(self):
        """Test that poor risk/reward ratio fails validation"""
        
        signal = self.valid_signal.copy()
        signal['risk_reward_ratio'] = 0.8  # Poor R/R
        
        result = self.validator.validate_signal(signal)
        
        assert 'rr_ratio' in result.failed_filters
        assert result.is_valid == False
    
    def test_high_price_deviation_fails(self):
        """Test that high price deviation fails validation"""
        
        signal = self.valid_signal.copy()
        signal['price_deviation_pct'] = 5.0  # 5% deviation
        
        result = self.validator.validate_signal(signal)
        
        assert 'price_agreement' in result.failed_filters
        assert result.is_valid == False
    
    def test_low_volume_spike_fails(self):
        """Test that low volume spike fails validation"""
        
        signal = self.valid_signal.copy()
        signal['volume_spike_pct'] = 5.0  # Low spike
        
        result = self.validator.validate_signal(signal)
        
        assert 'volume_spike' in result.failed_filters
    
    def test_extreme_fear_buy_signal_filtered(self):
        """Test that buy signals in extreme fear are filtered"""
        
        signal = self.valid_signal.copy()
        signal['fear_greed_index']['value'] = 10  # Extreme fear
        signal['side'] = 'BUY'
        
        result = self.validator.validate_signal(signal)
        
        assert 'sentiment' in result.failed_filters
    
    def test_extreme_greed_sell_signal_filtered(self):
        """Test that sell signals in extreme greed are filtered"""
        
        signal = self.valid_signal.copy()
        signal['fear_greed_index']['value'] = 90  # Extreme greed
        signal['side'] = 'SELL'
        
        result = self.validator.validate_signal(signal)
        
        assert 'sentiment' in result.failed_filters
    
    def test_indicator_ensemble_validation(self):
        """Test technical indicator ensemble validation"""
        
        # Test bullish ensemble
        signal = self.valid_signal.copy()
        signal['side'] = 'BUY'
        signal['indicators'].update({
            'rsi': 25.0,  # Oversold (bullish)
            'macd_line': 0.001,  # Above signal (bullish)
            'macd_signal': -0.0005,
            'ema_12': 50100.0,  # Above EMA26 (bullish)
            'ema_26': 49900.0,
            'stoch_k': 20.0  # Oversold (bullish)
        })
        
        result = self.validator.validate_signal(signal)
        assert 'indicator_ensemble' in result.validation_reasons
        
        # Test bearish ensemble
        signal['side'] = 'SELL'
        signal['indicators'].update({
            'rsi': 75.0,  # Overbought (bearish)
            'macd_line': -0.001,  # Below signal (bearish)
            'macd_signal': 0.0005,
            'ema_12': 49900.0,  # Below EMA26 (bearish)
            'ema_26': 50100.0,
            'stoch_k': 85.0  # Overbought (bearish)
        })
        
        result = self.validator.validate_signal(signal)
        assert 'indicator_ensemble' in result.validation_reasons
    
    def test_market_structure_validation(self):
        """Test market structure validation"""
        
        # Buy signal should align with bullish trend
        signal = self.valid_signal.copy()
        signal['side'] = 'BUY'
        signal['trend'] = 'BEARISH'  # Misaligned
        
        result = self.validator.validate_signal(signal)
        assert 'market_structure' in result.failed_filters
        
        # Properly aligned
        signal['trend'] = 'BULLISH'
        result = self.validator.validate_signal(signal)
        assert 'market_structure' in result.validation_reasons
    
    def test_volatility_validation(self):
        """Test volatility check"""
        
        signal = self.valid_signal.copy()
        
        # Too high volatility
        signal['indicators']['atr'] = 5000.0  # Very high ATR
        result = self.validator.validate_signal(signal)
        assert 'volatility' in result.failed_filters
        
        # Normal volatility
        signal['indicators']['atr'] = 750.0
        result = self.validator.validate_signal(signal)
        assert 'volatility' in result.validation_reasons
    
    def test_conflict_of_interest_detection(self):
        """Test conflict of interest detection"""
        
        signal = self.valid_signal.copy()
        
        # First signal should pass
        result1 = self.validator.validate_signal(signal)
        assert 'no_conflict' in result1.validation_reasons
        
        # Multiple signals for same symbol should trigger conflict detection
        for i in range(4):
            self.validator.validate_signal(signal)
        
        result_final = self.validator.validate_signal(signal)
        assert 'conflict_detected' in result_final.failed_filters
    
    def test_liquidity_validation(self):
        """Test liquidity validation"""
        
        signal = self.valid_signal.copy()
        
        # Low liquidity
        signal['volume_24h_usd'] = 500000.0  # $500K
        result = self.validator.validate_signal(signal)
        assert 'liquidity_check' in result.failed_filters
        
        # Good liquidity
        signal['volume_24h_usd'] = 5000000.0  # $5M
        result = self.validator.validate_signal(signal)
        assert 'liquidity_check' in result.validation_reasons
    
    def test_llm_verification_fallback(self):
        """Test LLM verification fallback logic"""
        
        signal = self.valid_signal.copy()
        
        # Test high quality signal gets APPROVE
        signal['confidence'] = 80
        signal['risk_reward_ratio'] = 2.5
        signal['volume_spike_pct'] = 30.0
        
        result = self.validator.validate_signal(signal)
        assert "APPROVE" in result.llm_verdict
        
        # Test poor quality signal gets REJECT
        signal['confidence'] = 40
        signal['risk_reward_ratio'] = 1.0
        
        result = self.validator.validate_signal(signal)
        assert "REJECT" in result.llm_verdict
    
    def test_confidence_calculation(self):
        """Test confidence score calculation"""
        
        signal = self.valid_signal.copy()
        
        result = self.validator.validate_signal(signal)
        
        # Confidence should be between 0 and 100
        assert 0 <= result.confidence <= 100
        
        # Should be reasonable for a good signal
        assert result.confidence >= 60
    
    def test_validation_with_missing_data(self):
        """Test validation handles missing data gracefully"""
        
        signal = self.valid_signal.copy()
        
        # Remove some optional fields
        del signal['volume_spike_pct']
        del signal['fear_greed_index']
        
        # Should not crash
        result = self.validator.validate_signal(signal)
        assert isinstance(result, ValidationResult)
    
    def test_edge_case_values(self):
        """Test validation with edge case values"""
        
        signal = self.valid_signal.copy()
        
        # Zero values
        signal['volume_24h_usd'] = 0.0
        signal['volume_spike_pct'] = 0.0
        
        result = self.validator.validate_signal(signal)
        
        assert 'min_volume' in result.failed_filters
        assert 'volume_spike' in result.failed_filters
        assert result.is_valid == False

# Pytest fixtures
@pytest.fixture
def validator():
    """Fixture for SignalValidator instance"""
    return SignalValidator()

@pytest.fixture  
def sample_signal():
    """Fixture for sample signal data"""
    return {
        'uuid': 'test-uuid',
        'symbol': 'BTCUSDT', 
        'side': 'BUY',
        'entry_price': 45000.0,
        'stop_loss': 43500.0,
        'targets': [46500.0, 48000.0],
        'risk_reward_ratio': 2.0,
        'volume_24h_usd': 12000000000.0,
        'volume_spike_pct': 30.0,
        'price_deviation_pct': 0.8,
        'confidence': 70,
        'indicators': {
            'rsi': 30.0,
            'vwap': 44800.0,
            'atr': 600.0
        },
        'fear_greed_index': {'value': 50},
        'trend': 'BULLISH'
    }

# Integration tests
def test_validator_integration(validator, sample_signal):
    """Test validator integration with realistic data"""
    
    result = validator.validate_signal(sample_signal)
    
    assert isinstance(result, ValidationResult)
    assert hasattr(result, 'is_valid')
    assert hasattr(result, 'confidence') 
    assert hasattr(result, 'validation_reasons')
    assert hasattr(result, 'failed_filters')
    assert hasattr(result, 'llm_verdict')

if __name__ == "__main__":
    pytest.main([__file__])