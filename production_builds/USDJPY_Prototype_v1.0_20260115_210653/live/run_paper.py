"""
Paper Trading Runner (USDJPY)
Executes the validated USDJPY strategy in a loop with live data
"""
import sys
import time
import json
import logging
import uuid
from pathlib import Path
from datetime import datetime

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "StrategyFactory"))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from live.state_manager import StateManager

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("live/paper_trading.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class PaperTrader:
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.symbol = self.config['backtest']['symbol']
        self.timeframe = self.config['backtest']['timeframe']
        
        # Initialize Components
        self.mt5 = MT5Client()
        self.state = StateManager()
        self.strategy = self._init_strategy()
        
        logger.info(f"Paper Trader Initialized for {self.symbol} ({self.timeframe})")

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

    def run(self, test_mode=False):
        """Main execution loop"""
        if not self.mt5.connect():
            logger.error("Could not connect to MT5. Exiting.")
            return

        logger.info(f"Starting Paper Trading Loop (Test Mode: {test_mode})...")
        
        try:
            while True:
                self._process_cycle()
                
                if test_mode:
                    logger.info("Test cycle complete. Exiting.")
                    break
                
                # Sleep for 1 minute
                time.sleep(60) 
        except KeyboardInterrupt:
            logger.info("Paper Trading Stopped by User")
        finally:
            self.mt5.disconnect()

    def _process_cycle(self):
        """Single processing cycle"""
        try:
            # 1. Fetch Data
            # Fetch enough for indicators (e.g. 500 bars)
            data = self.mt5.get_price_data(self.symbol, self.timeframe, count=500)
            if data is None or len(data) < 200:
                logger.warning("Insufficient data received")
                return

            current_price = data['close'].iloc[-1]
            current_time = data.index[-1]
            
            # 2. Update Strategy Indicators
            self.strategy.calculate_indicators(data)
            
            # 3. Manage Open Positions
            self._manage_positions(data, current_price, len(data)-1)
            
            # 4. Check New Entry (only on new candle? or every tick logic?)
            # For H1, we usually check on Close of previous candle.
            # Here we check the 'completed' candle (index -2) or current forming (-1)
            # Typically strategy is "Exit on Close", so we look at -1 for real-time Signal
            # But backtest used "get_entry_signal(i)" which checks "i".
            # To match backtest, we check index -1 (latest incomplete) or -2 (last closed).
            # Usually we trade on OPEN of new candle based on CLOSE of last.
            
            # Let's check signal on [-2] (last closed bar)
            # But ensure we haven't already traded this bar
            last_closed_idx = len(data) - 2
            
            if self.strategy.get_entry_signal(last_closed_idx):
                self._open_position_if_needed(current_price, last_closed_idx, current_time)
                
            # Log heartbeat
            logger.info(f"Heartbeat: {self.symbol} @ {current_price:.5f} | Positions: {len(self.state.get_open_positions())}")

        except Exception as e:
            logger.error(f"Error in process cycle: {e}", exc_info=True)

    def _manage_positions(self, data, current_price, current_idx):
        """Check exits for all open positions"""
        for pos in self.state.get_open_positions():
            ticket = pos['ticket']
            entry_idx = pos.get('entry_idx_sim', 0) # Simulated index
            entry_price = pos['entry_price']
            sl = pos['stop_loss']
            tp = pos['take_profit']
            
            # Check Exit Conditions
            # Using Strategy Logic
            # Note: Strategy check_exit requires indices relative to the data passed
            # We need to map position entry time to current data index
            # Simplified: We just check SL/TP/Signal here manually or map index
            
            exit_reason = None
            
            # 1. Hard SL/TP
            if current_price <= sl: exit_reason = "stop_loss"
            elif current_price >= tp: exit_reason = "take_profit"
            
            # 2. Max Hold (Time based)
            # 3. Indicator Exit (if applicable)
            
            if exit_reason:
                self._execute_close(ticket, current_price, exit_reason)

    def _open_position_if_needed(self, current_price, signal_idx, signal_time):
        """Open a new position if not already in one (simulated)"""
        # Simple Logic: Only 1 position at a time
        if len(self.state.get_open_positions()) > 0:
            return

        # Calculate SL/TP
        stop_loss, take_profit = self.strategy.get_exit_levels(current_price, signal_idx)
        
        ticket = str(uuid.uuid4())[:8]
        
        position = {
            "ticket": ticket,
            "symbol": self.symbol,
            "entry_time": str(signal_time),
            "entry_price": float(current_price),
            "stop_loss": float(stop_loss),
            "take_profit": float(take_profit),
            "status": "OPEN",
            "lots": 0.01,
            "entry_idx_sim": signal_idx # For simulation refs
        }
        
        self.state.add_position(position)
        logger.info(f"🔥 OPEN BUY: {self.symbol} @ {current_price} | SL: {stop_loss} | TP: {take_profit}")

    def _execute_close(self, ticket, price, reason):
        """Close position"""
        pos = next((p for p in self.state.get_open_positions() if p['ticket'] == ticket), None)
        if not pos: return
        
        entry = pos['entry_price']
        profit_pips = (price - entry) * 100 if "JPY" in self.symbol else (price - entry) * 10000
        profit_cash = profit_pips * pos['lots'] # Simplified cash
        
        exit_data = {
            "exit_time": datetime.now().isoformat(),
            "exit_price": float(price),
            "exit_reason": reason,
            "profit": profit_cash,
            "pips": profit_pips
        }
        
        self.state.close_position(ticket, exit_data)
        logger.info(f"🛑 CLOSE {reason.upper()}: {self.symbol} @ {price} | P/L: ${profit_cash:.2f}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Run a single cycle and exit")
    args = parser.parse_args()

    # Point to the USDJPY config
    config_path = Path(__file__).parent.parent / "StrategyFactory/config/usdjpy_prototype.json"
    trader = PaperTrader(str(config_path))
    trader.run(test_mode=args.test)
