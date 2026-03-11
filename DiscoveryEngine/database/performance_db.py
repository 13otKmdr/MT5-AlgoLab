"""
SQLite Database for tracking strategy performance over time
"""

import sqlite3
import json
from typing import Dict, List, Optional
from datetime import datetime
import logging
from statistics import mean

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
        except sqlite3.Error as e:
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

    def record_backtest(self, backtest: Dict) -> Optional[int]:
        """
        Record a backtest result for a strategy

        Args:
            backtest: Dictionary containing backtest data with keys:
                - strategy_id (int): Strategy identifier
                - strategy_name (str): Strategy name
                - symbol (str): Trading symbol
                - timeframe (str): Timeframe
                - backtest_date (date or str): Date of the backtest
                - backtest_config (dict, optional): Backtest configuration parameters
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
                - max_consecutive_wins (int, optional): Maximum consecutive wins
                - max_consecutive_losses (int, optional): Maximum consecutive losses
                - total_pnl (float, optional): Total PnL
                - is_isomorphic (bool, optional): Whether IS validation passed
                - is_os_verified (bool, optional): Whether OS validation passed
                - monte_carlo_pass (bool, optional): Whether Monte Carlo passed

        Returns:
            Backtest ID if successful, None otherwise
        """
        try:
            # Convert date to string if needed
            backtest_date = backtest.get('backtest_date') or backtest.get('date')
            if isinstance(backtest_date, datetime):
                backtest_date = backtest_date.date()
            if hasattr(backtest_date, 'isoformat'):
                backtest_date = backtest_date.isoformat()
            elif not isinstance(backtest_date, str):
                backtest_date = str(backtest_date)

            now = datetime.now().isoformat()

            # Serialize backtest_config to JSON if it's a dict
            backtest_config = backtest.get('backtest_config')
            if isinstance(backtest_config, dict):
                backtest_config = json.dumps(backtest_config)
            elif backtest_config is None:
                backtest_config = None

            # Insert or replace backtest result
            self.cursor.execute("""
                INSERT OR REPLACE INTO backtest_results (
                    strategy_id, strategy_name, symbol, timeframe, backtest_date,
                    backtest_config, total_trades, winning_trades, losing_trades,
                    win_rate, average_win, average_loss, profit_factor, expectancy,
                    edge_score, sharpe_ratio, max_drawdown, max_drawdown_pct,
                    max_consecutive_wins, max_consecutive_losses, total_pnl,
                    is_isomorphic, is_os_verified, monte_carlo_pass,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                backtest.get('strategy_id'),
                backtest.get('strategy_name', ''),
                backtest.get('symbol', ''),
                backtest.get('timeframe', ''),
                backtest_date,
                backtest_config,
                backtest.get('total_trades', 0),
                backtest.get('winning_trades'),
                backtest.get('losing_trades'),
                backtest.get('win_rate', 0.0),
                backtest.get('average_win'),
                backtest.get('average_loss'),
                backtest.get('profit_factor'),
                backtest.get('expectancy'),
                backtest.get('edge_score'),
                backtest.get('sharpe_ratio'),
                backtest.get('max_drawdown'),
                backtest.get('max_drawdown_pct'),
                backtest.get('max_consecutive_wins'),
                backtest.get('max_consecutive_losses'),
                backtest.get('total_pnl', 0.0),
                1 if backtest.get('is_isomorphic') else 0,
                1 if backtest.get('is_os_verified') else 0,
                1 if backtest.get('monte_carlo_pass') else 0,
                now,
                now
            ))

            self.conn.commit()
            backtest_id = self.cursor.lastrowid
            logger.info(f"Recorded backtest for strategy {backtest.get('strategy_id')} on {backtest_date}")
            return backtest_id

        except Exception as e:
            logger.error(f"Failed to record backtest: {e}")
            self.conn.rollback()
            return None

    def get_historical_performance(self, strategy_id: Optional[int] = None,
                                   days: int = 30,
                                   data_type: str = "snapshots") -> List[Dict]:
        """
        Retrieve historical performance data for a strategy

        Args:
            strategy_id: Strategy identifier (None for all strategies)
            days: Number of days to look back (30, 90, 180, etc.)
            data_type: Type of data to retrieve ("snapshots" or "backtests")

        Returns:
            List of performance dictionaries ordered by date descending
        """
        try:
            # Validate data_type parameter
            if data_type not in ["snapshots", "backtests"]:
                logger.warning(f"Invalid data_type '{data_type}', defaulting to 'snapshots'")
                data_type = "snapshots"

            # Select table and date column based on data_type
            if data_type == "snapshots":
                table = "strategy_snapshots"
                date_col = "snapshot_date"
            else:
                table = "backtest_results"
                date_col = "backtest_date"

            # Prevent SQL injection in date modifier by using parameterized inputs
            date_modifier = f"-{int(days)} days"

            # Build query with optional strategy_id filter
            if strategy_id is not None:
                query = f"""
                    SELECT * FROM {table}
                    WHERE strategy_id = ?
                    AND date({date_col}) >= date('now', ?)
                    ORDER BY {date_col} DESC
                """
                self.cursor.execute(query, (strategy_id, date_modifier))
            else:
                query = f"""
                    SELECT * FROM {table}
                    WHERE date({date_col}) >= date('now', ?)
                    ORDER BY {date_col} DESC
                """
                self.cursor.execute(query, (date_modifier,))

            # Fetch results and convert to dictionaries
            columns = [desc[0] for desc in self.cursor.description]
            results = []

            for row in self.cursor.fetchall():
                record = dict(zip(columns, row))
                # Parse JSON fields for backtest results
                if data_type == "backtests" and record.get("backtest_config"):
                    try:
                        record["backtest_config"] = json.loads(record["backtest_config"])
                    except (json.JSONDecodeError, TypeError):
                        # Keep as string if JSON parsing fails
                        pass
                results.append(record)

            logger.info(f"Retrieved {len(results)} {data_type} for strategy {strategy_id} over last {days} days")
            return results

        except Exception as e:
            logger.error(f"Failed to get historical performance: {e}")
            return []

    def compare_live_vs_backtest(self, strategy_id: int) -> Optional[Dict]:
        """
        Compare live trading performance against backtest results for a strategy

        Args:
            strategy_id: Strategy identifier to compare

        Returns:
            Dictionary containing:
                - strategy_id (int): Strategy identifier
                - strategy_name (str): Strategy name
                - live (dict): Latest live snapshot data with key metrics
                - backtest (dict): Latest backtest result data with key metrics
                - comparison (dict): Metric differences and analysis:
                    - win_rate_diff (float): Live - Backtest win rate
                    - profit_factor_diff (float): Live - Backtest profit factor
                    - expectancy_diff (float): Live - Backtest expectancy
                    - total_trades_diff (int): Live - Backtest trade count
                    - performance_ratio (float): Live win rate / Backtest win rate
                    - is_underperforming (bool): True if live win rate < backtest win rate
                - analysis (str): Textual analysis of performance comparison
            Returns None if data is insufficient for comparison
        """
        try:
            # Get latest live snapshot
            self.cursor.execute("""
                SELECT * FROM strategy_snapshots
                WHERE strategy_id = ?
                ORDER BY snapshot_date DESC
                LIMIT 1
            """, (strategy_id,))

            snapshot_columns = [desc[0] for desc in self.cursor.description]
            live_row = self.cursor.fetchone()

            # Get latest backtest result
            self.cursor.execute("""
                SELECT * FROM backtest_results
                WHERE strategy_id = ?
                ORDER BY backtest_date DESC
                LIMIT 1
            """, (strategy_id,))

            backtest_columns = [desc[0] for desc in self.cursor.description]
            backtest_row = self.cursor.fetchone()

            # Check if we have both data sources
            if not live_row:
                logger.warning(f"No live snapshot data found for strategy {strategy_id}")
                return None

            if not backtest_row:
                logger.warning(f"No backtest data found for strategy {strategy_id}")
                return None

            # Convert rows to dictionaries
            live_data = dict(zip(snapshot_columns, live_row))
            backtest_data = dict(zip(backtest_columns, backtest_row))

            # Parse JSON fields for backtest
            if backtest_data.get("backtest_config"):
                try:
                    backtest_data["backtest_config"] = json.loads(backtest_data["backtest_config"])
                except (json.JSONDecodeError, TypeError):
                    pass

            # Extract key metrics for comparison
            live_win_rate = live_data.get("win_rate", 0.0) or 0.0
            backtest_win_rate = backtest_data.get("win_rate", 0.0) or 0.0

            live_profit_factor = live_data.get("profit_factor", 0.0) or 0.0
            backtest_profit_factor = backtest_data.get("profit_factor", 0.0) or 0.0

            live_expectancy = live_data.get("expectancy", 0.0) or 0.0
            backtest_expectancy = backtest_data.get("expectancy", 0.0) or 0.0

            live_trades = live_data.get("total_trades", 0) or 0
            backtest_trades = backtest_data.get("total_trades", 0) or 0

            # Calculate differences
            win_rate_diff = live_win_rate - backtest_win_rate
            profit_factor_diff = live_profit_factor - backtest_profit_factor
            expectancy_diff = live_expectancy - backtest_expectancy
            trades_diff = live_trades - backtest_trades

            # Calculate performance ratio
            performance_ratio = (live_win_rate / backtest_win_rate
                               if backtest_win_rate > 0 else 0.0)

            # Determine if underperforming
            is_underperforming = live_win_rate < backtest_win_rate

            # Generate analysis text
            analysis_parts = []
            if is_underperforming:
                analysis_parts.append(
                    f"⚠️ UNDERPERFORMING: Live win rate ({live_win_rate:.1f}%) is "
                    f"{abs(win_rate_diff):.1f}% below backtest ({backtest_win_rate:.1f}%)"
                )
            else:
                analysis_parts.append(
                    f"✅ OUTPERFORMING: Live win rate ({live_win_rate:.1f}%) is "
                    f"{win_rate_diff:.1f}% above backtest ({backtest_win_rate:.1f}%)"
                )

            if profit_factor_diff != 0:
                direction = "lower" if profit_factor_diff < 0 else "higher"
                analysis_parts.append(
                    f"Profit factor is {direction} ({live_profit_factor:.2f} vs "
                    f"{backtest_profit_factor:.2f})"
                )

            if expectancy_diff != 0:
                direction = "lower" if expectancy_diff < 0 else "higher"
                analysis_parts.append(
                    f"Expectancy is {direction} ({live_expectancy:.2f} vs "
                    f"{backtest_expectancy:.2f})"
                )

            # Build comparison result
            result = {
                "strategy_id": strategy_id,
                "strategy_name": live_data.get("strategy_name", "Unknown"),
                "live": {
                    "snapshot_date": live_data.get("snapshot_date"),
                    "total_trades": live_trades,
                    "win_rate": live_win_rate,
                    "profit_factor": live_profit_factor,
                    "expectancy": live_expectancy,
                    "sharpe_ratio": live_data.get("sharpe_ratio") or 0.0,
                    "max_drawdown_pct": live_data.get("max_drawdown_pct") or 0.0,
                    "total_pnl": live_data.get("total_pnl") or 0.0
                },
                "backtest": {
                    "backtest_date": backtest_data.get("backtest_date"),
                    "total_trades": backtest_trades,
                    "win_rate": backtest_win_rate,
                    "profit_factor": backtest_profit_factor,
                    "expectancy": backtest_expectancy,
                    "sharpe_ratio": backtest_data.get("sharpe_ratio") or 0.0,
                    "max_drawdown_pct": backtest_data.get("max_drawdown_pct") or 0.0,
                    "total_pnl": backtest_data.get("total_pnl") or 0.0,
                    "is_isomorphic": bool(backtest_data.get("is_isomorphic")),
                    "is_os_verified": bool(backtest_data.get("is_os_verified")),
                    "monte_carlo_pass": bool(backtest_data.get("monte_carlo_pass"))
                },
                "comparison": {
                    "win_rate_diff": round(win_rate_diff, 2),
                    "profit_factor_diff": round(profit_factor_diff, 2),
                    "expectancy_diff": round(expectancy_diff, 2),
                    "total_trades_diff": trades_diff,
                    "performance_ratio": round(performance_ratio, 2),
                    "is_underperforming": is_underperforming
                },
                "analysis": " | ".join(analysis_parts)
            }

            logger.info(
                f"Comparison for strategy {strategy_id}: "
                f"Live WR={live_win_rate:.1f}% vs Backtest WR={backtest_win_rate:.1f}% "
                f"(diff={win_rate_diff:+.1f}%)"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to compare live vs backtest for strategy {strategy_id}: {e}")
            return None

    def detect_degradation(self, strategy_id: int,
                          lookback_days: int = 90,
                          rolling_window: int = 30,
                          sharpe_threshold: float = 0.5,
                          winrate_threshold: float = 5.0) -> Optional[Dict]:
        """
        Detect strategy performance degradation using rolling metrics

        Analyzes historical performance data to identify declining trends in
        Sharpe ratio and win rate. Compares recent performance against
        historical baseline.

        Args:
            strategy_id: Strategy identifier to analyze
            lookback_days: Total period to analyze (default: 90 days)
            rolling_window: Window size for rolling calculations (default: 30 days)
            sharpe_threshold: Sharpe ratio decline threshold (default: 0.5)
            winrate_threshold: Win rate decline threshold in % (default: 5.0%)

        Returns:
            Dictionary containing:
                - strategy_id (int): Strategy identifier
                - strategy_name (str): Strategy name
                - analysis_period (dict): Period details (lookback_days, rolling_window)
                - data_points (int): Number of snapshots analyzed
                - baseline (dict): Historical baseline metrics
                - recent (dict): Recent performance metrics
                - degradation_detected (bool): Whether degradation is detected
                - metrics (dict): Detailed metric comparisons:
                    - sharpe_ratio_change (float): Recent - Baseline Sharpe
                    - win_rate_change (float): Recent - Baseline win rate (%)
                    - sharpe_decline_pct (float): Sharpe decline as percentage
                    - win_rate_decline_pct (float): Win rate decline as percentage
                - alerts (list): List of alert strings for detected issues
                - recommendations (list): List of actionable recommendations
            Returns None if insufficient data
        """
        try:
            # Get historical snapshots
            snapshots = self.get_historical_performance(
                strategy_id=strategy_id,
                days=lookback_days,
                data_type="snapshots"
            )

            # Sort by date ascending for time series analysis
            snapshots = sorted(snapshots, key=lambda x: x.get('snapshot_date', ''))

            # Check minimum data requirements
            min_data_points = max(rolling_window, 10)  # At least rolling_window or 10 points
            if len(snapshots) < min_data_points:
                logger.warning(
                    f"Insufficient data for degradation detection: "
                    f"{len(snapshots)} snapshots (need at least {min_data_points})"
                )
                return None

            # Extract metrics arrays
            sharpe_ratios = []
            win_rates = []
            dates = []

            for snap in snapshots:
                # Handle None values
                sharpe = snap.get('sharpe_ratio')
                win_rate = snap.get('win_rate')

                # Skip records with missing critical metrics
                if sharpe is None or win_rate is None:
                    continue

                sharpe_ratios.append(float(sharpe) if sharpe else 0.0)
                win_rates.append(float(win_rate) if win_rate else 0.0)
                dates.append(snap.get('snapshot_date'))

            # Check if we still have enough data after filtering
            if len(sharpe_ratios) < min_data_points:
                logger.warning(
                    f"Insufficient valid data after filtering: "
                    f"{len(sharpe_ratios)} valid snapshots"
                )
                return None

            # Calculate baseline (first half of data)
            split_point = len(sharpe_ratios) // 2
            baseline_sharpe = mean(sharpe_ratios[:split_point])
            baseline_winrate = mean(win_rates[:split_point])

            # Calculate recent performance (last rolling_window points)
            recent_start = max(0, len(sharpe_ratios) - rolling_window)
            recent_sharpe = mean(sharpe_ratios[recent_start:])
            recent_winrate = mean(win_rates[recent_start:])

            # Calculate changes
            sharpe_change = recent_sharpe - baseline_sharpe
            winrate_change = recent_winrate - baseline_winrate

            # Calculate percentage declines
            sharpe_decline_pct = 0.0
            if baseline_sharpe > 0:
                sharpe_decline_pct = (sharpe_change / baseline_sharpe) * 100

            winrate_decline_pct = 0.0
            if baseline_winrate > 0:
                winrate_decline_pct = (winrate_change / baseline_winrate) * 100

            # Detect degradation
            sharpe_degraded = sharpe_change < -sharpe_threshold
            winrate_degraded = winrate_change < -winrate_threshold
            degradation_detected = sharpe_degraded or winrate_degraded

            # Build alerts list
            alerts = []
            if sharpe_degraded:
                alerts.append(
                    f"⚠️ Sharpe ratio declined by {abs(sharpe_change):.2f} "
                    f"({abs(sharpe_decline_pct):.1f}%) - "
                    f"from {baseline_sharpe:.2f} to {recent_sharpe:.2f}"
                )

            if winrate_degraded:
                alerts.append(
                    f"⚠️ Win rate declined by {abs(winrate_change):.1f}% "
                    f"({abs(winrate_decline_pct):.1f}%) - "
                    f"from {baseline_winrate:.1f}% to {recent_winrate:.1f}%"
                )

            if not degradation_detected:
                alerts.append("✅ No significant degradation detected")

            # Generate recommendations
            recommendations = []
            if degradation_detected:
                if sharpe_degraded and winrate_degraded:
                    recommendations.append(
                        "🚨 CRITICAL: Both Sharpe ratio and win rate degrading. "
                        "Consider pausing this strategy immediately."
                    )
                elif sharpe_degraded:
                    recommendations.append(
                        "⚡ Sharpe ratio declining. Monitor risk-adjusted returns "
                        "and consider position sizing adjustments."
                    )
                elif winrate_degraded:
                    recommendations.append(
                        "📉 Win rate declining. Review market conditions and "
                        "strategy parameters before opening new positions."
                    )

                # Additional recommendations based on severity
                if abs(sharpe_decline_pct) > 50:
                    recommendations.append(
                        "🔴 SEVERE: Sharpe ratio decline > 50%. Strongly recommend "
                        "removing from live trading portfolio."
                    )
                elif abs(winrate_decline_pct) > 30:
                    recommendations.append(
                        "🟠 HIGH: Win rate decline > 30%. Review strategy logic "
                        "and market regime compatibility."
                    )
            else:
                recommendations.append(
                    "✅ Strategy performance stable within acceptable thresholds. "
                    "Continue normal monitoring."
                )

            # Get strategy name
            strategy_name = snapshots[0].get('strategy_name', 'Unknown')

            # Build result
            result = {
                "strategy_id": strategy_id,
                "strategy_name": strategy_name,
                "analysis_period": {
                    "lookback_days": lookback_days,
                    "rolling_window": rolling_window,
                    "data_points": len(sharpe_ratios),
                    "date_range": {
                        "start": dates[0] if dates else None,
                        "end": dates[-1] if dates else None
                    }
                },
                "baseline": {
                    "sharpe_ratio": round(float(baseline_sharpe), 3),
                    "win_rate": round(float(baseline_winrate), 2)
                },
                "recent": {
                    "sharpe_ratio": round(float(recent_sharpe), 3),
                    "win_rate": round(float(recent_winrate), 2)
                },
                "degradation_detected": degradation_detected,
                "metrics": {
                    "sharpe_ratio_change": round(float(sharpe_change), 3),
                    "win_rate_change": round(float(winrate_change), 2),
                    "sharpe_decline_pct": round(float(sharpe_decline_pct), 1),
                    "win_rate_decline_pct": round(float(winrate_decline_pct), 1)
                },
                "alerts": alerts,
                "recommendations": recommendations
            }

            logger.info(
                f"Degradation analysis for strategy {strategy_id}: "
                f"Sharpe change={sharpe_change:+.2f}, "
                f"Win rate change={winrate_change:+.1f}%, "
                f"Degraded={degradation_detected}"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to detect degradation for strategy {strategy_id}: {e}")
            return None

