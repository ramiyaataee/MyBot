"""
Signal persistence module using SQLite database.
"""

import sqlite3
import json
import pandas as pd
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from contextlib import contextmanager
import os

from config import Config

logger = logging.getLogger(__name__)

class SignalPersistence:
    """Handles signal storage and retrieval using SQLite"""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or Config.database.db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema"""
        with self._get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    uuid TEXT UNIQUE NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    side TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    stop_loss REAL NOT NULL,
                    targets TEXT NOT NULL,  -- JSON array
                    risk_pct REAL NOT NULL,
                    reward_pct REAL NOT NULL,
                    risk_reward_ratio REAL NOT NULL,
                    confidence INTEGER NOT NULL,
                    confidence_explanation TEXT,
                    
                    -- Indicator values (JSON)
                    indicators TEXT NOT NULL,
                    
                    -- Market data
                    volume_24h_usd REAL NOT NULL,
                    volume_spike_pct REAL NOT NULL,
                    price_deviation_pct REAL NOT NULL,
                    high_24h REAL,
                    low_24h REAL,
                    change_24h_pct REAL,
                    
                    -- Market context
                    fear_greed_index TEXT,  -- JSON
                    trend TEXT,
                    signal_strength INTEGER,
                    
                    -- Validation
                    is_valid BOOLEAN NOT NULL,
                    validation_reasons TEXT,  -- JSON array
                    failed_filters TEXT,      -- JSON array
                    llm_verdict TEXT,
                    
                    -- Sources and metadata
                    data_sources TEXT,        -- JSON array
                    primary_source TEXT,
                    position_size_recommendation REAL,
                    timestamp TIMESTAMP NOT NULL,
                    generated_by TEXT,
                    
                    -- Performance tracking (for future use)
                    status TEXT DEFAULT 'ACTIVE',  -- ACTIVE, CLOSED, CANCELLED
                    result TEXT,              -- WIN, LOSS, BREAKEVEN
                    actual_entry_price REAL,
                    exit_price REAL,
                    exit_timestamp TIMESTAMP,
                    pnl_pct REAL
                )
            ''')
            
            # Create indexes for faster queries
            conn.execute('CREATE INDEX IF NOT EXISTS idx_signals_symbol ON signals(symbol)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_signals_timestamp ON signals(timestamp)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_signals_side ON signals(side)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_signals_confidence ON signals(confidence)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_signals_valid ON signals(is_valid)')
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def save_signal(self, signal_data: Dict[str, Any]) -> bool:
        """Save signal to database"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO signals (
                        uuid, symbol, timeframe, side, entry_price, stop_loss, targets,
                        risk_pct, reward_pct, risk_reward_ratio, confidence, confidence_explanation,
                        indicators, volume_24h_usd, volume_spike_pct, price_deviation_pct,
                        high_24h, low_24h, change_24h_pct, fear_greed_index, trend, signal_strength,
                        is_valid, validation_reasons, failed_filters, llm_verdict,
                        data_sources, primary_source, position_size_recommendation,
                        timestamp, generated_by
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    signal_data['uuid'],
                    signal_data['symbol'],
                    signal_data['timeframe'],
                    signal_data['side'],
                    signal_data['entry_price'],
                    signal_data['stop_loss'],
                    json.dumps(signal_data['targets']),
                    signal_data['risk_pct'],
                    signal_data['reward_pct'],
                    signal_data['risk_reward_ratio'],
                    signal_data['confidence'],
                    signal_data.get('confidence_explanation', ''),
                    json.dumps(signal_data['indicators']),
                    signal_data['volume_24h_usd'],
                    signal_data['volume_spike_pct'],
                    signal_data['price_deviation_pct'],
                    signal_data.get('high_24h'),
                    signal_data.get('low_24h'),
                    signal_data.get('change_24h_pct'),
                    json.dumps(signal_data.get('fear_greed_index', {})),
                    signal_data['trend'],
                    signal_data.get('signal_strength', 0),
                    signal_data['is_valid'],
                    json.dumps(signal_data.get('validation_reasons', [])),
                    json.dumps(signal_data.get('failed_filters', [])),
                    signal_data.get('llm_verdict', ''),
                    json.dumps(signal_data.get('data_sources', [])),
                    signal_data.get('primary_source', ''),
                    signal_data.get('position_size_recommendation', 0),
                    signal_data['timestamp'].isoformat() if isinstance(signal_data['timestamp'], datetime) else signal_data['timestamp'],
                    signal_data.get('generated_by', 'CryptoSignalBot')
                ))
                
                conn.commit()
                logger.info(f"Saved signal {signal_data['uuid']} for {signal_data['symbol']}")
                return True
                
        except Exception as e:
            logger.error(f"Error saving signal: {e}")
            return False
    def serialize_to_json(obj):
        """Safely serialize objects to JSON, handling datetime objects"""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, dict):
            return {k: serialize_to_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [serialize_to_json(i) for i in obj]
        else:
            return obj

    def get_signals(
        self, 
        symbol: Optional[str] = None,
        side: Optional[str] = None,
        min_confidence: Optional[int] = None,
        valid_only: bool = False,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Retrieve signals with optional filters"""
        
        query = "SELECT * FROM signals WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        if side:
            query += " AND side = ?"
            params.append(side)
        
        if min_confidence:
            query += " AND confidence >= ?"
            params.append(min_confidence)
        
        if valid_only:
            query += " AND is_valid = 1"
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                signals = []
                for row in rows:
                    signal = dict(row)
                    # Parse JSON fields
                    signal['targets'] = json.loads(signal['targets'])
                    signal['indicators'] = json.loads(signal['indicators'])
                    signal['fear_greed_index'] = json.loads(signal['fear_greed_index'])
                    signal['validation_reasons'] = json.loads(signal['validation_reasons'])
                    signal['failed_filters'] = json.loads(signal['failed_filters'])
                    signal['data_sources'] = json.loads(signal['data_sources'])
                    signal['timestamp'] = datetime.fromisoformat(signal['timestamp'])
                    
                    signals.append(signal)
                
                return signals
                
        except Exception as e:
            logger.error(f"Error retrieving signals: {e}")
            return []
    
    def get_signal_by_uuid(self, uuid: str) -> Optional[Dict[str, Any]]:
        """Get a specific signal by UUID"""
        signals = self.get_signals()
        for signal in signals:
            if signal['uuid'] == uuid:
                return signal
        return None
    
    def update_signal_performance(
        self, 
        uuid: str, 
        result: str, 
        actual_entry: Optional[float] = None,
        exit_price: Optional[float] = None,
        pnl_pct: Optional[float] = None
    ) -> bool:
        """Update signal with actual performance data"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE signals 
                    SET status = 'CLOSED', result = ?, actual_entry_price = ?, 
                        exit_price = ?, exit_timestamp = ?, pnl_pct = ?
                    WHERE uuid = ?
                ''', (
                    result, actual_entry, exit_price, 
                    datetime.now(timezone.utc).isoformat(), pnl_pct, uuid
                ))
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Error updating signal performance: {e}")
            return False
    
    def get_performance_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get performance statistics"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Get basic stats
                cursor.execute('''
                    SELECT 
                        COUNT(*) as total_signals,
                        COUNT(CASE WHEN is_valid = 1 THEN 1 END) as valid_signals,
                        AVG(CASE WHEN is_valid = 1 THEN confidence END) as avg_confidence,
                        COUNT(CASE WHEN result = 'WIN' THEN 1 END) as wins,
                        COUNT(CASE WHEN result = 'LOSS' THEN 1 END) as losses,
                        AVG(CASE WHEN pnl_pct IS NOT NULL THEN pnl_pct END) as avg_pnl
                    FROM signals 
                    WHERE timestamp >= datetime('now', '-{} days')
                '''.format(days))
                
                row = cursor.fetchone()
                stats = dict(row)
                
                # Ensure no None values with proper defaults
                stats['total_signals'] = stats.get('total_signals') or 0
                stats['valid_signals'] = stats.get('valid_signals') or 0
                stats['avg_confidence'] = stats.get('avg_confidence') or 0.0
                stats['wins'] = stats.get('wins') or 0
                stats['losses'] = stats.get('losses') or 0
                stats['avg_pnl'] = stats.get('avg_pnl') or 0.0
                
                # Calculate win rate safely
                total_closed = stats['wins'] + stats['losses']
                stats['win_rate'] = (stats['wins'] / total_closed * 100) if total_closed > 0 else 0.0
                
                # Get symbol breakdown
                cursor.execute('''
                    SELECT symbol, COUNT(*) as count, 
                           AVG(CASE WHEN confidence IS NOT NULL THEN confidence ELSE 0 END) as avg_conf
                    FROM signals 
                    WHERE timestamp >= datetime('now', '-{} days') AND is_valid = 1
                    GROUP BY symbol
                    ORDER BY count DESC
                '''.format(days))
                
                symbol_breakdown = []
                for row in cursor.fetchall():
                    symbol_breakdown.append({
                        'symbol': row['symbol'],
                        'count': row['count'] or 0,
                        'avg_conf': row['avg_conf'] or 0.0
                    })
                
                stats['symbol_breakdown'] = symbol_breakdown
                
                return stats
                
        except Exception as e:
            logger.error(f"Error getting performance stats: {e}")
            return {
                'total_signals': 0,
                'valid_signals': 0,
                'avg_confidence': 0.0,
                'wins': 0,
                'losses': 0,
                'win_rate': 0.0,
                'avg_pnl': 0.0,
                'symbol_breakdown': []
            }