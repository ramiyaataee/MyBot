"""
Debug script to check signal status and fix display issues
"""

import sqlite3
from datetime import datetime, timedelta

def check_database_signals():
    """Check signals in database"""
    try:
        conn = sqlite3.connect('signals.db')
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='signals';")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            print("❌ Signals table doesn't exist")
            return
        
        # Check recent signals
        cursor.execute("""
            SELECT uuid, symbol, side, confidence, timestamp, is_valid 
            FROM signals 
            ORDER BY timestamp DESC 
            LIMIT 10
        """)
        
        signals = cursor.fetchall()
        
        if signals:
            print(f"✅ Found {len(signals)} signals in database:")
            for signal in signals:
                print(f"  - {signal[1]} {signal[2]} | Confidence: {signal[3]}% | Valid: {signal[5]} | Time: {signal[4]}")
        else:
            print("❌ No signals in database")
        
        # Check today's signals
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        cursor.execute("""
            SELECT COUNT(*) 
            FROM signals 
            WHERE timestamp >= ?
        """, (today.isoformat(),))
        
        today_count = cursor.fetchone()[0]
        print(f"📊 Today's signals: {today_count}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Database check failed: {e}")

def fix_live_scanner_display():
    """Create fixed version of live scanner display"""
    
    code = '''
# Add this to your app.py file to fix the display issue:

def display_live_signals_fixed():
    """Fixed version of live signals display"""
    
    # Check session state
    if not hasattr(st.session_state, 'signals') or not st.session_state.signals:
        st.info("🔍 No signals in session. Checking database...")
        
        # Try to load from database
        try:
            recent_signals = st.session_state.persistence.get_signals(limit=10)
            if recent_signals:
                st.session_state.signals = recent_signals
                st.success(f"✅ Loaded {len(recent_signals)} signals from database")
            else:
                st.info("No signals found in database either. Try running a manual scan.")
                return
        except Exception as e:
            st.error(f"Database error: {e}")
            return
    
    signals = st.session_state.signals
    st.info(f"📊 Total signals available: {len(signals)}")
    
    # Filter controls
    col1, col2, col3 = st.columns(3)
    
    with col1:
        side_filter = st.selectbox("Side", ["All", "BUY", "SELL"], key="side_filter_fixed")
    
    with col2:
        min_confidence = st.slider("Min Confidence", 0, 100, 50, key="conf_filter_fixed")
    
    with col3:
        valid_only = st.checkbox("Valid Only", value=False, key="valid_filter_fixed")  # Changed default
    
    # Apply filters
    filtered_signals = signals.copy()
    
    if side_filter != "All":
        filtered_signals = [s for s in filtered_signals if s.get('side') == side_filter]
        st.info(f"After side filter: {len(filtered_signals)} signals")
    
    if valid_only:
        filtered_signals = [s for s in filtered_signals if s.get('is_valid')]
        st.info(f"After valid filter: {len(filtered_signals)} signals")
    
    filtered_signals = [s for s in filtered_signals if s.get('confidence', 0) >= min_confidence]
    st.info(f"After confidence filter: {len(filtered_signals)} signals")
    
    if not filtered_signals:
        st.warning("No signals match the current filters. Try:")
        st.write("- Lowering the confidence threshold")
        st.write("- Unchecking 'Valid Only'")
        st.write("- Running a new scan")
        return
    
    # Display signals
    st.success(f"📈 Displaying {len(filtered_signals)} signals:")
    
    for i, signal in enumerate(filtered_signals[:10]):  # Show max 10
        try:
            display_signal_card(signal, i)
        except Exception as e:
            st.error(f"Error displaying signal {i}: {e}")
    '''
    
    return code

def check_session_state():
    """Instructions to check session state in Streamlit"""
    
    code = '''
# Add this debug function to your app.py:

def debug_session_state():
    """Debug session state"""
    st.write("🔍 Debug Info:")
    st.write(f"Session state keys: {list(st.session_state.keys())}")
    
    if 'signals' in st.session_state:
        st.write(f"Signals in session: {len(st.session_state.signals)}")
        if st.session_state.signals:
            st.write("Sample signal keys:", list(st.session_state.signals[0].keys()))
    else:
        st.write("No signals in session state")
    
    if 'persistence' in st.session_state:
        try:
            db_signals = st.session_state.persistence.get_signals(limit=5)
            st.write(f"Signals in database: {len(db_signals)}")
        except Exception as e:
            st.write(f"Database error: {e}")

# Add this button to your sidebar:
if st.sidebar.button("🐛 Debug"):
    debug_session_state()
    '''
    
    return code

if __name__ == "__main__":
    print("🔍 Checking signal status...")
    check_database_signals()
    print("\n" + "="*50)
    print("🔧 Fix code generated!")
    print("\nTo fix the display issue:")
    print("1. Add the debug function to your app.py")
    print("2. Add debug button to sidebar") 
    print("3. Replace display_live_signals with the fixed version")
    print("\nOr simply restart Streamlit and run a manual scan first!")