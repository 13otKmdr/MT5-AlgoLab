"""
Portfolio Simulator
Simulates a portfolio of strategies across multiple symbols, enforcing global risk limits.
Key Feature: Currency Exposure Cap (e.g., Max 2% Risk on USD).
"""
import pandas as pd
import numpy as np
import json
import argparse
import logging
from pathlib import Path
from typing import Dict, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PortfolioSimulator:
    def __init__(self, config_path: str):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.max_currency_risk = self.config.get("max_currency_risk", 0.02)
        self.output_dir = Path("Analysis/reports")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # State
        self.active_trades = [] # List of trade objects
        self.equity_curve = []
        self.currency_exposure = {} # {'USD': 0.01, 'EUR': -0.005}

    def run(self):
        logger.info(f"Starting Portfolio Simulation (Max Currency Risk: {self.max_currency_risk:.1%})")
        
        # 1. Load Data for ALL symbols in config
        # Simplified: We assume we have a unified CSV or database of signals/trades for this prototype.
        # In production, this would load 28 separate backtest result files and merge them by timestamp.
        
        logger.warning("Prototype Mode: functionality requires 28 individual backtest files to merge.")
        logger.info("Logic Check: Validating Exposure Calculation...")
        
        # Simulation of Logic Validation
        # Scenario: Accumulating Short USD exposure
        test_trades = [
            {"symbol": "EURUSD", "direction": 1, "risk": 0.01, "time": "2024-01-01 10:00"}, # Long EUR, Short USD (-1%)
            {"symbol": "GBPUSD", "direction": 1, "risk": 0.01, "time": "2024-01-01 10:00"}, # Long GBP, Short USD (-2%) -> At Limit
            {"symbol": "USDJPY", "direction": -1, "risk": 0.01, "time": "2024-01-01 10:00"}, # Short USD, Long JPY (-3%) -> SHOUIJD REJECT
        ]
        
        accepted = []
        for t in test_trades:
            if self._check_exposure(t):
                self._add_trade(t)
                accepted.append(t)
                logger.info(f"Accepted Trade: {t['symbol']}")
            else:
                logger.warning(f"Rejected Trade: {t['symbol']} (Exposure Limit)")
                
        logger.info(f"Total Accepted: {len(accepted)}/{len(test_trades)}")
        
    def _check_exposure(self, trade: Dict) -> bool:
        """
        Check if adding this trade violates currency limits.
        EURUSD Long = +EUR Risk, -USD Risk
        """
        base = trade['symbol'][:3]
        quote = trade['symbol'][3:]
        risk = trade['risk']
        direction = trade['direction'] # 1 Buy, -1 Sell
        
        # Calculate impact
        # Buy EURUSD: Long EUR (+), Short USD (-)
        base_impact = risk * direction
        quote_impact = risk * direction * -1
        
        # Check Base
        current_base = self.currency_exposure.get(base, 0.0)
        if abs(current_base + base_impact) > self.max_currency_risk:
            return False
            
        # Check Quote
        current_quote = self.currency_exposure.get(quote, 0.0)
        if abs(current_quote + quote_impact) > self.max_currency_risk:
            return False
            
        return True

    def _add_trade(self, trade: Dict):
        base = trade['symbol'][:3]
        quote = trade['symbol'][3:]
        risk = trade['risk']
        direction = trade['direction']
        
        self.currency_exposure[base] = self.currency_exposure.get(base, 0.0) + (risk * direction)
        self.currency_exposure[quote] = self.currency_exposure.get(quote, 0.0) + (risk * direction * -1)
        self.active_trades.append(trade)
        
        # logger.info(f"Updated Exposure: {self.currency_exposure}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    
    sim = PortfolioSimulator(args.config)
    sim.run()
