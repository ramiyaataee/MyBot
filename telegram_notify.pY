"""
Telegram notification module for sending signals and alerts.
"""
import httpx
import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

try:
    from telegram import Bot
    from telegram.constants import ParseMode
    from telegram.error import TelegramError
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    Bot = None
    ParseMode = None
    TelegramError = Exception

from config import Config, LEGAL_DISCLAIMER

logger = logging.getLogger(__name__)

class TelegramNotifier:
    """Handles Telegram notifications for signals and system alerts"""
    
    def __init__(self):
        self.config = Config.telegram
        self.bot = None
        
        if TELEGRAM_AVAILABLE and self.config.enabled:
            try:
                self.bot = Bot(token=self.config.bot_token)
                logger.info("Telegram bot initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Telegram bot: {e}")
                self.bot = None
        else:
            if not TELEGRAM_AVAILABLE:
                logger.warning("Telegram library not available. Install python-telegram-bot")
            elif not self.config.enabled:
                logger.info("Telegram notifications disabled (missing token/chat_id)")
    
    async def send_signal(self, signal_data: Dict[str, Any]) -> bool:
        """Send trading signal to Telegram"""
        if not self.bot:
            logger.warning("Telegram bot not available, skipping signal notification")
            return False
        
        try:
            message = self._format_signal_message(signal_data)
            await self.bot.send_message(
                chat_id=self.config.chat_id,
                text=message,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True
            )
            
            logger.info(f"Signal sent to Telegram: {signal_data['symbol']} {signal_data['side']}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending signal to Telegram: {e}")
            return False
    
    def _format_signal_message(self, signal: Dict[str, Any]) -> str:
        """Format signal data into Telegram HTML message"""
        
        # Determine emoji based on side and confidence
        if signal['side'] == 'BUY':
            side_emoji = "🟢" if signal['confidence'] >= 70 else "🟡"
        else:
            side_emoji = "🔴" if signal['confidence'] >= 70 else "🟠"
        
        # Confidence emoji
        if signal['confidence'] >= 80:
            conf_emoji = "⭐⭐⭐"
        elif signal['confidence'] >= 70:
            conf_emoji = "⭐⭐"
        elif signal['confidence'] >= 60:
            conf_emoji = "⭐"
        else:
            conf_emoji = "⚠️"
        
        # Trend emoji
        trend_emojis = {
            'BULLISH': '📈',
            'BEARISH': '📉',
            'NEUTRAL': '➡️'
        }
        trend_emoji = trend_emojis.get(signal['trend'], '➡️')
        
        # Format targets
        targets_text = " | ".join([f"${target:.6f}" for target in signal['targets'][:3]])
        
        # Format validation status
        validation_text = "✅ VALID" if signal['is_valid'] else "❌ INVALID"
        
        # Format volume
        volume_text = f"${signal['volume_24h_usd']:,.0f}"
        if signal['volume_spike_pct'] > 0:
            volume_text += f" (+{signal['volume_spike_pct']:.1f}%)"
        
        message = f"""
{side_emoji} <b>{signal['symbol']} {signal['side']}</b> {conf_emoji}

📊 <b>Entry:</b> ${signal['entry_price']:.6f}
🛑 <b>Stop Loss:</b> ${signal['stop_loss']:.6f} (-{signal['risk_pct']:.2f}%)
🎯 <b>Targets:</b> {targets_text}
⚖️ <b>Risk/Reward:</b> 1:{signal['risk_reward_ratio']:.2f}
📈 <b>Trend:</b> {signal['trend']} {trend_emoji}

📋 <b>Technical Analysis:</b>
• RSI: {signal['indicators']['rsi']:.1f}
• MACD: {signal['indicators']['macd_line']:.6f} / {signal['indicators']['macd_signal']:.6f}
• EMA12/26: ${signal['indicators']['ema_12']:.6f} / ${signal['indicators']['ema_26']:.6f}
• ATR: ${signal['indicators']['atr']:.6f}

💰 <b>Market Data:</b>
• Volume 24h: {volume_text}
• Fear & Greed: {signal['fear_greed_index'].get('value', 'N/A')} ({signal['fear_greed_index'].get('value_classification', 'N/A')})
• Price Deviation: {signal['price_deviation_pct']:.2f}%

🤖 <b>Validation:</b>
{validation_text} | Confidence: {signal['confidence']}% {conf_emoji}

💡 <b>Position Size:</b> ${signal.get('position_size_recommendation', 0):,.2f}

📝 <b>Explanation:</b>
{signal.get('confidence_explanation', 'No explanation provided')}

🔗 <b>Sources:</b> {', '.join(signal.get('data_sources', ['Unknown']))}
⏰ <b>Time:</b> {signal['timestamp'].strftime('%Y-%m-%d %H:%M:%S UTC')}
🆔 <b>ID:</b> <code>{signal['uuid'][:8]}</code>

{LEGAL_DISCLAIMER}
"""
        
        return message.strip()
    
    async def send_alert(self, message: str, alert_type: str = "INFO") -> bool:
        """Send system alert to Telegram"""
        if not self.bot:
            return False
        
        try:
            # Format alert with appropriate emoji
            alert_emojis = {
                'INFO': 'ℹ️',
                'WARNING': '⚠️',
                'ERROR': '🚨',
                'SUCCESS': '✅'
            }
            
            emoji = alert_emojis.get(alert_type, 'ℹ️')
            formatted_message = f"{emoji} <b>{alert_type}</b>\n\n{message}"
            
            await self.bot.send_message(
                chat_id=self.config.chat_id,
                text=formatted_message,
                parse_mode=ParseMode.HTML
            )
            
            logger.info(f"Alert sent to Telegram: {alert_type}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending alert to Telegram: {e}")
            return False
    
    async def send_daily_summary(self, signals: List[Dict[str, Any]]) -> bool:
        """Send daily summary of signals"""
        if not self.bot or not signals:
            return False
        
        try:
            valid_signals = [s for s in signals if s['is_valid']]
            
            # Calculate stats
            total_signals = len(signals)
            valid_count = len(valid_signals)
            avg_confidence = sum(s['confidence'] for s in valid_signals) / len(valid_signals) if valid_signals else 0
            
            buy_signals = len([s for s in valid_signals if s['side'] == 'BUY'])
            sell_signals = len([s for s in valid_signals if s['side'] == 'SELL'])
            
            # Top symbols by signal count
            symbol_counts = {}
            for signal in valid_signals:
                symbol_counts[signal['symbol']] = symbol_counts.get(signal['symbol'], 0) + 1
            
            top_symbols = sorted(symbol_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            
            message = f"""
📊 <b>Daily Signal Summary</b>
📅 {datetime.now().strftime('%Y-%m-%d')}

📈 <b>Statistics:</b>
• Total Signals: {total_signals}
• Valid Signals: {valid_count} ({valid_count/total_signals*100:.1f}%)
• Average Confidence: {avg_confidence:.1f}%

🎯 <b>Signal Breakdown:</b>
• Buy Signals: {buy_signals} 🟢
• Sell Signals: {sell_signals} 🔴

🏆 <b>Most Active Symbols:</b>
"""
            
            for symbol, count in top_symbols:
                message += f"• {symbol}: {count} signals\n"
            
            message += f"\n🤖 Generated by CryptoSignalBot"
            
            await self.bot.send_message(
                chat_id=self.config.chat_id,
                text=message.strip(),
                parse_mode=ParseMode.HTML
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending daily summary: {e}")
            return False
    
    def send_signal_sync(self, signal_data: Dict[str, Any]) -> bool:
        """Synchronous wrapper for sending signals"""
        try:
            return asyncio.run(self.send_signal(signal_data))
        except Exception as e:
            logger.error(f"Error in sync signal send: {e}")
            return False
    
    def send_alert_sync(self, message: str, alert_type: str = "INFO") -> bool:
        """Synchronous wrapper for sending alerts"""
        try:
            return asyncio.run(self.send_alert(message, alert_type))
        except Exception as e:
            logger.error(f"Error in sync alert send: {e}")
            return False
    
    async def test_connection(self) -> bool:
        """Test Telegram bot connection"""
        if not self.bot:
            return False
        
        try:
            await self.bot.get_me()
            await self.send_alert("🤖 CryptoSignalBot connection test successful!", "SUCCESS")
            return True
        except Exception as e:
            logger.error(f"Telegram connection test failed: {e}")
            return False

# Example of a formatted signal message for reference
SAMPLE_TELEGRAM_MESSAGE = """
🟢 <b>BTCUSDT BUY</b> ⭐⭐⭐

📊 <b>Entry:</b> $43,250.50
🛑 <b>Stop Loss:</b> $42,100.30 (-2.66%)
🎯 <b>Targets:</b> $44,850.75 | $46,200.20 | $48,100.85
⚖️ <b>Risk/Reward:</b> 1:2.45
📈 <b>Trend:</b> BULLISH 📈

📋 <b>Technical Analysis:</b>
• RSI: 28.5
• MACD: 0.000125 / -0.000087
• EMA12/26: $43,180.25 / $42,950.75
• ATR: $575.25

💰 <b>Market Data:</b>
• Volume 24h: $15,250,000,000 (+35.2%)
• Fear & Greed: 25 (Extreme Fear)
• Price Deviation: 0.8%

🤖 <b>Validation:</b>
✅ VALID | Confidence: 82% ⭐⭐⭐

💡 <b>Position Size:</b> $500.00

📝 <b>Explanation:</b>
Strong technical confluence | RSI oversold condition | MACD bullish crossover | High volume spike | Good risk/reward ratio

🔗 <b>Sources:</b> Binance, CoinGecko
⏰ <b>Time:</b> 2024-01-15 14:30:22 UTC
🆔 <b>ID:</b> a1b2c3d4

⚠️ DISCLAIMER: This bot provides educational signals only. NOT financial advice. Do your own research.
"""