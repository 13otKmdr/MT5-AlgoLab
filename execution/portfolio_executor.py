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
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "DiscoveryEngine"))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.risk.exposure_manager import ExposureManager

# Configure logging
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

logger = logging.getLogger("PortfolioExecutor")

class PortfolioExecutor:
    def __init__(self, config_path: str, live_mode: bool = False):
        self.config = self._load_config(config_path)
        self.live_mode = live_mode
        self.strategies: Dict[str, DynamicNNFXStrategy] = {}
        self.exposure_manager = ExposureManager(max_risk_per_currency=0.02)
        self.mt5_client = MT5Client()
        self.symbols = []
        
        self._init_strategies()
        
    def _load_config(self, path: str) -> dict:
        with open(path, 'r') as f:
            return json.load(f)
            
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

    def _calculate_lot_size(self, symbol: str, sl_pips: float, risk_percent: float = 0.02) -> float:
        """Calculate dynamic lot size based on equity and SL distance"""
        try:
            account_info = self.mt5_client.get_account_info()
            if not account_info:
                logger.error("Could not get account info for lot sizing")
                return 0.01

            equity = account_info.get('equity', 0.0)
            if equity <= 0:
                return 0.01

            symbol_info = mt5.symbol_info(symbol)
            if not symbol_info:
                return 0.01

            # Data from symbol
            tick_value = symbol_info.trade_tick_value
            tick_size = symbol_info.trade_tick_size
            min_vol = symbol_info.volume_min
            step_vol = symbol_info.volume_step
            point = symbol_info.point

            if tick_value <= 0 or tick_size <= 0:
                logger.warning(f"Invalid tick data for {symbol}. TV: {tick_value}, TS: {tick_size}")
                return min_vol

            # Risk calculation
            risk_amount = equity * risk_percent

            # SL Distance calculation
            # 1 pip = 10 points usually.
            sl_dist = sl_pips * point * 10

            sl_ticks = sl_dist / tick_size
            loss_per_lot = sl_ticks * tick_value

            if loss_per_lot <= 0:
                return min_vol

            lots = risk_amount / loss_per_lot

            # Round to step
            if step_vol > 0:
                steps = round(lots / step_vol)
                lots = steps * step_vol

            # Bounds check
            if lots < min_vol:
                logger.warning(f"Calculated lot {lots} < min {min_vol}. Using min.")
                return min_vol

            # Max volume check (optional but good practice)
            if symbol_info.volume_max and lots > symbol_info.volume_max:
                lots = symbol_info.volume_max

            return float(f"{lots:.2f}")

        except Exception as e:
            logger.error(f"Error calculating lot size: {e}")
            return 0.01
        
    def execute_trade(self, symbol: str, direction: int, sl_pips: float = 50.0):
        """Execute trade in MT5"""
        if not self.live_mode:
            logger.info(f"[PAPER] Would execute {symbol} {'BUY' if direction==1 else 'SELL'}")
            self.exposure_manager.register_trade(symbol, 0.01) # Register paper trade risk
            return True

        # Calculate lot size
        lot = self._calculate_lot_size(symbol, sl_pips, risk_percent=0.02)
        
        symbol_info = mt5.symbol_info(symbol)
        if not symbol_info:
            logger.error(f"Symbol info not found for {symbol}")
            return False

        price = mt5.symbol_info_tick(symbol).ask if direction == 1 else mt5.symbol_info_tick(symbol).bid
        point = symbol_info.point
        
        # SL/TP Calculation
        # Assuming SL pips passed from strategy (ATR based)
        sl_dist = sl_pips * point * 10 # 1 pip = 10 points
        sl = price - sl_dist if direction == 1 else price + sl_dist
        tp = price + sl_dist # 1:1 RR for now, or use strategy params
        
        # Determine filling mode
        filling_type = mt5.ORDER_FILLING_FOK # Default
        
        # Check supported filling modes
        if symbol_info.filling_mode == 0:
            filling_type = mt5.ORDER_FILLING_FOK
        elif (symbol_info.filling_mode & 2) != 0: # Check bit 2 (IOC)
            filling_type = mt5.ORDER_FILLING_IOC
        elif (symbol_info.filling_mode & 1) != 0: # Check bit 1 (FOK)
            filling_type = mt5.ORDER_FILLING_FOK
            
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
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
        """Sync open positions to exposure manager"""
        if not self.mt5_client.is_connected: return
        
        positions = mt5.positions_get()
        pos_list = []
        if positions:
            for p in positions:
                pos_list.append(p._asdict())
        
        self.exposure_manager.sync_from_mt5(pos_list)

    def run_cycle(self):
        """Run one execution cycle logic"""
        logger.info("Starting execution cycle...")
        
        # 1. Sync Exposure
        self.sync_positions()
        
        # 2. Iterate Strategies
        for symbol in self.symbols:
            # Enforce One Position Per Pair Rule
            positions = mt5.positions_get(symbol=symbol)
            if positions and len(positions) > 0:
                continue
                
            strategy = self.strategies[symbol]
            
            # Fetch Data
            # increased count for indicator warmup
            df = self.mt5_client.get_price_data(symbol, timeframe="H1", count=500) 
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
                    # Get ATR for SL
                    atr_val = strategy.atr[len(df)-2]
                    sl_pips = (atr_val * strategy.atr_mult) / mt5.symbol_info(symbol).point / 10
                    
                    self.execute_trade(symbol, signal, sl_pips)
                else:
                    logger.info(f"Signal ignored due to risk limits: {symbol}")
            
    def run(self):
        """Main Loop"""
        if not self.connect():
            return
            
        if self.live_mode:
            info = mt5.terminal_info()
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
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / "portfolio_executor.log"),
            logging.StreamHandler()
        ]
    )

    parser = argparse.ArgumentParser(description="Multi-Strategy Portfolio Executor")
    parser.add_argument("--config", required=True, help="Path to portfolio config JSON")
    parser.add_argument("--live", action="store_true", help="Enable live trading (sends orders)")
    args = parser.parse_args()
    
    executor = PortfolioExecutor(args.config, args.live)
    executor.run()
