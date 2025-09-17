"""
Streamlit web application for crypto signal bot.
Complete fixed version with better signal display and debugging.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import logging
from datetime import datetime, timedelta
import json
import time
import asyncio
from typing import Dict, List, Optional, Any

# Import our modules
from config import Config, LEGAL_DISCLAIMER
from engine import SignalEngine
from persistence import SignalPersistence
from telegram_notify import TelegramNotifier
from utils import setup_logging, health_check, format_number, format_datetime

# Setup logging
setup_logging(Config.get_log_level())
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Crypto Signal Bot",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    
    .signal-card {
        border: 2px solid #e1e5e9;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
        background-color: #f8f9fa;
    }
    
    .buy-signal {
        border-left: 5px solid #28a745;
    }
    
    .sell-signal {
        border-left: 5px solid #dc3545;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'signals' not in st.session_state:
    st.session_state.signals = []
if 'engine' not in st.session_state:
    st.session_state.engine = SignalEngine()
if 'persistence' not in st.session_state:
    st.session_state.persistence = SignalPersistence()
if 'notifier' not in st.session_state:
    st.session_state.notifier = TelegramNotifier()
if 'last_scan_time' not in st.session_state:
    st.session_state.last_scan_time = None

# Safe formatting functions
def safe_format_value(value, decimal_places=1, suffix="", default="0"):
    """Safely format numeric values"""
    if value is None:
        return f"{default}{suffix}"
    try:
        return f"{float(value):.{decimal_places}f}{suffix}"
    except (ValueError, TypeError):
        return f"{default}{suffix}"

def safe_get_value(dictionary: dict, key: str, default_value: Any = 0) -> Any:
    """Safely get value from dictionary with None protection"""
    value = dictionary.get(key, default_value)
    return value if value is not None else default_value

def main():
    """Main application function"""
    
    # Header
    st.markdown('<h1 class="main-header">📈 Crypto Signal Bot</h1>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Controls")
        
        # Navigation
        page = st.selectbox(
            "Navigate",
            ["🎯 Live Scanner", "📊 Signal History", "📈 Analytics", "⚡ Manual Scan", "⚙️ Settings"]
        )
        
        # Quick stats
        st.subheader("📊 Quick Stats")
        stats = get_quick_stats()
        st.metric("Total Signals Today", safe_get_value(stats, 'today_count', 0))
        
        valid_count = safe_get_value(stats, 'valid_count', 0)
        valid_pct = safe_get_value(stats, 'valid_pct', 0)
        st.metric("Valid Signals", f"{valid_count} ({safe_format_value(valid_pct, 1, '%')})")
        
        avg_confidence = safe_get_value(stats, 'avg_confidence', 0)
        st.metric("Avg Confidence", safe_format_value(avg_confidence, 1, "%"))
        
        # Debug info
        st.subheader("🔍 Debug Info")
        if st.button("🐛 Show Debug"):
            show_debug_info()
        
        # Health check
        st.subheader("🔋 System Status")
        try:
            health = health_check()
            st.success(f"Status: {health.get('status', 'Unknown').upper()}")
            uptime = health.get('uptime_seconds', 0)
            st.info(f"Uptime: {uptime:.0f}s")
        except Exception as e:
            st.error(f"Health check failed: {e}")
        
        # Telegram status
        st.subheader("📱 Telegram")
        if Config.telegram.enabled:
            st.success("✅ Enabled")
        else:
            st.warning("❌ Disabled")
    
    # Main content based on selected page
    try:
        if page == "🎯 Live Scanner":
            live_scanner_page()
        elif page == "📊 Signal History":
            signal_history_page()
        elif page == "📈 Analytics":
            analytics_page()
        elif page == "⚡ Manual Scan":
            manual_scan_page()
        elif page == "⚙️ Settings":
            settings_page()
    except Exception as e:
        st.error(f"Page error: {e}")
        logger.error(f"Page error: {e}")

def show_debug_info():
    """Show debug information"""
    st.write("**Session State:**")
    st.write(f"- Signals in session: {len(st.session_state.signals) if 'signals' in st.session_state else 0}")
    st.write(f"- Last scan: {st.session_state.last_scan_time if st.session_state.last_scan_time else 'Never'}")
    
    st.write("**Database:**")
    try:
        db_signals = st.session_state.persistence.get_signals(limit=5)
        st.write(f"- Signals in DB: {len(db_signals)}")
        if db_signals:
            st.write(f"- Latest: {db_signals[0].get('symbol', 'Unknown')} at {db_signals[0].get('timestamp', 'Unknown')}")
    except Exception as e:
        st.write(f"- DB Error: {e}")

def live_scanner_page():
    """Live scanner page with improved signal loading"""
    
    st.header("🎯 Live Signal Scanner")
    
    # Control buttons
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔍 Scan Now"):
            scan_all_symbols()
    
    with col2:
        if st.button("🔄 Load from Database"):
            load_signals_from_db()
    
    with col3:
        if st.button("🧹 Clear Session"):
            st.session_state.signals = []
            st.success("Session cleared!")
            st.rerun()
    
    with col4:
        auto_refresh = st.checkbox("🔄 Auto Refresh", value=False)
    
    # Show scan status
    if st.session_state.last_scan_time:
        st.info(f"Last scan: {st.session_state.last_scan_time}")
    
    # Display signals
    display_live_signals()
    
    # Auto-refresh (if enabled)
    if auto_refresh:
        st.info("Auto-refresh enabled. Page refreshes every 60 seconds.")
        time.sleep(60)
        st.rerun()

def load_signals_from_db():
    """Load recent signals from database"""
    try:
        with st.spinner("Loading signals from database..."):
            signals = st.session_state.persistence.get_signals(limit=20)
            if signals:
                st.session_state.signals = signals
                st.success(f"✅ Loaded {len(signals)} signals from database")
            else:
                st.warning("No signals found in database")
    except Exception as e:
        st.error(f"Failed to load from database: {e}")
        logger.error(f"Database load error: {e}")

def scan_all_symbols():
    """Scan all symbols and update session state"""
    
    with st.spinner("🔍 Scanning symbols..."):
        try:
            # کم کردن symbols برای جلوگیری از rate limit
            limited_symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
            signals = []
            
            for symbol in limited_symbols:
                try:
                    st.write(f"Scanning {symbol}...")
                    signal = st.session_state.engine.generate_signal(symbol, '4h')
                    if signal:
                        signals.append(signal)
                    
                    # Add delay to prevent rate limiting
                    time.sleep(2)
                except Exception as e:
                    st.warning(f"Failed to scan {symbol}: {e}")
                    continue
            
            # Save valid signals to database
            saved_count = 0
            for signal in signals:
                if signal.get('is_valid'):
                    try:
                        st.session_state.persistence.save_signal(signal)
                        saved_count += 1
                        
                        # Send to Telegram if enabled
                        if Config.telegram.enabled:
                            st.session_state.notifier.send_signal_sync(signal)
                    except Exception as e:
                        logger.error(f"Error saving signal: {e}")
            
            st.session_state.signals = signals
            st.session_state.last_scan_time = datetime.now().strftime("%H:%M:%S")
            
            if signals:
                valid_count = len([s for s in signals if s.get('is_valid')])
                st.success(f"✅ Found {len(signals)} signals ({valid_count} valid, {saved_count} saved)")
            else:
                st.info("ℹ️ No signals found in current scan")
                
        except Exception as e:
            st.error(f"❌ Scanning failed: {e}")
            logger.error(f"Scanning error: {e}")

def display_live_signals():
    """Display live signals with better error handling"""
    
    # Check if we have signals
    total_signals = len(st.session_state.signals) if st.session_state.signals else 0
    
    if total_signals == 0:
        st.info("🔍 No signals available. Try one of these:")
        st.write("• Click **🔍 Scan Now** to scan for new signals")
        st.write("• Click **🔄 Load from Database** to load existing signals")
        st.write("• Go to **⚡ Manual Scan** to scan specific symbols")
        return
    
    st.success(f"📊 Total signals available: {total_signals}")
    
    # Filter controls
    col1, col2, col3 = st.columns(3)
    
    with col1:
        side_filter = st.selectbox("Filter by Side", ["All", "BUY", "SELL"])
    
    with col2:
        min_confidence = st.slider("Min Confidence", 0, 100, 50)
    
    with col3:
        valid_only = st.checkbox("Valid Only", value=False)
    
    # Apply filters
    filtered_signals = apply_filters(st.session_state.signals, side_filter, min_confidence, valid_only)
    
    if not filtered_signals:
        st.warning(f"⚠️ No signals match your filters. Try:")
        st.write(f"• Lower the confidence threshold (currently {min_confidence}%)")
        st.write("• Uncheck 'Valid Only' to see all signals")
        st.write("• Change the side filter")
        return
    
    st.info(f"Showing {len(filtered_signals)} signals after filtering")
    
    # Display signals
    for i, signal in enumerate(filtered_signals[:10]):  # Show max 10
        display_signal_card(signal, i)

def apply_filters(signals, side_filter, min_confidence, valid_only):
    """Apply filters to signals list"""
    filtered = signals.copy()
    
    # Side filter
    if side_filter != "All":
        filtered = [s for s in filtered if s.get('side') == side_filter]
    
    # Valid filter
    if valid_only:
        filtered = [s for s in filtered if s.get('is_valid', False)]
    
    # Confidence filter
    filtered = [s for s in filtered if s.get('confidence', 0) >= min_confidence]
    
    return filtered

def display_signal_card(signal: Dict[str, Any], index: int):
    """Display individual signal card"""
    
    try:
        # Get signal data safely
        symbol = signal.get('symbol', 'Unknown')
        side = signal.get('side', 'UNKNOWN')
        confidence = signal.get('confidence', 0)
        is_valid = signal.get('is_valid', False)
        
        # Determine emoji
        if confidence >= 70:
            conf_emoji = "🟢"
        elif confidence >= 60:
            conf_emoji = "🟡"
        else:
            conf_emoji = "🔴"
        
        valid_emoji = "✅" if is_valid else "❌"
        
        # Create expandable card
        title = f"{conf_emoji} {symbol} {side} - {confidence}% {valid_emoji}"
        
        with st.expander(title, expanded=index < 3):
            
            # Price information
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write("**Entry & Risk**")
                entry_price = signal.get('entry_price', 0)
                stop_loss = signal.get('stop_loss', 0)
                risk_pct = signal.get('risk_pct', 0)
                
                st.metric("Entry Price", format_number(entry_price, 6, True))
                st.metric("Stop Loss", format_number(stop_loss, 6, True))
                st.metric("Risk", safe_format_value(risk_pct, 2, "%"))
            
            with col2:
                st.write("**Targets & Reward**")
                targets = signal.get('targets', [0])
                target_1 = targets[0] if targets else 0
                rr_ratio = signal.get('risk_reward_ratio', 0)
                reward_pct = signal.get('reward_pct', 0)
                
                st.metric("Target 1", format_number(target_1, 6, True))
                st.metric("R/R Ratio", f"1:{safe_format_value(rr_ratio, 2)}")
                st.metric("Reward", safe_format_value(reward_pct, 2, "%"))
            
            with col3:
                st.write("**Market Data**")
                volume_24h = signal.get('volume_24h_usd', 0)
                volume_spike = signal.get('volume_spike_pct', 0)
                trend = signal.get('trend', 'Unknown')
                
                st.metric("24h Volume", format_number(volume_24h, 0, True))
                st.metric("Volume Spike", f"+{safe_format_value(volume_spike, 1)}%")
                st.metric("Trend", trend)
            
            # Technical indicators
            indicators = signal.get('indicators', {})
            if indicators:
                st.write("**📊 Technical Analysis**")
                
                tech_col1, tech_col2 = st.columns(2)
                
                with tech_col1:
                    rsi = indicators.get('rsi', 0)
                    macd_line = indicators.get('macd_line', 0)
                    ema_12 = indicators.get('ema_12', 0)
                    
                    st.write(f"RSI: {safe_format_value(rsi, 1)}")
                    st.write(f"MACD: {safe_format_value(macd_line, 6)}")
                    st.write(f"EMA12: ${safe_format_value(ema_12, 2)}")
                
                with tech_col2:
                    atr = indicators.get('atr', 0)
                    vwap = indicators.get('vwap', 0)
                    
                    st.write(f"ATR: ${safe_format_value(atr, 2)}")
                    st.write(f"VWAP: ${safe_format_value(vwap, 2)}")
                    st.write(f"Volume Spike: +{safe_format_value(volume_spike, 1)}%")
            
            # Validation info
            if is_valid:
                validation_reasons = signal.get('validation_reasons', [])
                st.success(f"✅ Valid Signal - {len(validation_reasons)} filters passed")
                if validation_reasons:
                    st.write("Passed filters:", ", ".join(validation_reasons[:5]))
            else:
                failed_filters = signal.get('failed_filters', [])
                st.error(f"❌ Invalid Signal")
                if failed_filters:
                    st.write("Failed filters:", ", ".join(failed_filters[:3]))
            
            # Timestamp
            timestamp = signal.get('timestamp')
            if timestamp:
                if isinstance(timestamp, str):
                    try:
                        timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    except:
                        timestamp = "Invalid date"
                st.write(f"**Generated:** {timestamp}")
                
    except Exception as e:
        st.error(f"Error displaying signal: {e}")

def signal_history_page():
    """Signal history page"""
    
    st.header("📊 Signal History")
    
    try:
        # Get signals from database
        signals = st.session_state.persistence.get_signals(limit=100)
        
        if not signals:
            st.info("No signals found in database")
            return
        
        st.success(f"Found {len(signals)} signals in database")
        
        # Convert to DataFrame
        df_data = []
        for signal in signals:
            df_data.append({
                'Symbol': signal.get('symbol', 'Unknown'),
                'Side': signal.get('side', 'Unknown'),
                'Entry Price': signal.get('entry_price', 0),
                'Confidence': signal.get('confidence', 0),
                'Valid': '✅' if signal.get('is_valid') else '❌',
                'Timestamp': signal.get('timestamp', 'Unknown')
            })
        
        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True)
        
    except Exception as e:
        st.error(f"Error loading signal history: {e}")

def analytics_page():
    """Analytics page with safe data handling"""
    
    st.header("📈 Analytics & Performance")
    
    try:
        # Get stats safely
        stats = st.session_state.persistence.get_performance_stats(30)
        
        if not stats:
            st.info("No analytics data available")
            return
        
        # Display metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Signals", safe_get_value(stats, 'total_signals', 0))
        
        with col2:
            st.metric("Valid Signals", safe_get_value(stats, 'valid_signals', 0))
        
        with col3:
            st.metric("Win Rate", safe_format_value(stats.get('win_rate', 0), 1, "%"))
        
        with col4:
            st.metric("Avg Confidence", safe_format_value(stats.get('avg_confidence', 0), 1, "%"))
        
    except Exception as e:
        st.error(f"Analytics error: {e}")

def manual_scan_page():
    """Manual scanning page"""
    
    st.header("⚡ Manual Symbol Scanner")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        symbol = st.text_input("Enter Symbol (e.g., BTCUSDT)", value="BTCUSDT").upper()
    
    with col2:
        timeframe = st.selectbox("Timeframe", ['1h', '4h', '1d'], index=1)
    
    if st.button("🔍 Scan Symbol", type="primary"):
        if symbol:
            with st.spinner(f"Scanning {symbol}..."):
                try:
                    signal = st.session_state.engine.generate_signal(symbol, timeframe)
                    
                    if signal:
                        st.success("✅ Signal generated!")
                        
                        # Add to session signals
                        if not st.session_state.signals:
                            st.session_state.signals = []
                        st.session_state.signals.insert(0, signal)  # Add to beginning
                        
                        # Display the signal
                        display_signal_card(signal, 0)
                        
                        # Save if valid
                        if signal.get('is_valid'):
                            try:
                                st.session_state.persistence.save_signal(signal)
                                st.info("💾 Signal saved to database")
                            except Exception as e:
                                st.warning(f"Could not save signal: {e}")
                    else:
                        st.warning("⚠️ No signal generated for this symbol")
                        
                except Exception as e:
                    st.error(f"❌ Error scanning {symbol}: {e}")
        else:
            st.error("Please enter a symbol")

def settings_page():
    """Settings page"""
    
    st.header("⚙️ Settings & Configuration")
    
    # Telegram settings
    st.subheader("📱 Telegram Configuration")
    
    if Config.telegram.enabled:
        st.success("✅ Telegram is configured")
        if st.button("🧪 Test Connection"):
            try:
                result = asyncio.run(st.session_state.notifier.test_connection())
                if result:
                    st.success("✅ Connection test successful!")
                else:
                    st.error("❌ Connection test failed")
            except Exception as e:
                st.error(f"❌ Test failed: {e}")
    else:
        st.warning("❌ Telegram not configured")
        st.info("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables")
    
    # Database management
    st.subheader("💾 Database Management")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🧹 Cleanup Old Signals"):
            try:
                count = st.session_state.persistence.cleanup_old_signals()
                st.success(f"Cleaned up {count} old signals")
            except Exception as e:
                st.error(f"Cleanup failed: {e}")
    
    with col2:
        if st.button("📥 Export Data"):
            try:
                csv_file = st.session_state.persistence.export_to_csv()
                if csv_file:
                    st.success(f"Exported to {csv_file}")
            except Exception as e:
                st.error(f"Export failed: {e}")
    
    # Legal disclaimer
    st.subheader("⚖️ Legal Disclaimer")
    st.info(LEGAL_DISCLAIMER)

def get_quick_stats() -> Dict[str, float]:
    """Get quick statistics safely"""
    
    try:
        # Get today's date
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Get recent signals
        signals = st.session_state.persistence.get_signals(limit=100)
        
        # Filter today's signals
        today_signals = []
        for s in signals:
            try:
                timestamp = s.get('timestamp')
                if isinstance(timestamp, str):
                    signal_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                elif isinstance(timestamp, datetime):
                    signal_time = timestamp
                else:
                    continue
                
                if signal_time.date() >= today.date():
                    today_signals.append(s)
            except:
                continue
        
        valid_signals = [s for s in today_signals if s.get('is_valid')]
        
        # Calculate stats
        today_count = len(today_signals)
        valid_count = len(valid_signals)
        valid_pct = (valid_count / today_count * 100) if today_count > 0 else 0
        
        # Average confidence
        if valid_signals:
            confidences = [s.get('confidence', 0) for s in valid_signals if s.get('confidence') is not None]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        else:
            avg_confidence = 0
        
        return {
            'today_count': today_count,
            'valid_count': valid_count,
            'valid_pct': valid_pct,
            'avg_confidence': avg_confidence
        }
    
    except Exception as e:
        logger.error(f"Error getting quick stats: {e}")
        return {'today_count': 0, 'valid_count': 0, 'valid_pct': 0, 'avg_confidence': 0}

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.error(f"Application error: {e}")
        logger.error(f"Application error: {e}")