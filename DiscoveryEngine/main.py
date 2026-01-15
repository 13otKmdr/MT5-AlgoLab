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
        cursor.execute("DROP TABLE IF EXISTS strategies")
        cursor.execute("""CREATE TABLE IF NOT EXISTS strategies (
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
        conn.commit()
        conn.close()
    
    def run_discovery(self, data_count: int = 1000):
        """Run discovery process using MT5 price data"""
        logger.info("Starting Discovery Engine (MT5 Official Package)...")
        
        if not self.mt5_client.connect():
            logger.error("Failed to connect to MT5")
            return
        
        symbols = self.config.get("symbols", ["EURUSD"])
        timeframe = self.config.get("timeframe", "H1")
        
        try:
            for symbol in symbols:
                logger.info(f"Processing Symbol: {symbol} ({timeframe})")
                
                # Get price data using official MT5 package
                price_data = self.mt5_client.get_price_data(
                    symbol=symbol,
                    timeframe=timeframe,
                    count=data_count
                )
                
                if price_data is None or len(price_data) == 0:
                    logger.warning(f"No price data for {symbol}, skipping...")
                    continue
                
                close_prices = price_data['close'].values
                logger.info(f"Retrieved {len(close_prices)} bars for {symbol}")
                
                # NOTE: Custom indicator buffers require a separate native-socket EA
                # For now, Discovery Engine works with price data only
                # Future: Add native socket EA for iCustom indicator buffers
                
        finally:
            self.mt5_client.disconnect()
            logger.info("Discovery Engine complete")
    
    def _save_to_database(self, metrics: Dict):
        """Save strategy metrics to SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("""INSERT OR REPLACE INTO strategies (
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
            conn.commit()
        finally:
            conn.close()
    
    def _save_candidates(self, candidates: List[Dict]):
        """Export passing candidates to JSON"""
        output_path = Path("database/candidates.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(candidates, f, indent=2, default=str)


def main():
    """Entry point"""
    engine = DiscoveryEngine("config/strategies.json")
    engine.run_discovery()


if __name__ == "__main__":
    main()
