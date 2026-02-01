"""
SQLite Database for storing strategy results
"""

import sqlite3
import json
from typing import Dict, List, Optional
from datetime import datetime
import logging
from DiscoveryEngine.utils.atomic_file import atomic_write_json

logger = logging.getLogger(__name__)


class ResultsDatabase:
    """
    Manages SQLite database for strategy discovery results
    """

    def __init__(self, db_path: str = "database/results.sqlite"):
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
            logger.info(f"Connected to database at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def disconnect(self):
        """Close database connection"""
        if self.conn:
            self.conn.commit()
            self.conn.close()
            logger.info("Disconnected from database")

    def _create_tables(self):
        """Create necessary tables if they don't exist"""
        # Main strategies table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS strategies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                strategy_name TEXT NOT NULL,
                trigger_indicator TEXT NOT NULL,
                trigger_parameters TEXT NOT NULL,
                confirmation_indicator TEXT NOT NULL,
                confirmation_parameters TEXT NOT NULL,
                trendline_indicator TEXT,
                trendline_parameters TEXT,
                symbol TEXT NOT NULL,
                timeframe TEXT NOT NULL,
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
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(trigger_indicator, trigger_parameters,
                       confirmation_indicator, confirmation_parameters,
                       symbol, timeframe)
            )
        """)

        # Individual trades table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                strategy_id INTEGER NOT NULL,
                entry_idx INTEGER NOT NULL,
                exit_idx INTEGER NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL NOT NULL,
                pnl REAL NOT NULL,
                is_win INTEGER NOT NULL,
                exit_reason TEXT NOT NULL,
                FOREIGN KEY (strategy_id) REFERENCES strategies (id)
            )
        """)

        # Test runs table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS test_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_name TEXT,
                total_strategies_tested INTEGER,
                strategies_passed INTEGER,
                strategies_failed INTEGER,
                min_win_rate REAL,
                min_edge_score REAL,
                started_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)

        self.conn.commit()
        logger.info("Database tables created/verified")

    def save_strategy(self, strategy_config: Dict, performance: Dict,
                      trades: List[Dict], symbol: str = "EURUSD",
                      timeframe: str = "H1") -> Optional[int]:
        """
        Save a strategy and its results to the database

        Args:
            strategy_config: Dictionary with trigger/confirmation config
            performance: Performance metrics dictionary
            trades: List of trade dictionaries
            symbol: Trading symbol
            timeframe: Timeframe

        Returns:
            Strategy ID if successful, None otherwise
        """
        try:
            now = datetime.now().isoformat()

            # Insert strategy
            self.cursor.execute("""
                INSERT OR REPLACE INTO strategies (
                    strategy_name, trigger_indicator, trigger_parameters,
                    confirmation_indicator, confirmation_parameters,
                    trendline_indicator, trendline_parameters,
                    symbol, timeframe,
                    total_trades, winning_trades, losing_trades, win_rate,
                    average_win, average_loss, profit_factor, expectancy,
                    edge_score, sharpe_ratio, max_drawdown, max_drawdown_pct,
                    max_consecutive_wins, max_consecutive_losses, total_pnl,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                strategy_config.get("name", "Unnamed Strategy"),
                strategy_config.get("trigger_indicator", ""),
                json.dumps(strategy_config.get("trigger_parameters", [])),
                strategy_config.get("confirmation_indicator", ""),
                json.dumps(strategy_config.get("confirmation_parameters", [])),
                strategy_config.get("trendline_indicator"),
                json.dumps(strategy_config.get("trendline_parameters", [])) if strategy_config.get("trendline_parameters") else None,
                symbol,
                timeframe,
                performance.get("total_trades", 0),
                performance.get("winning_trades", 0),
                performance.get("losing_trades", 0),
                performance.get("win_rate", 0.0),
                performance.get("average_win", 0.0),
                performance.get("average_loss", 0.0),
                performance.get("profit_factor", 0.0),
                performance.get("expectancy", 0.0),
                performance.get("edge_score", 0.0),
                performance.get("sharpe_ratio", 0.0),
                performance.get("max_drawdown", 0.0),
                performance.get("max_drawdown_pct", 0.0),
                performance.get("max_consecutive_wins", 0),
                performance.get("max_consecutive_losses", 0),
                performance.get("total_pnl", 0.0),
                now,
                now
            ))

            strategy_id = self.cursor.lastrowid

            # Insert trades
            trades_data = [
                (
                    strategy_id,
                    trade["entry_idx"],
                    trade["exit_idx"],
                    trade["entry_price"],
                    trade["exit_price"],
                    trade["pnl"],
                    1 if trade["is_win"] else 0,
                    trade["exit_reason"]
                )
                for trade in trades
            ]

            self.cursor.executemany("""
                INSERT INTO trades (
                    strategy_id, entry_idx, exit_idx, entry_price,
                    exit_price, pnl, is_win, exit_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, trades_data)

            self.conn.commit()
            logger.info(f"Saved strategy ID {strategy_id} with {len(trades)} trades")
            return strategy_id

        except Exception as e:
            logger.error(f"Failed to save strategy: {e}")
            self.conn.rollback()
            return None

    def get_top_strategies(self, limit: int = 10,
                           order_by: str = "edge_score",
                           min_trades: int = 10) -> List[Dict]:
        """
        Retrieve top performing strategies

        Args:
            limit: Maximum number of strategies to return
            order_by: Column to order by (edge_score, win_rate, profit_factor, etc.)
            min_trades: Minimum number of trades required

        Returns:
            List of strategy dictionaries
        """
        # Whitelist allowed columns to prevent SQL injection
        allowed_columns = {
            "total_trades", "winning_trades", "losing_trades", "win_rate",
            "average_win", "average_loss", "profit_factor", "expectancy",
            "edge_score", "sharpe_ratio", "max_drawdown", "max_drawdown_pct",
            "max_consecutive_wins", "max_consecutive_losses", "total_pnl",
            "created_at", "updated_at"
        }

        if order_by not in allowed_columns:
            logger.warning(f"Invalid sort column '{order_by}', defaulting to 'edge_score'")
            order_by = "edge_score"

        try:
            # Whitelist allowed columns for sorting to prevent SQL injection
            allowed_sort_columns = {
                "total_trades", "winning_trades", "losing_trades", "win_rate",
                "average_win", "average_loss", "profit_factor", "expectancy",
                "edge_score", "sharpe_ratio", "max_drawdown", "max_drawdown_pct",
                "max_consecutive_wins", "max_consecutive_losses", "total_pnl",
                "created_at", "updated_at"
            }

            if order_by not in allowed_sort_columns:
                logger.warning(f"Invalid sort column '{order_by}' requested. Defaulting to 'edge_score'.")
                order_by = "edge_score"

            query = f"""
                SELECT * FROM strategies
                WHERE total_trades >= ?
                ORDER BY {order_by} DESC
                LIMIT ?
            """

            self.cursor.execute(query, (min_trades, limit))
            columns = [desc[0] for desc in self.cursor.description]
            results = []

            for row in self.cursor.fetchall():
                strategy = dict(zip(columns, row))
                # Parse JSON fields
                strategy["trigger_parameters"] = json.loads(strategy["trigger_parameters"])
                strategy["confirmation_parameters"] = json.loads(strategy["confirmation_parameters"])
                if strategy["trendline_parameters"]:
                    strategy["trendline_parameters"] = json.loads(strategy["trendline_parameters"])
                results.append(strategy)

            logger.info(f"Retrieved {len(results)} top strategies")
            return results

        except Exception as e:
            logger.error(f"Failed to get top strategies: {e}")
            return []

    def export_to_json(self, output_file: str = "candidates.json",
                       min_win_rate: float = 50.0,
                       min_edge_score: float = 0.0) -> bool:
        """
        Export passing strategies to JSON file

        Args:
            output_file: Output JSON file path
            min_win_rate: Minimum win rate filter
            min_edge_score: Minimum edge score filter

        Returns:
            True if successful
        """
        try:
            self.cursor.execute("""
                SELECT * FROM strategies
                WHERE win_rate >= ? AND edge_score >= ?
                ORDER BY edge_score DESC
            """, (min_win_rate, min_edge_score))

            columns = [desc[0] for desc in self.cursor.description]
            strategies = []

            for row in self.cursor.fetchall():
                strategy = dict(zip(columns, row))
                # Parse JSON fields
                strategy["trigger_parameters"] = json.loads(strategy["trigger_parameters"])
                strategy["confirmation_parameters"] = json.loads(strategy["confirmation_parameters"])
                if strategy["trendline_parameters"]:
                    strategy["trendline_parameters"] = json.loads(strategy["trendline_parameters"])
                strategies.append(strategy)

            # Write to file
            data = {
                "total_candidates": len(strategies),
                "filters": {
                    "min_win_rate": min_win_rate,
                    "min_edge_score": min_edge_score
                },
                "strategies": strategies
            }
            atomic_write_json(output_file, data, indent=2)

            logger.info(f"Exported {len(strategies)} strategies to {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export to JSON: {e}")
            return False

    def start_test_run(self, run_name: str, min_win_rate: float,
                       min_edge_score: float) -> int:
        """
        Record the start of a test run

        Args:
            run_name: Name of the test run
            min_win_rate: Minimum win rate filter
            min_edge_score: Minimum edge score filter

        Returns:
            Test run ID
        """
        now = datetime.now().isoformat()
        self.cursor.execute("""
            INSERT INTO test_runs (
                run_name, min_win_rate, min_edge_score, started_at
            ) VALUES (?, ?, ?, ?)
        """, (run_name, min_win_rate, min_edge_score, now))

        self.conn.commit()
        run_id = self.cursor.lastrowid
        logger.info(f"Started test run {run_id}: {run_name}")
        return run_id

    def complete_test_run(self, run_id: int, total_tested: int,
                          passed: int, failed: int):
        """
        Mark a test run as complete

        Args:
            run_id: Test run ID
            total_tested: Total strategies tested
            passed: Number that passed filters
            failed: Number that failed filters
        """
        now = datetime.now().isoformat()
        self.cursor.execute("""
            UPDATE test_runs
            SET total_strategies_tested = ?,
                strategies_passed = ?,
                strategies_failed = ?,
                completed_at = ?
            WHERE id = ?
        """, (total_tested, passed, failed, now, run_id))

        self.conn.commit()
        logger.info(f"Completed test run {run_id}: {passed}/{total_tested} passed")

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
