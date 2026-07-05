"""
Results Service for querying SQLite database
Provides methods to query discovery results and export to various formats.
"""

import sqlite3
import json
import csv
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class ResultsService:
    """
    Service for querying and exporting strategy discovery results from SQLite database
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize results service

        Args:
            db_path: Path to SQLite database file (defaults to DiscoveryEngine/database/results.sqlite)
        """
        if db_path is None:
            # Use absolute path from project root
            from pathlib import Path
            project_root = Path(__file__).parent.parent.parent
            db_path = str(project_root / "DiscoveryEngine" / "database" / "results.sqlite")

        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        """Create database connection"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # Return rows as dictionaries
            self.cursor = self.conn.cursor()
            logger.info(f"Connected to database at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def disconnect(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Disconnected from database")

    def _parse_strategy_row(self, row: sqlite3.Row) -> Dict:
        """
        Parse a strategy row from database, converting JSON fields

        Args:
            row: SQLite row object

        Returns:
            Dictionary with parsed strategy data
        """
        strategy = dict(row)

        # Parse JSON fields
        try:
            if strategy.get("trigger_parameters"):
                strategy["trigger_parameters"] = json.loads(strategy["trigger_parameters"])
            if strategy.get("confirmation_parameters"):
                strategy["confirmation_parameters"] = json.loads(strategy["confirmation_parameters"])
            if strategy.get("trendline_parameters"):
                strategy["trendline_parameters"] = json.loads(strategy["trendline_parameters"])
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON parameters: {e}")

        return strategy

    def get_strategies(
        self,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        min_win_rate: Optional[float] = None,
        min_edge_score: Optional[float] = None,
        min_trades: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
        order_by: str = "edge_score",
        order_desc: bool = True
    ) -> Tuple[List[Dict], int]:
        """
        Query strategies with optional filters

        Args:
            symbol: Filter by symbol (e.g., 'BTCF26', 'EURUSD')
            timeframe: Filter by timeframe (e.g., 'H1', 'H4', 'D1')
            min_win_rate: Minimum win rate (0-100)
            min_edge_score: Minimum edge score
            min_trades: Minimum number of trades
            limit: Maximum number of results to return
            offset: Number of results to skip (for pagination)
            order_by: Column to sort by
            order_desc: Sort descending if True, ascending if False

        Returns:
            Tuple of (list of strategy dictionaries, total count)
        """
        # Whitelist allowed columns for sorting
        allowed_columns = {
            "id", "strategy_name", "symbol", "timeframe",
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
            # Build query
            conditions = []
            params = []

            if symbol:
                conditions.append("symbol = ?")
                params.append(symbol)

            if timeframe:
                conditions.append("timeframe = ?")
                params.append(timeframe)

            if min_win_rate is not None:
                conditions.append("win_rate >= ?")
                params.append(min_win_rate)

            if min_edge_score is not None:
                conditions.append("edge_score >= ?")
                params.append(min_edge_score)

            if min_trades is not None:
                conditions.append("total_trades >= ?")
                params.append(min_trades)

            where_clause = " AND ".join(conditions) if conditions else "1=1"

            # Get total count
            count_query = f"SELECT COUNT(*) as count FROM strategies WHERE {where_clause}"
            self.cursor.execute(count_query, params)
            total_count = self.cursor.fetchone()["count"]

            # Validate order_by against a whitelist to prevent SQL injection
            valid_order_columns = [
                "id", "strategy_name", "symbol", "timeframe",
                "total_trades", "winning_trades", "losing_trades", "win_rate",
                "average_win", "average_loss", "profit_factor", "expectancy",
                "edge_score", "sharpe_ratio", "max_drawdown", "max_drawdown_pct",
                "max_consecutive_wins", "max_consecutive_losses", "total_pnl",
                "trigger_indicator", "confirmation_indicator", "trendline_indicator",
                "created_at", "updated_at"
            ]

            safe_order_by = order_by if order_by in valid_order_columns else "edge_score"

            # Get paginated results
            order_direction = "DESC" if order_desc else "ASC"
            query = f"""
                SELECT * FROM strategies
                WHERE {where_clause}
                ORDER BY {safe_order_by} {order_direction}
                LIMIT ? OFFSET ?
            """

            self.cursor.execute(query, params + [limit, offset])
            rows = self.cursor.fetchall()

            strategies = [self._parse_strategy_row(row) for row in rows]

            logger.info(f"Retrieved {len(strategies)} strategies (total: {total_count})")
            return strategies, total_count

        except Exception as e:
            logger.error(f"Failed to query strategies: {e}")
            return [], 0

    def get_top_strategies(
        self,
        limit: int = 10,
        order_by: str = "edge_score",
        min_trades: int = 10,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None
    ) -> List[Dict]:
        """
        Retrieve top performing strategies

        Args:
            limit: Maximum number of strategies to return
            order_by: Column to order by (edge_score, win_rate, profit_factor, etc.)
            min_trades: Minimum number of trades required
            symbol: Filter by symbol
            timeframe: Filter by timeframe

        Returns:
            List of strategy dictionaries
        """
        strategies, _ = self.get_strategies(
            min_trades=min_trades,
            symbol=symbol,
            timeframe=timeframe,
            limit=limit,
            order_by=order_by,
            order_desc=True
        )

        return strategies

    def get_strategy_by_id(self, strategy_id: int) -> Optional[Dict]:
        """
        Retrieve a single strategy by ID

        Args:
            strategy_id: Strategy ID

        Returns:
            Strategy dictionary or None if not found
        """
        try:
            query = "SELECT * FROM strategies WHERE id = ?"
            self.cursor.execute(query, (strategy_id,))
            row = self.cursor.fetchone()

            if row:
                return self._parse_strategy_row(row)
            return None

        except Exception as e:
            logger.error(f"Failed to get strategy by ID: {e}")
            return None

    def get_strategy_trades(self, strategy_id: int) -> List[Dict]:
        """
        Retrieve all trades for a strategy

        Args:
            strategy_id: Strategy ID

        Returns:
            List of trade dictionaries
        """
        try:
            query = "SELECT * FROM trades WHERE strategy_id = ? ORDER BY entry_idx"
            self.cursor.execute(query, (strategy_id,))
            rows = self.cursor.fetchall()

            trades = [dict(row) for row in rows]
            logger.info(f"Retrieved {len(trades)} trades for strategy {strategy_id}")
            return trades

        except Exception as e:
            logger.error(f"Failed to get strategy trades: {e}")
            return []

    def get_summary_stats(self) -> Dict:
        """
        Get summary statistics for all strategies

        Returns:
            Dictionary with summary statistics
        """
        try:
            query = """
                SELECT
                    COUNT(*) as total_strategies,
                    COUNT(DISTINCT symbol) as total_symbols,
                    COUNT(DISTINCT timeframe) as total_timeframes,
                    AVG(win_rate) as avg_win_rate,
                    AVG(profit_factor) as avg_profit_factor,
                    AVG(edge_score) as avg_edge_score,
                    AVG(total_trades) as avg_trades,
                    MAX(win_rate) as max_win_rate,
                    MAX(profit_factor) as max_profit_factor
                FROM strategies
            """

            self.cursor.execute(query)
            row = self.cursor.fetchone()

            return dict(row) if row else {}

        except Exception as e:
            logger.error(f"Failed to get summary stats: {e}")
            return {}

    def get_symbols(self) -> List[str]:
        """
        Get list of all unique symbols in database

        Returns:
            List of symbol strings
        """
        try:
            query = "SELECT DISTINCT symbol FROM strategies ORDER BY symbol"
            self.cursor.execute(query)
            rows = self.cursor.fetchall()

            symbols = [row["symbol"] for row in rows]
            return symbols

        except Exception as e:
            logger.error(f"Failed to get symbols: {e}")
            return []

    def get_timeframes(self) -> List[str]:
        """
        Get list of all unique timeframes in database

        Returns:
            List of timeframe strings
        """
        try:
            query = "SELECT DISTINCT timeframe FROM strategies ORDER BY timeframe"
            self.cursor.execute(query)
            rows = self.cursor.fetchall()

            timeframes = [row["timeframe"] for row in rows]
            return timeframes

        except Exception as e:
            logger.error(f"Failed to get timeframes: {e}")
            return []

    def export_to_json(
        self,
        output_file: str,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        min_win_rate: Optional[float] = None,
        min_edge_score: Optional[float] = None
    ) -> bool:
        """
        Export strategies to JSON file

        Args:
            output_file: Output file path
            symbol: Filter by symbol
            timeframe: Filter by timeframe
            min_win_rate: Minimum win rate filter
            min_edge_score: Minimum edge score filter

        Returns:
            True if successful
        """
        try:
            strategies, total_count = self.get_strategies(
                symbol=symbol,
                timeframe=timeframe,
                min_win_rate=min_win_rate,
                min_edge_score=min_edge_score,
                limit=10000  # High limit for export
            )

            data = {
                "total_candidates": total_count,
                "exported_at": datetime.now().isoformat(),
                "filters": {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "min_win_rate": min_win_rate,
                    "min_edge_score": min_edge_score
                },
                "strategies": strategies
            }

            with open(output_file, 'w') as f:
                json.dump(data, f, indent=2)

            logger.info(f"Exported {len(strategies)} strategies to {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export to JSON: {e}")
            return False

    def export_to_csv(
        self,
        output_file: str,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        min_win_rate: Optional[float] = None,
        min_edge_score: Optional[float] = None
    ) -> bool:
        """
        Export strategies to CSV file

        Args:
            output_file: Output file path
            symbol: Filter by symbol
            timeframe: Filter by timeframe
            min_win_rate: Minimum win rate filter
            min_edge_score: Minimum edge score filter

        Returns:
            True if successful
        """
        try:
            strategies, _ = self.get_strategies(
                symbol=symbol,
                timeframe=timeframe,
                min_win_rate=min_win_rate,
                min_edge_score=min_edge_score,
                limit=10000  # High limit for export
            )

            if not strategies:
                logger.warning("No strategies to export")
                return False

            # Flatten nested JSON fields for CSV
            fieldnames = [
                "id", "strategy_name", "symbol", "timeframe",
                "total_trades", "winning_trades", "losing_trades", "win_rate",
                "average_win", "average_loss", "profit_factor", "expectancy",
                "edge_score", "sharpe_ratio", "max_drawdown", "max_drawdown_pct",
                "max_consecutive_wins", "max_consecutive_losses", "total_pnl",
                "trigger_indicator", "confirmation_indicator", "trendline_indicator",
                "created_at", "updated_at"
            ]

            with open(output_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()

                for strategy in strategies:
                    # Convert parameters to string for CSV
                    row = strategy.copy()
                    if row.get("trigger_parameters"):
                        row["trigger_indicator"] = f'{row["trigger_indicator"]}:{row["trigger_parameters"]}'
                    if row.get("confirmation_parameters"):
                        row["confirmation_indicator"] = f'{row["confirmation_indicator"]}:{row["confirmation_parameters"]}'
                    if row.get("trendline_parameters"):
                        row["trendline_indicator"] = f'{row["trendline_indicator"]}:{row["trendline_parameters"]}'

                    writer.writerow(row)

            logger.info(f"Exported {len(strategies)} strategies to {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            return False

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
