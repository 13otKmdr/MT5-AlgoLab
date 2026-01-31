"""
Master Controller
Orchestrates multiple Phase 2 strategies under centralized Compliance and Risk control.
"""
import time
import logging
from typing import List, Dict
import MetaTrader5 as mt5

from live.compliance_manager import ComplianceManager
from live.execution_bridge import ExecutionBridge
from StrategyFactory.strategies.trix_aroon_ema import TrixAroonEmaStrategy

logger = logging.getLogger(__name__)

class MasterController:
    def __init__(self, strategies_configs: List[Dict]):
        self.bridge = ExecutionBridge()
        self.compliance = ComplianceManager(execution_bridge=self.bridge)
        self.strategies = []
        
        # Load Strategies
        for config in strategies_configs:
            strat = TrixAroonEmaStrategy(
                trix_period=config['trigger']['period'],
                aroon_period=config['confirmation']['period'],
                ema_period=config['baseline']['period'],
                atr_multiplier=config['exit']['multiplier']
            )
            self.strategies.append({
                "symbol": config['symbol'],
                "timeframe": config['timeframe'],
                "instance": strat
            })
            logger.info(f"Loaded Strategy: {config['symbol']} ({config['timeframe']})")

    def run_cycle(self):
        """Single polling cycle for all managed strategies"""
        if not self.compliance.check_safety():
            logger.error("Compliance Safety Check Failed. Cycle halted.")
            return

        for s in self.strategies:
            symbol = s['symbol']
            tf = s['timeframe']
            strat = s['instance']

            # 1. Fetch Data
            rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 500)
            if rates is None: continue
            
            # Convert to DataFrame
            import pandas as pd
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            
            # 2. Update Indicators
            strat.calculate_indicators(df)
            
            # 3. Check Signals (on closed bar [-2] or forming bar [-1]? NNFX usually closed)
            current_idx = len(df) - 1
            signal_idx = current_idx - 1 
            
            # Check for New Entry
            if strat.get_entry_signal(signal_idx):
                # Check Compliance Risk
                # Calculate SL pips (ATR based)
                atr_value = strat.atr[signal_idx]
                sl_dist = atr_value * strat.atr_multiplier
                
                # Dynamic Lot Size (Simplified for prototype)
                lot_size = 0.01 
                
                if self.compliance.validate_trade_risk(sl_dist, lot_size, symbol):
                    logger.info(f"Signal Confirmed on {symbol}!")
                    
                    # Calculate SL/TP Levels
                    entry_price = strat.close[current_idx]
                    sl = entry_price - sl_dist # Long assumed for signal check simplicity here
                    tp = entry_price + sl_dist # 1:1 TP1
                    
                    # Execute
                    # self.bridge.place_market_order(...) 
                    # Note: Need to pass Direction from strategy. Refactoring needed for accurate direction.
                    logger.warning(f"Simulated Execution: Buy {symbol} @ {entry_price} SL={sl} TP={tp}")
            
            # 4. Check Exits (SL/TP handled by Broker, but Runner Exit managed here)
            # Implementation pending full Position tracking in MasterController

    def start(self, interval_seconds: int = 60):
        """Continuous loop"""
        logger.info("Master Controller Started.")
        while True:
            try:
                self.run_cycle()
                time.sleep(interval_seconds)
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Error in Master Cycle: {e}")
                time.sleep(interval_seconds)

if __name__ == "__main__":
    # Example Config
    configs = [
        {"symbol": "USDJPY", "timeframe": "H1", "trigger":{"period":14}, "confirmation":{"period":14}, "baseline":{"period":200}, "exit":{"multiplier":2.0}}
    ]
    controller = MasterController(configs)
    controller.start()
