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

    def record_daily_snapshot(self, snapshot: Dict) -> Optional[int]:
        """
        Record a daily performance snapshot for a strategy

        Args:
            snapshot: Dictionary containing snapshot data with keys:
                - strategy_id (int): Strategy identifier
                - strategy_name (str): Strategy name
                - symbol (str): Trading symbol
                - timeframe (str): Timeframe
                - snapshot_date (date or str): Date of the snapshot
                - total_trades (int): Total number of trades
                - winning_trades (int, optional): Number of winning trades
                - losing_trades (int, optional): Number of losing trades
                - win_rate (float): Win rate percentage
                - average_win (float, optional): Average win amount
                - average_loss (float, optional): Average loss amount
                - profit_factor (float, optional): Profit factor
                - expectancy (float, optional): Expectancy
                - edge_score (float, optional): Edge score
                - sharpe_ratio (float, optional): Sharpe ratio
                - max_drawdown (float, optional): Maximum drawdown
                - max_drawdown_pct (float, optional): Maximum drawdown percentage
                - total_pnl (float, optional): Total PnL

        Returns:
            Snapshot ID if successful, None otherwise
        """
        try:
            # Convert date to string if needed
            snapshot_date = snapshot.get('snapshot_date') or snapshot.get('date')
            if isinstance(snapshot_date, datetime):
                snapshot_date = snapshot_date.date()
            if hasattr(snapshot_date, 'isoformat'):
                snapshot_date = snapshot_date.isoformat()
            elif not isinstance(snapshot_date, str):
                snapshot_date = str(snapshot_date)

            now = datetime.now().isoformat()

            # Insert or replace snapshot
            self.cursor.execute("""
                INSERT OR REPLACE INTO strategy_snapshots (
                    strategy_id, strategy_name, symbol, timeframe, snapshot_date,
                    total_trades, winning_trades, losing_trades, win_rate,
                    average_win, average_loss, profit_factor, expectancy,
                    edge_score, sharpe_ratio, max_drawdown, max_drawdown_pct,
                    total_pnl, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                snapshot.get('strategy_id'),
                snapshot.get('strategy_name', ''),
                snapshot.get('symbol', ''),
                snapshot.get('timeframe', ''),
                snapshot_date,
                snapshot.get('total_trades', 0),
                snapshot.get('winning_trades'),
                snapshot.get('losing_trades'),
                snapshot.get('win_rate', 0.0),
                snapshot.get('average_win'),
                snapshot.get('average_loss'),
                snapshot.get('profit_factor'),
                snapshot.get('expectancy'),
                snapshot.get('edge_score'),
                snapshot.get('sharpe_ratio'),
                snapshot.get('max_drawdown'),
                snapshot.get('max_drawdown_pct'),
                snapshot.get('total_pnl', 0.0),
                now
            ))

            self.conn.commit()
            snapshot_id = self.cursor.lastrowid
            logger.info(f"Recorded daily snapshot for strategy {snapshot.get('strategy_id')} on {snapshot_date}")
            return snapshot_id

        except Exception as e:
            logger.error(f"Failed to record daily snapshot: {e}")
            self.conn.rollback()
            return None
