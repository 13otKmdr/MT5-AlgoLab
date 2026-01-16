"""
Live Trading Runner (USDJPY)
Executes the USDJPY strategy with ACTUAL ORDERS on a connected MT5 terminal.
"""
import sys
import time
import json
import logging
from pathlib import Path

# Add directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "StrategyFactory"))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from live.execution_bridge import ExecutionBridge

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("live/live_trading.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class LiveTrader:
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.symbol = self.config['backtest']['symbol']
        self.timeframe = self.config['backtest']['timeframe']
        
        self.mt5_client = MT5Client()
        self.bridge = ExecutionBridge()
        self.strategy = self._init_strategy()
        
        logger.info(f"LIVE TRADER INITIALIZED: {self.symbol}")

    def _load_config(self, path):
        with open(path, 'r') as f:
            return json.load(f)

    def _init_strategy(self):
        s_conf = self.config['strategy']
        return TrixAroonEmaStrategy(
            trix_period=s_conf['trigger']['period'],
            aroon_period=s_conf['confirmation']['period'],
            atr_period=s_conf['exit']['period'],
            ema_period=s_conf['baseline']['period'],
            atr_multiplier=s_conf['exit']['multiplier'],
            max_hold_candles=s_conf['max_hold_candles']
        )

    def run(self):
        if not self.mt5_client.connect():
            return

        logger.info("Live Trading Loop Started. MONITOR YOUR TERMINAL.")
        
        try:
            while True:
                self._process_cycle()
                time.sleep(60)
        except KeyboardInterrupt:
            logger.info("Live trading stopped.")
        finally:
            self.mt5_client.disconnect()

    def _process_cycle(self):
        # 1. Get Data
        data = self.mt5_client.get_price_data(self.symbol, self.timeframe, count=500)
        if data is None: return

        # 2. Logic
        self.strategy.calculate_indicators(data)
        last_idx = len(data) - 2 # Last closed bar
        
        # 3. Check for Existing Positions (Actual MT5 Positions)
        import MetaTrader5 as mt5
        positions = mt5.positions_get(symbol=self.symbol)
        
        # 4. Entry
        if not positions:
            if self.strategy.get_entry_signal(last_idx):
                current_price = data['close'].iloc[-1]
                sl, tp = self.strategy.get_exit_levels(current_price, last_idx)
                
                logger.info(f"SIGNAL DETECTED: Opening LIVE Position on {self.symbol}")
                self.bridge.send_market_order(
                    symbol=self.symbol,
                    direction=1, # Fixed Buy for this prototype
                    volume=0.01,
                    sl=sl,
                    tp=tp,
                    comment="Trix Momentum Prototype"
                )
        else:
            # 5. Exit Management (Optional: Early Exit Indicator)
            # Currently relying on Hard SL/TP set in original order
            pass

if __name__ == "__main__":
    config_path = Path(__file__).parent.parent / "StrategyFactory/config/usdjpy_prototype.json"
    trader = LiveTrader(str(config_path))
    trader.run()
