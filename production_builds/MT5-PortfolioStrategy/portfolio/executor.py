"""
23-Pair Multi-Strategy Portfolio Executor
Orchestrates finding signals and executing trades for the full portfolio
with 2% currency exposure limits.
"""
import sys
import json
import time
import logging
import argparse
from pathlib import Path
from typing import Dict, List
import pandas as pd
import MetaTrader5 as mt5

# Add project root to path

from portfolio.bridge.mt5_client import MT5Client
from portfolio.strategies.dynamic_strategy import DynamicNNFXStrategy
from portfolio.risk.exposure_manager import ExposureManager

# Configure logging
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / "portfolio_executor.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("PortfolioExecutor")

class PortfolioExecutor:
    def __init__(self, config_path: str, live_mode: bool = False):
        self.config = self._load_config(config_path)
        self.live_mode = live_mode
        self.strategies: Dict[str, DynamicNNFXStrategy] = {}
        self.exposure_manager = ExposureManager(max_risk_per_currency=0.02)
        self.mt5_client = MT5Client()
        self.symbols = []  # Base symbols (e.g., EURUSD)
        self.symbol_suffix = self.config.get('symbol_suffix', '')  # e.g., ".sim" for FTMO
        
        self._init_strategies()
        
    def _load_config(self, path: str) -> dict:
        with open(path, 'r') as f:
            return json.load(f)
    
    def get_broker_symbol(self, base_symbol: str) -> str:
        """Convert base symbol to broker-specific symbol (e.g., EURUSD -> EURUSD.sim)"""
        return f"{base_symbol}{self.symbol_suffix}"
    
    def get_base_symbol(self, broker_symbol: str) -> str:
        """Convert broker symbol back to base symbol (e.g., EURUSD.sim -> EURUSD)"""
        if self.symbol_suffix and broker_symbol.endswith(self.symbol_suffix):
            return broker_symbol[:-len(self.symbol_suffix)]
        return broker_symbol
            
    def _init_strategies(self):
        """Initialize strategy instances from config"""
        logger.info(f"Initializing {len(self.config['strategies'])} strategies...")
        for strat_cfg in self.config['strategies']:
            symbol = strat_cfg['symbol']
            self.strategies[symbol] = DynamicNNFXStrategy(strat_cfg)
            self.symbols.append(symbol)
            logger.info(f"Loaded {symbol}: {strat_cfg['trigger']['name']} + {strat_cfg['confirmation']['name']}")
            
    def connect(self) -> bool:
        """Connect to MT5"""
        if self.mt5_client.connect():
            logger.info(f"Connected to MT5. Account: {self.mt5_client.get_account_info().get('login')}")
            return True
        return False
        
    def execute_trade(self, symbol: str, direction: int, sl_pips: float = 50.0):
        """Execute trade in MT5"""
        if not self.live_mode:
            logger.info(f"[PAPER] Would execute {symbol} {'BUY' if direction==1 else 'SELL'}")
            self.exposure_manager.register_trade(symbol, 0.01) # Register paper trade risk
            return True

        # Calculate lot size (Simplified for now - 0.01 lots)
        # TODO: Implement dynamic lot sizing based on account balance and SL
        raw_lot = 0.01 
        
        # Normalize volume
        broker_symbol = self.get_broker_symbol(symbol)
        symbol_info = mt5.symbol_info(broker_symbol)
        if not symbol_info:
            logger.error(f"Symbol info not found for {broker_symbol}")
            return False
            
        step = symbol_info.volume_step
        min_vol = symbol_info.volume_min
        
        # Round to nearest step
        import math
        lot = round(raw_lot / step) * step
        # Ensure it meets min requirements and generic rounding
        lot = max(min_vol, lot)
        lot = round(lot, 2) # Safety round for float precision 
        
        tick = mt5.symbol_info_tick(broker_symbol)
        if tick is None:
            logger.error(f"symbol_info_tick() failed for {broker_symbol}, aborting trade")
            return False
        price = tick.ask if direction == 1 else tick.bid
        point = symbol_info.point
        
        # SL/TP Calculation
        # Assuming SL pips passed from strategy (ATR based)
        sl_dist = sl_pips * point * 10 # 1 pip = 10 points
        sl = price - sl_dist if direction == 1 else price + sl_dist
        tp = price + sl_dist # 1:1 RR for now, or use strategy params
        
        # Determine filling mode
        filling_type = mt5.ORDER_FILLING_FOK # Default
        
        # Check supported filling modes
        # SYMBOL_FILLING_FOK = 1
        # SYMBOL_FILLING_IOC = 2
        
        if symbol_info.filling_mode == 0:
            # If 0, typically defaults to ORDER_FILLING_RETURN or FOK depending on broker
            # Some brokers behave better with FOK (0) if mode is 0
            filling_type = mt5.ORDER_FILLING_FOK
        elif (symbol_info.filling_mode & 2) != 0: # Check bit 2 (IOC)
            filling_type = mt5.ORDER_FILLING_IOC
        elif (symbol_info.filling_mode & 1) != 0: # Check bit 1 (FOK)
            filling_type = mt5.ORDER_FILLING_FOK
            
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": broker_symbol,
            "volume": lot,
            "type": mt5.ORDER_TYPE_BUY if direction == 1 else mt5.ORDER_TYPE_SELL,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 232323,
            "comment": "Antigravity Portfolio",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling_type,
        }
        
        result = mt5.order_send(request)
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result.comment}")
            return False
            
        logger.info(f"Trade executed: {symbol} #{result.order}")
        self.exposure_manager.register_trade(symbol, 0.01)
        return True

    def sync_positions(self):
        """Sync open positions to exposure manager (Fail-Safe)"""
        if not self.mt5_client.is_connected: 
            logger.warning("sync_positions: MT5 client not connected, skipping")
            return
        
        positions = mt5.positions_get()
        if positions is None:
            # API call failed - keep existing exposure state
            logger.warning("positions_get() failed during sync, keeping existing exposure state")
            return
            
        pos_list = []
        for p in positions:
            pos_dict = p._asdict()
            # Convert broker symbol to base symbol for internal tracking
            pos_dict['symbol'] = self.get_base_symbol(pos_dict['symbol'])
            pos_list.append(pos_dict)
        
        self.exposure_manager.sync_from_mt5(pos_list)

    def run_cycle(self):
        """Run one execution cycle logic"""
        logger.info("Starting execution cycle...")
        
        # 1. Sync Exposure
        self.sync_positions()
        
        # 2. Iterate Strategies
        for symbol in self.symbols:
            # Enforce One Position Per Pair Rule (Fail-Safe)
            broker_symbol = self.get_broker_symbol(symbol)
            positions = mt5.positions_get(symbol=broker_symbol)
            
            if positions is None:
                # positions_get() failed - skip to prevent duplicate trades
                logger.warning(f"positions_get() failed for {broker_symbol}, skipping to prevent duplicates")
                continue
            if len(positions) > 0:
                logger.debug(f"Position already open for {symbol}, skipping")
                continue
                
            strategy = self.strategies[symbol]
            
            # Fetch Data
            # increased count for indicator warmup
            df = self.mt5_client.get_price_data(broker_symbol, timeframe="H1", count=500) 
            if df is None:
                logger.warning(f"No data for {symbol}")
                continue
                
            # Calculate Indicators
            strategy.calculate_indicators(df)
            
            # Check Signal (at last closed candle = -2 index in 0-based indexing if including current open)
            # Actually get_price_data returns history. -1 is the last bar.
            # Usually we trade on Close of bar. So we look at -1 (completed bar) or -2?
            # get_price_data usually ends with the latest available bar. 
            # If start_pos=0, it includes incomplete current bar?
            # MT5 copy_rates_from_pos(0, ...) gets from current time back.
            # So df.iloc[-1] is current open bar. df.iloc[-2] is last closed bar.
            signal = strategy.get_signal(len(df) - 2)
            
            if signal != 0:
                direction_str = "BUY" if signal == 1 else "SELL"
                logger.info(f"SIGNAL detected for {symbol}: {direction_str}")
                
                # Check Risk
                if self.exposure_manager.check_trade_allowed(symbol, risk_percent=0.01):
                    # Execute
                    # Get ATR for SL (with validation)
                    atr_val = strategy.atr[len(df)-2]
                    sym_info = mt5.symbol_info(broker_symbol)
                    if sym_info is None:
                        logger.error(f"symbol_info() failed for {broker_symbol}, cannot calculate SL")
                        continue
                    sl_pips = (atr_val * strategy.atr_mult) / sym_info.point / 10
                    
                    self.execute_trade(symbol, signal, sl_pips)
                else:
                    logger.info(f"Signal ignored due to risk limits: {symbol}")
            
    def run(self):
        """Main Loop"""
        if not self.connect():
            return
            
        if self.live_mode:
            info = mt5.terminal_info()
            if info is None:
                logger.critical("🛑 CRITICAL: Cannot retrieve MT5 terminal info. Exiting.")
                return
            if not info.trade_allowed:
                logger.critical("🛑 CRITICAL: 'Algo Trading' is DISABLED in MT5 Terminal!")
                logger.critical("   Please click the 'Algo Trading' button in MT5 toolbar (Green Play Button).")
                logger.critical("   Exiting execution to prevent trade failures.")
                return

        try:
            while True:
                self.run_cycle()
                
                # Sleep for 1 minute (or align to candle close)
                logger.info("Cycle complete. Sleeping 60s...")
                time.sleep(60)
                
        except KeyboardInterrupt:
            logger.info("Stopping executor...")
        finally:
            self.mt5_client.disconnect()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-Strategy Portfolio Executor")
    parser.add_argument("--config", required=True, help="Path to portfolio config JSON")
    parser.add_argument("--live", action="store_true", help="Enable live trading (sends orders)")
    args = parser.parse_args()
    
    executor = PortfolioExecutor(args.config, args.live)
    executor.run()
