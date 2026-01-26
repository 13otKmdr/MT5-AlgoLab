"""
Production Bot Entry Point
"""
import time
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime
import pandas as pd

# Local imports
from lib.mt5_client import MT5Client
from lib.strategy import DynamicNNFXStrategy

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ProductionBot:
    def __init__(self, config_path: str, dry_run: bool = False):
        self.config_path = Path(config_path)
        self.dry_run = dry_run
        self.strategies = []
        self.client = None
        self.active_strategies = {} # symbol -> strategy_instance
        
    def load_config(self):
        with open(self.config_path, 'r') as f:
            data = json.load(f)
            self.strategies = data['strategies']
        logger.info(f"Loaded {len(self.strategies)} strategies from config")
        
    def connect(self):
        self.client = MT5Client()
        if not self.client.connect():
            logger.error("Failed to connect to MT5")
            return False
        return True
        
    def initialize_strategies(self):
        for s_config in self.strategies:
            symbol = s_config['symbol']
            try:
                # Assuming 1 strategy per symbol for now
                strategy = DynamicNNFXStrategy(s_config)
                self.active_strategies[symbol] = strategy
                logger.info(f"Initialized strategy for {symbol}: {strategy.get_strategy_info()['name']}")
                
                # Check symbol in MT5
                # self.client.check_symbol(symbol) ... (Use client methods)
                
            except Exception as e:
                logger.error(f"Failed to init strategy for {symbol}: {e}")
                
    def run_loop(self):
        logger.info(f"Starting Bot Loop (Dry Run: {self.dry_run})... Press Ctrl+C to stop.")
        
        try:
            while True:
                # 1. Get List of Symbols
                symbols = list(self.active_strategies.keys())
                
                # 2. Iterate
                for symbol in symbols:
                    strategy = self.active_strategies[symbol]
                    tf = strategy.config['timeframe'] # e.g. "H1"
                    
                    # Get Data
                    # We need enough bars for indicators (e.g. 200-500)
                    bars = 500 
                    data = self.client.get_price_data(symbol, tf, bars)
                    
                    if data is None:
                        logger.warning(f"No data for {symbol}")
                        continue
                        
                    # Calculate Indicators
                    strategy.calculate_indicators(data)
                    
                    # Check Logic (Last closed candle = index -2? or -1?)
                    # Realtime: Index -1 is the just-completed candle. Index 0 is building?
                    # DataFrame from get_price_data usually has latest CLOSED candles? 
                    # Wrapper usually returns open/high/low/close of *completed* bars?
                    # Depending on get_historical_rates implementation.
                    # Standard MT5 copy_rates_from returns past bars. 
                    # Usually last row is valid closed candle if we ask for it correctly.
                    
                    idx = len(data) - 1
                    
                    # Check Entry
                    signal = strategy.get_entry_signal(idx)
                    
                    if signal:
                        logger.info(f"SIGNAL DETECTED: {symbol} - BUY/SELL Logic needed in Strategy")
                        # get_entry_signal returns boolean. Direction is internal? 
                        # DynamicStrategy uses get_entry_signal -> True.
                        # We need to know Direction.
                        
                        # Inspect C1/Trigger
                        # Re-calculate to be sure? Strategy object holds state.
                        # Dirty hack: Check data buffer
                        c1_val = strategy.c1_data[idx]
                        
                        direction = 0
                        if c1_val == 1: direction = 1
                        if c1_val == -1: direction = -1
                        
                        if direction != 0:
                            entry_price = data['close'].iloc[idx]
                            sl, tp = strategy.get_exit_levels(entry_price, idx)
                            
                            logger.info(f"  >>> TRADE: {symbol} Dir: {direction} @ {entry_price} SL: {sl:.5f} TP: {tp:.5f}")
                            
                            if not self.dry_run:
                                # Execute Order
                                # self.client.open_order(...)
                                pass
                                
                # Sleep
                time.sleep(10) # Simple loop
                
        except KeyboardInterrupt:
            logger.info("Stopping Bot...")
        finally:
            if self.client:
                self.client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/strategies.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    
    bot = ProductionBot(args.config, args.dry_run)
    bot.load_config()
    if bot.connect():
        bot.initialize_strategies()
        bot.run_loop()

