"""
Discovery Engine Main Orchestrator
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
import sqlite3

from bridge.zmq_client import ZMQClient
from logic.validation import StrategyValidator
from logic.statistics import PerformanceCalculator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DiscoveryEngine:
    def __init__(self, config_path: str = "config/strategies.json"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.zmq_client = ZMQClient(
            host=self.config.get("mt5_host", "localhost"),
            port=self.config.get("mt5_port", 5555),
            timeout=self.config.get("timeout", 5000)
        )
        self.validator = StrategyValidator(
            lookforward_candles=self.config.get("lookforward_candles", 10),
            min_samples=self.config.get("min_samples", 30)
        )
        self.calculator = PerformanceCalculator(
            min_win_rate=self.config.get("min_win_rate", 0.50),
            min_edge_score=self.config.get("min_edge_score", 1.0)
        )
        self.db_path = Path("database/results.sqlite")
        self._init_database()
    
    def _load_config(self) -> Dict:
        if not self.config_path.exists():
            return {}
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def _init_database(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""CREATE TABLE IF NOT EXISTS strategies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trigger_name TEXT, trigger_params TEXT,
            confirmation_name TEXT, confirmation_params TEXT,
            total_trades INTEGER, wins INTEGER, losses INTEGER,
            win_rate REAL, edge_score REAL, profit_factor REAL,
            sharpe_ratio REAL, expectancy_pips REAL,
            max_drawdown_pips REAL, total_pips REAL,
            avg_win_pips REAL, avg_loss_pips REAL,
            tested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(trigger_name, trigger_params, confirmation_name, confirmation_params)
        )""")
        conn.commit()
        conn.close()
    
    def run_discovery(self, symbol=None, timeframe="H1", data_count=1000):
        logger.info("Starting Discovery Engine...")
        if not self.zmq_client.connect():
            logger.error("Failed to connect to MT5")
            return
        try:
            price_buffer = self.zmq_client.get_price_buffer(
                symbol=symbol, timeframe=timeframe, price_type="CLOSE", count=data_count
            )
            if not price_buffer:
                return
            triggers = self.config.get("triggers", [])
            confirmations = self.config.get("confirmations", [])
            candidates = []
            total = len(triggers) * len(confirmations)
            current = 0
            for trigger in triggers:
                for confirmation in confirmations:
                    current += 1
                    logger.info(f"[{current}/{total}] {trigger['name']} + {confirmation['name']}")
                    result = self._test_combination(trigger, confirmation, price_buffer)
                    if result and self.calculator.passes_filter(result):
                        candidates.append(result)
                        self._save_to_database(result)
            if candidates:
                ranked = self.calculator.rank_strategies(candidates)
                self._save_candidates(ranked)
        finally:
            self.zmq_client.disconnect()
    
    def _test_combination(self, trigger, confirmation, price_buffer):
        try:
            trigger_buffer = self.zmq_client.get_buffer(
                indicator_name=trigger["name"],
                parameters=trigger.get("parameters", []),
                buffer_index=trigger.get("buffer_index", 0),
                count=len(price_buffer)
            )
            if not trigger_buffer:
                return None
            confirmation_buffer = self.zmq_client.get_buffer(
                indicator_name=confirmation["name"],
                parameters=confirmation.get("parameters", []),
                buffer_index=confirmation.get("buffer_index", 0),
                count=len(price_buffer)
            )
            if not confirmation_buffer:
                return None
            stats = self.validator.test_strategy_combination(
                trigger_buffer, confirmation_buffer, price_buffer,
                trigger_config=trigger.get("config", {}),
                confirmation_config=confirmation.get("config", {})
            )
            if not stats:
                return None
            metrics = self.calculator.calculate_all_metrics(stats)
            metrics["trigger_name"] = trigger["name"]
            metrics["trigger_params"] = json.dumps(trigger.get("parameters", []))
            metrics["confirmation_name"] = confirmation["name"]
            metrics["confirmation_params"] = json.dumps(confirmation.get("parameters", []))
            return metrics
        except Exception as e:
            logger.error(f"Error: {e}")
            return None
    
    def _save_to_database(self, metrics):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("""INSERT OR REPLACE INTO strategies (
                trigger_name, trigger_params, confirmation_name, confirmation_params,
                total_trades, wins, losses, win_rate, edge_score, profit_factor,
                sharpe_ratio, expectancy_pips, max_drawdown_pips, total_pips,
                avg_win_pips, avg_loss_pips
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", (
                metrics["trigger_name"], metrics["trigger_params"],
                metrics["confirmation_name"], metrics["confirmation_params"],
                metrics["total_trades"], metrics["wins"], metrics["losses"],
                metrics["win_rate"], metrics["edge_score"], metrics["profit_factor"],
                metrics["sharpe_ratio"], metrics["expectancy_pips"],
                metrics["max_drawdown_pips"], metrics["total_pips"],
                metrics["avg_win_pips"], metrics["avg_loss_pips"]
            ))
            conn.commit()
        finally:
            conn.close()
    
    def _save_candidates(self, candidates):
        output_path = Path("database/candidates.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(candidates, f, indent=2, default=str)

def main():
    engine = DiscoveryEngine("config/strategies.json")
    engine.run_discovery()

if __name__ == "__main__":
    main()
