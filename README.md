# 📈 Crypto Signal Bot

A professional-grade cryptocurrency trading signal generator with Streamlit UI, comprehensive validation, and Telegram notifications. **This bot NEVER executes trades** - it only provides educational signals and analysis.

[![CI/CD Pipeline](https://github.com/yourusername/crypto-signal-bot/workflows/CI/CD%20Pipeline/badge.svg)](https://github.com/yourusername/crypto-signal-bot/actions)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## ⚠️ Important Disclaimer

**This software is for educational purposes only. It does NOT provide financial advice and does NOT execute any trades automatically. All signals are suggestions that require your own research and decision-making. Trading cryptocurrencies involves substantial risk of loss. Never invest more than you can afford to lose.**

## ✨ Features

### 🎯 Core Capabilities
- **Multi-source data aggregation** from Binance, CoinGecko, Coinbase (free APIs only)
- **Advanced technical analysis** with 15+ indicators (RSI, MACD, EMA, Bollinger Bands, etc.)
- **12+ validation filters** ensuring signal quality and risk management
- **Real-time signal generation** with confidence scoring
- **Telegram notifications** with rich formatting and detailed analysis
- **SQLite database** for signal persistence and historical analysis
- **Interactive Streamlit dashboard** with charts and analytics

### 📊 Technical Indicators
- **Momentum**: RSI, Stochastic, MACD
- **Trend**: EMA, SMA, VWAP
- **Volatility**: ATR, Bollinger Bands
- **Volume**: OBV, Volume Spike Detection
- **Market Sentiment**: Fear & Greed Index integration

### ✅ Validation System
1. **Minimum volume threshold** ($10M+ daily volume)
2. **Multi-source price agreement** (max 1% deviation)
3. **Volume spike detection** (20%+ increase)
4. **Sentiment filter** (Fear & Greed index)
5. **Price action breakout** validation
6. **Risk/Reward ratio** check (min 1.5:1)
7. **Technical indicator ensemble** voting
8. **Market structure** trend alignment
9. **Volatility range** validation
10. **Conflict of interest** detection
11. **Historical performance** weighting
12. **Liquidity assessment**

## 🚀 Quick Start

### Local Development

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/crypto-signal-bot.git
cd crypto-signal-bot
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set environment variables** (optional)
```bash
# For Telegram notifications (optional)
export TELEGRAM_BOT_TOKEN="your_bot_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"

# Other optional settings
export DATABASE_PATH="signals.db"
export LOG_LEVEL="INFO"
export SCAN_INTERVAL_MINUTES="30"
```

5. **Run the application**
```bash
streamlit run app.py
```

6. **Access the dashboard**
   - Open your browser to `http://localhost:8501`

### 🐳 Docker Setup

```bash
# Build the image
docker build -t crypto-signal-bot .

# Run with environment variables
docker run -p 8501:8501 \
  -e TELEGRAM_BOT_TOKEN=your_token \
  -e TELEGRAM_CHAT_ID=your_chat_id \
  crypto-signal-bot
```

## ☁️ Deploy to Render

### Automatic Deployment

1. **Fork this repository**
2. **Connect to Render**
   - Go to [render.com](https://render.com)
   - Create new Web Service
   - Connect your GitHub repository

3. **Configure service**
   ```yaml
   Build Command: pip install -r requirements.txt
   Start Command: streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
   ```

4. **Set environment variables** in Render dashboard:
   ```
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   ENVIRONMENT=production
   ```

5. **Deploy**
   - Render will automatically deploy from your main branch
   - Your app will be available at `https://your-app-name.onrender.com`

### Manual Deployment Steps

```bash
# 1. Ensure your code is ready
git add .
git commit -m "Ready for deployment"
git push origin main

# 2. Render will automatically detect and deploy
# 3. Check deployment logs in Render dashboard
# 4. Test your deployed application
```

## 📱 Telegram Setup

### 1. Create Bot
1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Send `/newbot` command
3. Choose a name and username for your bot
4. Copy the bot token

### 2. Get Chat ID
1. Start a chat with your bot
2. Send any message to the bot
3. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
4. Find your chat ID in the response

### 3. Configure Environment
```bash
export TELEGRAM_BOT_TOKEN="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
export TELEGRAM_CHAT_ID="-1001234567890"
```

## 📊 Sample Telegram Message

```
🟢 BTCUSDT BUY ⭐⭐⭐

📊 Entry: $43,250.50
🛑 Stop Loss: $42,100.30 (-2.66%)
🎯 Targets: $44,850.75 | $46,200.20 | $48,100.85
⚖️ Risk/Reward: 1:2.45
📈 Trend: BULLISH 📈

📋 Technical Analysis:
• RSI: 28.5
• MACD: 0.000125 / -0.000087
• EMA12/26: $43,180.25 / $42,950.75
• ATR: $575.25

💰 Market Data:
• Volume 24h: $15,250,000,000 (+35.2%)
• Fear & Greed: 25 (Extreme Fear)
• Price Deviation: 0.8%

🤖 Validation:
✅ VALID | Confidence: 82% ⭐⭐⭐

💡 Position Size: $500.00

📝 Explanation:
Strong technical confluence | RSI oversold condition | MACD bullish crossover | High volume spike | Good risk/reward ratio

🔗 Sources: Binance, CoinGecko
⏰ Time: 2024-01-15 14:30:22 UTC
🆔 ID: a1b2c3d4

⚠️ DISCLAIMER: This bot provides educational signals only. NOT financial advice.
```

## 🧪 Testing

### Run Tests
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_validator.py -v

# Run with detailed output
pytest -v --tb=short
```

### Manual Testing
```bash
# Test individual components
python -c "
from engine import SignalEngine
engine = SignalEngine()
signal = engine.generate_signal('BTCUSDT', '4h')
print('Signal generated:', signal is not None)
"
```

## 📁 Project Structure

```
crypto-signal-bot/
├── app.py                 # Main Streamlit application
├── config.py             # Configuration management
├── fetcher.py            # Data fetching from APIs
├── indicators.py         # Technical indicators
├── engine.py             # Signal generation engine
├── validator.py          # Signal validation logic
├── persistence.py        # Database operations
├── telegram_notify.py    # Telegram notifications
├── utils.py              # Utility functions
├── requirements.txt      # Python dependencies
├── runtime.txt          # Python version for deployment
├── README.md            # This file
├── tests/               # Unit tests
│   ├── test_validator.py
│   └── test_fetcher.py
├── .github/workflows/   # CI/CD pipeline
│   └── ci.yml
└── logs/               # Application logs
```

## ⚙️ Configuration

### Environment Variables
```bash
# Telegram (Optional)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Database
DATABASE_PATH=signals.db

# Logging
LOG_LEVEL=INFO

# Scanning
SCAN_INTERVAL_MINUTES=30

# Deployment
ENVIRONMENT=production
```

### Validation Thresholds
Modify in `config.py`:
```python
min_volume_24h_usd = 10_000_000      # $10M minimum
max_price_deviation_pct = 1.0         # Max 1% deviation
min_rr_ratio = 1.5                   # Min 1.5:1 R/R
min_confidence = 60                  # Min 60% confidence
```

## 🔧 API Endpoints Used

### Free APIs (No Authentication Required)
- **Binance Public REST API**: Market data, OHLCV, 24hr tickers
- **CoinGecko API**: Price data, market cap, volume
- **Coinbase Public API**: Exchange rates, price feeds
- **Alternative.me**: Fear & Greed Index

### Rate Limits Respected
- Binance: 1200 requests per minute
- CoinGecko: 50 calls per minute (free tier)
- Built-in rate limiting and retry logic

## 📈 Dashboard Features

### 🎯 Live Scanner
- Real-time signal generation
- Auto-refresh capabilities
- Filter by confidence, side, validity
- Interactive signal cards with expandable details

### 📊 Signal History
- Historical signal database
- Advanced filtering options
- Export to CSV functionality
- Performance tracking

### 📈 Analytics
- Performance statistics
- Win rate analysis
- Symbol breakdown
- Confidence distribution charts

### ⚡ Manual Scanner
- Single symbol analysis
- Custom timeframe selection
- Detailed technical breakdown
- Save valid signals to database

## 🚨 Troubleshooting

### Common Issues

**1. No signals generated**
```bash
# Check API connectivity
python -c "
from fetcher import DataFetcher
f = DataFetcher()
data = f.fetch_binance_ticker('BTCUSDT')
print('API working:', data.price > 0)
"
```

**2. Telegram not working**
```bash
# Verify credentials
echo $TELEGRAM_BOT_TOKEN
echo $TELEGRAM_CHAT_ID

# Test connection
python -c "
from telegram_notify import TelegramNotifier
n = TelegramNotifier()
print('Telegram enabled:', n.config.enabled)
"
```

**3. Database errors**
```bash
# Reset database
rm signals.db
python -c "
from persistence import SignalPersistence
p = SignalPersistence()
print('Database initialized')
"
```

**4. Dependencies issues**
```bash
# Clean install
pip uninstall -r requirements.txt -y
pip install -r requirements.txt
```

## 🤝 Contributing

1. **Fork the repository**
2. **Create feature branch**: `git checkout -b feature/amazing-feature`
3. **Make changes and test**: `pytest tests/`
4. **Commit changes**: `git commit -m 'Add amazing feature'`
5. **Push to branch**: `git push origin feature/amazing-feature`
6. **Open Pull Request**

### Development Guidelines
- Follow PEP 8 style guide
- Add docstrings to all functions
- Include type hints
- Write unit tests for new features
- Update README if needed

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚖️ Legal Disclaimer

**IMPORTANT**: This software is provided for educational and informational purposes only. It is not intended as financial, investment, trading, or other advice. The use of this software does not constitute a recommendation or endorsement of any particular investment or trading strategy.

**Key Legal Points:**
- This bot does NOT execute any trades automatically
- All signals are educational suggestions only
- Past performance does not guarantee future results
- Cryptocurrency trading involves substantial risk of loss
- You are solely responsible for your trading decisions
- Always conduct your own research before making any investment
- Never invest more than you can afford to lose
- The authors are not liable for any financial losses

## 🆘 Support

### Getting Help
1. **Check the [Issues](https://github.com/yourusername/crypto-signal-bot/issues)** for existing problems
2. **Read the documentation** thoroughly
3. **Create a detailed issue** with:
   - Error messages
   - Steps to reproduce
   - Your environment (OS, Python version)
   - Relevant logs

### Community
- **GitHub Discussions**: Ask questions and share experiences
- **Issue Tracker**: Report bugs and request features
- **Wiki**: Additional documentation and tutorials

## 🚀 Roadmap

### Version 1.1 (Planned)
- [ ] Advanced charting with TradingView integration
- [ ] Custom indicator builder
- [ ] Email notifications
- [ ] Portfolio simulation
- [ ] Risk management calculator

### Version 1.2 (Future)
- [ ] Machine learning signal scoring
- [ ] Multi-exchange support
- [ ] Advanced backtesting
- [ ] API for external integrations
- [ ] Mobile responsive UI

### Version 2.0 (Vision)
- [ ] Real-time WebSocket feeds
- [ ] Advanced portfolio analytics
- [ ] Social sentiment analysis
- [ ] Custom alert conditions
- [ ] Integration with paper trading platforms

## 🙏 Acknowledgments

- **Binance** for providing free public APIs
- **CoinGecko** for comprehensive crypto market data
- **Alternative.me** for Fear & Greed Index
- **Streamlit** for the amazing web framework
- **Plotly** for interactive charts
- **The Python community** for excellent libraries

## 📚 Educational Resources

### Technical Analysis
- [Investopedia Technical Analysis](https://www.investopedia.com/technical-analysis-4689657)
- [TradingView Educational Content](https://www.tradingview.com/chart/)

### Cryptocurrency Trading
- [Binance Academy](https://academy.binance.com/)
- [CoinGecko Learn](https://www.coingecko.com/learn)

### Risk Management
- [Risk Management in Trading](https://www.investopedia.com/articles/trading/09/risk-management.asp)
- [Position Sizing Strategies](https://www.investopedia.com/articles/trading/09/position-size.asp)

## 📊 Performance Metrics

The bot tracks several key performance indicators:

### Signal Quality Metrics
- **Confidence Score**: 0-100% based on validation filters
- **Risk/Reward Ratio**: Minimum 1.5:1 for valid signals
- **Volume Confirmation**: Requires significant market activity
- **Multi-source Validation**: Price agreement across exchanges

### System Performance
- **API Response Time**: Monitored and logged
- **Signal Generation Speed**: Optimized for real-time analysis
- **Database Performance**: Efficient SQLite operations
- **Memory Usage**: Minimal footprint for deployment

## 🔒 Security Considerations

### Data Security
- No private keys or trading credentials stored
- Environment variables for sensitive configuration
- SQLite database with no external network access
- Read-only API access only

### API Security
- Rate limiting to prevent abuse
- Request timeout and retry logic
- Error handling without exposing internals
- Secure token handling for Telegram

### Deployment Security
- Environment variable management
- Secure HTTPS deployment on Render
- No hardcoded secrets in code
- Regular dependency updates

---

## 📞 Contact

**Project Maintainer**: Your Name  
**Email**: your.email@example.com  
**GitHub**: [@yourusername](https://github.com/yourusername)  
**Twitter**: [@yourusername](https://twitter.com/yourusername)

---

**⭐ If this project helped you, please consider giving it a star on GitHub! ⭐**

---

*Last updated: September 2024*