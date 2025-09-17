"""
Unit tests for data fetcher module.
"""

import pytest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import json

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fetcher import DataFetcher, MarketData, OHLCVData
from config import Config

class TestDataFetcher:
    """Test cases for DataFetcher class"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.fetcher = DataFetcher()
    
    def teardown_method(self):
        """Cleanup after tests"""
        if hasattr(self.fetcher, 'session'):
            self.fetcher.session.close()
    
    @patch('fetcher.requests.Session.get')
    def test_binance_ticker_success(self, mock_get):
        """Test successful Binance ticker fetch"""
        
        # Mock response data
        mock_response = Mock()
        mock_response.json.return_value = {
            'symbol': 'BTCUSDT',
            'lastPrice': '50000.50',
            'quoteVolume': '1500000000.0',
            'highPrice': '51000.0',
            'lowPrice': '49000.0',
            'priceChangePercent': '2.5'
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        # Test the method
        result = self.fetcher.fetch_binance_ticker('BTCUSDT')
        
        # Assertions
        assert isinstance(result, MarketData)
        assert result.symbol == 'BTCUSDT'
        assert result.price == 50000.50
        assert result.volume_24h == 1500000000.0
        assert result.source == 'Binance'
        assert isinstance(result.timestamp, datetime)
        
        # Verify API call
        mock_get.assert_called_once()
        call_args = mock_get.call_args
        assert Config.BINANCE_BASE_URL in call_args[0][0]
        assert call_args[1]['params']['symbol'] == 'BTCUSDT'
    
    @patch('fetcher.requests.Session.get')
    def test_binance_ticker_api_error(self, mock_get):
        """Test Binance ticker with API error"""
        
        mock_get.side_effect = Exception("API Error")
        
        with pytest.raises(Exception):
            self.fetcher.fetch_binance_ticker('BTCUSDT')
    
    @patch('fetcher.requests.Session.get')
    def test_coingecko_ticker_success(self, mock_get):
        """Test successful CoinGecko ticker fetch"""
        
        mock_response = Mock()
        mock_response.json.return_value = {
            'bitcoin': {
                'usd': 50000.0,
                'usd_24h_vol': 25000000000.0,
                'usd_24h_change': 1.5
            }
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = self.fetcher.fetch_coingecko_ticker('BTCUSDT')
        
        assert isinstance(result, MarketData)
        assert result.symbol == 'BTCUSDT'
        assert result.price == 50000.0
        assert result.source == 'CoinGecko'
    
    @patch('fetcher.requests.Session.get')
    def test_binance_klines_success(self, mock_get):
        """Test successful Binance OHLCV fetch"""
        
        # Mock kline data
        mock_klines = [
            [1640995200000, "49000.0", "50000.0", "48500.0", "49500.0", "100.0"],
            [1640998800000, "49500.0", "50500.0", "49000.0", "50000.0", "150.0"],
            [1641002400000, "50000.0", "51000.0", "49800.0", "50500.0", "120.0"]
        ]
        
        mock_response = Mock()
        mock_response.json.return_value = mock_klines
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = self.fetcher.fetch_binance_klines('BTCUSDT', '1h', limit=3)
        
        assert isinstance(result, OHLCVData)
        assert len(result.close) == 3
        assert len(result.open) == 3
        assert len(result.volume) == 3
        assert result.close[-1] == 50500.0
        assert result.volume[0] == 100.0
        
        # Check timestamps
        assert len(result.timestamps) == 3
        assert all(isinstance(ts, datetime) for ts in result.timestamps)
    
    @patch('fetcher.requests.Session.get')
    def test_fear_greed_index_success(self, mock_get):
        """Test successful Fear & Greed index fetch"""
        
        mock_response = Mock()
        mock_response.json.return_value = {
            'data': [{
                'value': '25',
                'value_classification': 'Extreme Fear',
                'timestamp': '1640995200'
            }]
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = self.fetcher.fetch_fear_greed_index()
        
        assert result['value'] == 25
        assert result['value_classification'] == 'Extreme Fear'
        assert isinstance(result['timestamp'], datetime)
    
    @patch('fetcher.requests.Session.get')
    def test_fear_greed_index_fallback(self, mock_get):
        """Test Fear & Greed index with fallback on error"""
        
        mock_get.side_effect = Exception("API Error")
        
        result = self.fetcher.fetch_fear_greed_index()
        
        assert result['value'] == 50  # Default neutral value
        assert result['value_classification'] == 'Neutral'
    
    def test_multi_source_price_agreement(self):
        """Test multi-source price fetching and deviation calculation"""
        
        with patch.object(self.fetcher, 'fetch_binance_ticker') as mock_binance, \
             patch.object(self.fetcher, 'fetch_coingecko_ticker') as mock_coingecko:
            
            # Mock similar prices (low deviation)
            mock_binance.return_value = MarketData(
                symbol='BTCUSDT', price=50000.0, volume_24h=1000000000,
                high_24h=51000, low_24h=49000, change_24h_pct=2.0,
                source='Binance', timestamp=datetime.now()
            )
            
            mock_coingecko.return_value = MarketData(
                symbol='BTCUSDT', price=50100.0, volume_24h=1100000000,
                high_24h=0, low_24h=0, change_24h_pct=1.8,
                source='CoinGecko', timestamp=datetime.now()
            )
            
            sources, deviation = self.fetcher.get_multi_source_price('BTCUSDT')
            
            assert len(sources) == 2
            assert deviation < 1.0  # Should be less than 1% deviation
            assert sources[0].source == 'Binance'
            assert sources[1].source == 'CoinGecko'
    
    def test_multi_source_price_high_deviation(self):
        """Test multi-source price with high deviation"""
        
        with patch.object(self.fetcher, 'fetch_binance_ticker') as mock_binance, \
             patch.object(self.fetcher, 'fetch_coingecko_ticker') as mock_coingecko:
            
            # Mock very different prices (high deviation)
            mock_binance.return_value = MarketData(
                symbol='BTCUSDT', price=50000.0, volume_24h=1000000000,
                high_24h=51000, low_24h=49000, change_24h_pct=2.0,
                source='Binance', timestamp=datetime.now()
            )
            
            mock_coingecko.return_value = MarketData(
                symbol='BTCUSDT', price=48000.0, volume_24h=1100000000,
                high_24h=0, low_24h=0, change_24h_pct=1.8,
                source='CoinGecko', timestamp=datetime.now()
            )
            
            sources, deviation = self.fetcher.get_multi_source_price('BTCUSDT')
            
            assert len(sources) == 2
            assert deviation > 2.0  # Should be high deviation
    
    def test_volume_spike_calculation(self):
        """Test volume spike calculation"""
        
        with patch.object(self.fetcher, 'fetch_binance_klines') as mock_klines:
            
            # Mock historical volume data
            mock_klines.return_value = OHLCVData(
                open=[49000, 49500, 50000, 50500],
                high=[50000, 50500, 51000, 51500],
                low=[48500, 49000, 49500, 50000],
                close=[49500, 50000, 50500, 51000],
                volume=[100000, 120000, 110000, 250000],  # Last day shows spike
                timestamps=[datetime.now() for _ in range(4)]
            )
            
            current_volume = 250000
            spike_pct = self.fetcher.calculate_volume_spike('BTCUSDT', current_volume)
            
            # Should show positive spike (current volume vs average)
            assert spike_pct > 50  # Significant spike
    
    def test_volume_spike_no_data(self):
        """Test volume spike calculation with insufficient data"""
        
        with patch.object(self.fetcher, 'fetch_binance_klines') as mock_klines:
            
            mock_klines.return_value = OHLCVData(
                open=[], high=[], low=[], close=[], volume=[], timestamps=[]
            )
            
            spike_pct = self.fetcher.calculate_volume_spike('BTCUSDT', 100000)
            assert spike_pct == 0.0
    
    def test_rate_limiting(self):
        """Test rate limiting functionality"""
        
        import time
        
        # Record start time
        start_time = time.time()
        
        # Make multiple calls that should trigger rate limiting
        with patch('fetcher.requests.Session.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = {'lastPrice': '50000'}
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            self.fetcher._rate_limit_check('test_api')
            self.fetcher._rate_limit_check('test_api')
            
            elapsed = time.time() - start_time
            # Second call should have been delayed
            assert elapsed >= Config.RATE_LIMIT_DELAY
    
    def test_request_retry_mechanism(self):
        """Test request retry on failures"""
        
        with patch('fetcher.requests.Session.get') as mock_get:
            
            # First two calls fail, third succeeds
            mock_get.side_effect = [
                Exception("Network error"),
                Exception("Timeout"),
                Mock(json=lambda: {'lastPrice': '50000'}, raise_for_status=lambda: None)
            ]
            
            result = self.fetcher._make_request('http://test.com')
            
            # Should have retried and eventually succeeded
            assert mock_get.call_count == 3
            assert result == {'lastPrice': '50000'}
    
    def test_request_max_retries_exceeded(self):
        """Test request fails after max retries"""
        
        with patch('fetcher.requests.Session.get') as mock_get:
            
            # All calls fail
            mock_get.side_effect = Exception("Persistent error")
            
            with pytest.raises(Exception):
                self.fetcher._make_request('http://test.com')
            
            # Should have tried max retries + 1 times
            assert mock_get.call_count == Config.MAX_RETRIES
    
    def test_coinbase_ticker_symbol_conversion(self):
        """Test Coinbase symbol format conversion"""
        
        with patch('fetcher.requests.Session.get') as mock_get:
            
            mock_response = Mock()
            mock_response.json.return_value = {
                'data': {
                    'rates': {
                        'BTC': '0.00002'  # 1 USD = 0.00002 BTC, so 1 BTC = 50000 USD
                    }
                }
            }
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            result = self.fetcher.fetch_coinbase_ticker('BTCUSDT')
            
            assert isinstance(result, MarketData)
            assert result.price == 50000.0  # 1 / 0.00002
            assert result.source == 'Coinbase'
    
    def test_invalid_symbol_handling(self):
        """Test handling of invalid symbols"""
        
        with patch('fetcher.requests.Session.get') as mock_get:
            
            mock_response = Mock()
            mock_response.raise_for_status.side_effect = Exception("Invalid symbol")
            mock_get.return_value = mock_response
            
            with pytest.raises(Exception):
                self.fetcher.fetch_binance_ticker('INVALID')

# Fixtures
@pytest.fixture
def fetcher():
    """Fixture for DataFetcher instance"""
    return DataFetcher()

@pytest.fixture
def sample_market_data():
    """Fixture for sample market data"""
    return MarketData(
        symbol='BTCUSDT',
        price=50000.0,
        volume_24h=1500000000.0,
        high_24h=51000.0,
        low_24h=49000.0,
        change_24h_pct=2.5,
        source='Binance',
        timestamp=datetime.now()
    )

@pytest.fixture
def sample_ohlcv_data():
    """Fixture for sample OHLCV data"""
    return OHLCVData(
        open=[49000.0, 49500.0, 50000.0],
        high=[50000.0, 50500.0, 51000.0],
        low=[48500.0, 49000.0, 49500.0],
        close=[49500.0, 50000.0, 50500.0],
        volume=[100000.0, 120000.0, 150000.0],
        timestamps=[datetime.now() for _ in range(3)]
    )

# Integration tests
def test_fetcher_integration(fetcher):
    """Test fetcher integration with real-like data"""
    
    # Test that fetcher can be instantiated and has required methods
    assert hasattr(fetcher, 'fetch_binance_ticker')
    assert hasattr(fetcher, 'fetch_coingecko_ticker')
    assert hasattr(fetcher, 'fetch_binance_klines')
    assert hasattr(fetcher, 'fetch_fear_greed_index')
    assert hasattr(fetcher, 'get_multi_source_price')
    assert hasattr(fetcher, 'calculate_volume_spike')

def test_market_data_structure(sample_market_data):
    """Test MarketData structure"""
    
    assert hasattr(sample_market_data, 'symbol')
    assert hasattr(sample_market_data, 'price')
    assert hasattr(sample_market_data, 'volume_24h')
    assert hasattr(sample_market_data, 'source')
    assert hasattr(sample_market_data, 'timestamp')
    
    assert sample_market_data.price > 0
    assert sample_market_data.volume_24h > 0

def test_ohlcv_data_structure(sample_ohlcv_data):
    """Test OHLCVData structure"""
    
    assert len(sample_ohlcv_data.open) == len(sample_ohlcv_data.close)
    assert len(sample_ohlcv_data.high) == len(sample_ohlcv_data.low)
    assert len(sample_ohlcv_data.volume) == len(sample_ohlcv_data.timestamps)
    
    # All values should be positive
    assert all(v > 0 for v in sample_ohlcv_data.close)
    assert all(v > 0 for v in sample_ohlcv_data.volume)

if __name__ == "__main__":
    pytest.main([__file__])