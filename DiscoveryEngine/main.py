"""
Discovery Engine Main Orchestrator
Uses official MetaTrader5 Python package
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
import sqlite3
import numpy as np

from bridge.mt5_client import MT5Client
from logic.validation import StrategyValidator
from logic.statistics import PerformanceCalculator
from DiscoveryEngine.utils.atomic_file import atomic_write_json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DiscoveryEngine:
    """Discovery Engine using official MT5 Python package"""
    
    def __init__(self, config_path: str = "config/strategies.json"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.mt5_client = MT5Client()
        self.validator = StrategyValidator(
            lookforward_candles=self.config.get("lookforward_candles", 10),
            min_samples=self.config.get("min_samples", 30)
        )
        self.calculator = PerformanceCalculator(
            min_win_rate=self.config.get("min_win_rate", 0.50),
            min_edge_score=self.config.get("min_edge_score", 1.0)
        )
        self.use_one_candle_rule = self.config.get("use_one_candle_rule", False)
        self.use_bridge_too_far = self.config.get("use_bridge_too_far", False)
        self.db_path = Path("database/results.sqlite")
        self.conn = None
        self.cursor = None
        self._init_database()
    
    def _load_config(self) -> Dict:
        if not self.config_path.exists():
            return {}
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def _init_database(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        self.cursor.execute("DROP TABLE IF EXISTS strategies")
        self.cursor.execute("""CREATE TABLE IF NOT EXISTS strategies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT, timeframe TEXT,
            trigger_name TEXT, trigger_params TEXT,
            confirmation_name TEXT, confirmation_params TEXT,
            total_trades INTEGER, wins INTEGER, losses INTEGER,
            win_rate REAL, edge_score REAL, profit_factor REAL,
            sharpe_ratio REAL, expectancy_pips REAL,
            max_drawdown_pips REAL, total_pips REAL,
            avg_win_pips REAL, avg_loss_pips REAL,
            tested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(symbol, timeframe, trigger_name, trigger_params, confirmation_name, confirmation_params)
        )""")
        self.conn.commit()

    def close(self):
        """Closes the database connection."""
        if self.conn:
            self.conn.close()

    def run_discovery(self, data_count: int = 1000):
        """Run discovery process using MT5 price data and built-in indicators"""
        logger.info("Starting Discovery Engine (MT5 Built-in Indicators)...")
        
        if not self.mt5_client.connect():
            logger.error("Failed to connect to MT5")
            return
        
        symbols = self.config.get("symbols", ["EURUSD"])
        timeframe = self.config.get("timeframe", "H1")
        triggers = self.config.get("triggers", [])
        confirmations = self.config.get("confirmations", [])
        
        candidates = []
        
        try:
            for symbol in symbols:
                logger.info(f"Processing Symbol: {symbol} ({timeframe})")
                
                # Get price data
                price_data = self.mt5_client.get_price_data(
                    symbol=symbol,
                    timeframe=timeframe,
                    count=data_count
                )
                
                if price_data is None or len(price_data) == 0:
                    logger.warning(f"No price data for {symbol}, skipping...")
                    continue
                
                close_prices = price_data['close'].values
                high_prices = price_data['high'].values
                low_prices = price_data['low'].values
                
                # Pre-fetch confirmations to avoid redundant calculations in nested loop
                processed_confirmations = []
                for confirmation in confirmations:
                    c_params = {}
                    c_param_list = confirmation.get("parameters", [])
                    c_name = confirmation["name"]

                    # Map params list to dict based on indicator
                    if c_name.upper() in ["RSI", "CCI", "MOMENTUM", "QQE", "AROON"]:
                        c_params = {"period": c_param_list[0]} if c_param_list else {"period": 14}
                    elif c_name.upper() == "STOCHASTIC":
                        c_params = {"k_period": c_param_list[0]} if c_param_list else {"k_period": 14}

                    c_buffer = self.mt5_client.get_indicator_data(
                        symbol=symbol,
                        timeframe=timeframe,
                        name=c_name,
                        params=c_params,
                        count=data_count
                    )

                    if c_buffer is not None and len(c_buffer) > 0:
                        processed_confirmations.append({
                            "config": confirmation,
                            "buffer": c_buffer
                        })

                for trigger in triggers:
                    # Get trigger buffer using get_indicator_data (handles Python indicators)
                    t_params = {}
                    t_param_list = trigger.get("parameters", [])
                    t_name = trigger["name"]
                    
                    # Map params list to dict based on indicator
                    if t_name.upper() in ["RSI", "CCI", "TRIX", "MOMENTUM", "ROC"]:
                        t_params = {"period": t_param_list[0]} if t_param_list else {"period": 14}
                    elif t_name.upper() in ["IMPULSE_MACD", "MACD"]:
                        t_params = {"fast": t_param_list[0], "slow": t_param_list[1], "signal": t_param_list[2]} if len(t_param_list) >= 3 else {}
                    elif t_name.upper() == "STOCHASTIC":
                        t_params = {"k_period": t_param_list[0]} if t_param_list else {"k_period": 14}
                    
                    t_buffer = self.mt5_client.get_indicator_data(
                        symbol=symbol,
                        timeframe=timeframe,
                        name=t_name,
                        params=t_params,
                        count=data_count
                    )
                    
                    if t_buffer is None or len(t_buffer) == 0:
                        continue
                        
                    for p_conf in processed_confirmations:
                        confirmation = p_conf["config"]
                        c_buffer = p_conf["buffer"]
                        
                        logger.info(f"Testing: {trigger['name']} + {confirmation['name']} on {symbol}")
                        
# Get baseline buffer if Bridge Too Far rule is enabled
                        baseline_buffer = None
                        if self.use_bridge_too_far:
                            # Use a simple moving average as baseline for this example
                            baseline_params = {"period": 50}
                            baseline_buffer = self.mt5_client.get_indicator_data(
                                symbol=symbol,
                                timeframe=timeframe,
                                name="SMA",
                                params=baseline_params,
                                count=data_count
                            )
                        
                        # Run validation with advanced NNFX rules
                        result = self.validator.test_strategy_combination(
                            trigger_buffer=t_buffer.tolist(),
                            confirmation_buffer=c_buffer.tolist(),
                            price_buffer=close_prices.tolist(),
                            trigger_config=trigger.get("config", {}),
                            confirmation_config=confirmation.get("config", {}),
                            baseline_buffer=baseline_buffer.tolist() if baseline_buffer is not None else None,
                            use_one_candle_rule=self.use_one_candle_rule,
                            use_bridge_too_far=self.use_bridge_too_far
                        )
                        
                        if result:
                            # Calculate extended metrics
                            metrics = self.calculator.calculate_all_metrics(result)
                            
                            # Merge results
                            full_metrics = {
                                "symbol": symbol,
                                "timeframe": timeframe,
                                "trigger_name": trigger["name"],
                                "trigger_params": str(trigger.get("parameters", [])),
                                "confirmation_name": confirmation["name"],
                                "confirmation_params": str(confirmation.get("parameters", [])),
                                **result,
                                **metrics
                            }
                            
                            # Check if candidate
                            if full_metrics["win_rate"] >= self.calculator.min_win_rate and \
                               full_metrics["edge_score"] >= self.calculator.min_edge_score:
                                logger.info(f" -> Candidate found! Win Rate: {full_metrics['win_rate']:.2f}, Edge: {full_metrics['edge_score']:.2f}")
                                candidates.append(full_metrics)
                                self._save_to_database(full_metrics)
                        
                        pass  # No handles to release - using get_indicator_data
                    
                    pass  # No handles to release
            
            if candidates:
                self._save_candidates(candidates)
                logger.info(f"Discovery complete. Found {len(candidates)} candidates.")
            else:
                logger.info("Discovery complete. No candidates found.")
                
        except Exception as e:
            logger.error(f"Error during discovery: {e}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            self.mt5_client.disconnect()
            self.close()
    
    def _save_to_database(self, metrics: Dict):
        """Save strategy metrics to SQLite database"""
        try:
            self.cursor.execute("""INSERT OR REPLACE INTO strategies (
                symbol, timeframe,
                trigger_name, trigger_params, confirmation_name, confirmation_params,
                total_trades, wins, losses, win_rate, edge_score, profit_factor,
                sharpe_ratio, expectancy_pips, max_drawdown_pips, total_pips,
                avg_win_pips, avg_loss_pips
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", (
                metrics["symbol"], metrics["timeframe"],
                metrics["trigger_name"], metrics["trigger_params"],
                metrics["confirmation_name"], metrics["confirmation_params"],
                metrics["total_trades"], metrics["wins"], metrics["losses"],
                metrics["win_rate"], metrics["edge_score"], metrics["profit_factor"],
                metrics["sharpe_ratio"], metrics["expectancy_pips"],
                metrics["max_drawdown_pips"], metrics["total_pips"],
                metrics["avg_win_pips"], metrics["avg_loss_pips"]
            ))
            self.conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
    
    def _save_candidates(self, candidates: List[Dict]):
        """Export passing candidates to JSON"""
        output_path = Path("database/candidates.json")
        atomic_write_json(output_path, candidates, indent=2, default=str)


def main():
    """Entry point"""
    import argparse
    parser = argparse.ArgumentParser(description="Discovery Engine")
    parser.add_argument("--config", default="config/strategies.json", help="Path to config JSON")
    parser.add_argument("--bars", type=int, default=1000, help="Number of bars to fetch")
    args = parser.parse_args()
    
    engine = DiscoveryEngine(args.config)
    engine.run_discovery(data_count=args.bars)


if __name__ == "__main__":
    main()
