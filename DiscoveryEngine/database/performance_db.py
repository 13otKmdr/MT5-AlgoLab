"""
SQLite Database for tracking strategy performance over time
"""

import sqlite3
import json
from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class StrategyPerformanceDB:
    """
    Manages SQLite database for tracking strategy performance snapshots over time
    """

    def __init__(self, db_path: str = "database/performance.sqlite"):
        """
        Initialize database connection

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        """Create database connection and initialize tables"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.cursor = self.conn.cursor()
            self._create_tables()
            logger.info(f"Connected to performance database at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def disconnect(self):
        """Close database connection"""
        if self.conn:
            self.conn.commit()
            self.conn.close()
            logger.info("Disconnected from performance database")

    def _create_tables(self):
        """Create necessary tables if they don't exist"""
        # Strategy snapshots table - stores daily performance snapshots
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS strategy_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                strategy_id INTEGER NOT NULL,
                strategy_name TEXT NOT NULL,
                symbol TEXT NOT NULL,
                timeframe TEXT NOT NULL,
                snapshot_date TEXT NOT NULL,
                total_trades INTEGER,
                winning_trades INTEGER,
                losing_trades INTEGER,
                win_rate REAL,
                average_win REAL,
                average_loss REAL,
                profit_factor REAL,
                expectancy REAL,
                edge_score REAL,
                sharpe_ratio REAL,
                max_drawdown REAL,
                max_drawdown_pct REAL,
                total_pnl REAL,
                created_at TEXT NOT NULL,
                UNIQUE(strategy_id, snapshot_date),
                CHECK(win_rate >= 0 AND win_rate <= 100)
            )
        """)

        # Backtest results table - stores historical backtest performance
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS backtest_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                strategy_id INTEGER NOT NULL,
                strategy_name TEXT NOT NULL,
                symbol TEXT NOT NULL,
                timeframe TEXT NOT NULL,
                backtest_date TEXT NOT NULL,
                backtest_config TEXT,
                total_trades INTEGER,
                winning_trades INTEGER,
                losing_trades INTEGER,
                win_rate REAL,
                average_win REAL,
                average_loss REAL,
                profit_factor REAL,
                expectancy REAL,
                edge_score REAL,
                sharpe_ratio REAL,
                max_drawdown REAL,
                max_drawdown_pct REAL,
                max_consecutive_wins INTEGER,
                max_consecutive_losses INTEGER,
                total_pnl REAL,
                is_isomorphic INTEGER DEFAULT 0,
                is_os_verified INTEGER DEFAULT 0,
                monte_carlo_pass INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(strategy_id, backtest_date),
                CHECK(win_rate >= 0 AND win_rate <= 100)
            )
        """)

        # Create indexes for common queries
        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_snapshots_strategy_date
            ON strategy_snapshots(strategy_id, snapshot_date DESC)
        """)

        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_snapshots_date
            ON strategy_snapshots(snapshot_date DESC)
        """)

        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_backtest_strategy_date
            ON backtest_results(strategy_id, backtest_date DESC)
        """)

        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_backtest_date
            ON backtest_results(backtest_date DESC)
        """)

        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_backtest_symbol_timeframe
            ON backtest_results(symbol, timeframe)
        """)

        self.conn.commit()
        logger.info("Performance database tables created/verified")

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
