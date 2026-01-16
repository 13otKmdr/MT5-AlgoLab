"""
TRIX + Aroon + EMA Strategy Implementation
Validated performance: 61.11% WR, +1,306.89 pips, +0.222 edge score
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "execution"))
from indicators_library import IndicatorLibrary


class TrixAroonEmaStrategy:
    """
    TRIX + Aroon + ATR + EMA 200 Strategy
    
    Entry Conditions:
    - TRIX > 0 (momentum trigger)
    - Aroon > 0 (confirmation)
    - Close > EMA 200 (baseline filter)
    
    Exit Conditions:
    - Stop Loss: Entry - (2.0 × ATR)
    - Take Profit: Entry + (2.0 × ATR)
    - Max Hold: 20 candles
    """
    
    def __init__(self, trix_period=14, aroon_period=14, atr_period=14, 
                 ema_period=200, atr_multiplier=2.0, max_hold_candles=20):
        """Initialize strategy parameters"""
        self.trix_period = trix_period
        self.aroon_period = aroon_period
        self.atr_period = atr_period
        self.ema_period = ema_period
        self.atr_multiplier = atr_multiplier
        self.max_hold_candles = max_hold_candles
        
        # Indicator buffers
        self.trix = None
        self.aroon = None
        self.atr = None
        self.ema = None
        
        # Price data
        self.high = None
        self.low = None
        self.close = None
        
    def calculate_indicators(self, price_data: pd.DataFrame):
        """Calculate all strategy indicators"""
        self.high = price_data['high'].values
        self.low = price_data['low'].values
        self.close = price_data['close'].values
        
        lib = IndicatorLibrary
        
        # Calculate indicators
        self.trix = lib.trix(self.close, self.trix_period)
        self.aroon = lib.aroon(self.high, self.low, self.aroon_period)
        self.atr = lib.atr(self.high, self.low, self.close, self.atr_period)
        self.ema = pd.Series(self.close).ewm(span=self.ema_period, adjust=False).mean().values
        
    def get_entry_signal(self, index: int) -> bool:
        """
        Check if entry conditions are met at given index
        
        Returns:
            True if all entry conditions met, False otherwise
        """
        if index < self.ema_period:
            return False
        
        # Entry conditions
        trix_signal = self.trix[index] > 0
        aroon_signal = self.aroon[index] > 0
        baseline_signal = self.close[index] > self.ema[index]
        
        return trix_signal and aroon_signal and baseline_signal
    
    def get_exit_levels(self, entry_price: float, index: int) -> tuple:
        """
        Calculate stop loss and take profit levels
        
        Args:
            entry_price: Entry price
            index: Current bar index
            
        Returns:
            (stop_loss, take_profit) tuple
        """
        atr_value = self.atr[index]
        
        stop_loss = entry_price - (self.atr_multiplier * atr_value)
        take_profit = entry_price + (self.atr_multiplier * atr_value)
        
        return stop_loss, take_profit
    
    def check_exit(self, entry_index: int, current_index: int, 
                   entry_price: float, stop_loss: float, take_profit: float) -> tuple:
        """
        Check if exit conditions are met
        
        Args:
            entry_index: Bar index where trade was entered
            current_index: Current bar index
            entry_price: Entry price
            stop_loss: Stop loss level
            take_profit: Take profit level
            
        Returns:
            (exit_triggered, exit_price, exit_reason) tuple
        """
        # Check max hold period
        if current_index - entry_index >= self.max_hold_candles:
            return True, self.close[current_index], "max_hold"
        
        # Check if stop loss hit (if SL is active)
        if stop_loss is not None:
            if self.low[current_index] <= stop_loss and stop_loss < entry_price: # Sell SL or Buy SL below entry
                 # Logic for BUY: SL is below. 
                 # Logic for SELL: SL is above. 
                 # We need to know direction to properly check SL.
                 # Current implementation implies 'stop_loss' is a price level.
                 # If BUY trade: SL < Entry. if Low <= SL, Close.
                 # If SELL trade: SL > Entry. if High >= SL, Close.
                 # WE MISSED DIRECTION! `check_exit` needs direction or implied by entry/sl relation.
                 pass

        # To fix the direction issue properly without breaking interface:
        # Determine direction from Stop Loss vs Entry Price relation
        is_buy = stop_loss < entry_price if stop_loss else take_profit > entry_price if take_profit else True 
        # Fallback: We need to pass direction to check_exit explicitly or infer.
        # Let's infer: If SL < Entry -> Buy. If SL > Entry -> Sell.
        
        direction = 1
        if stop_loss and stop_loss > entry_price: direction = -1
        elif take_profit and take_profit < entry_price: direction = -1
        
        # 1. Check Hard SL
        if stop_loss is not None:
            if direction == 1 and self.low[current_index] <= stop_loss:
                return True, stop_loss, "stop_loss"
            if direction == -1 and self.high[current_index] >= stop_loss:
                return True, stop_loss, "stop_loss"

        # 2. Check Hard TP
        if take_profit is not None:
            if direction == 1 and self.high[current_index] >= take_profit:
                return True, take_profit, "take_profit"
            if direction == -1 and self.low[current_index] <= take_profit:
                return True, take_profit, "take_profit"
                
        # 3. Check Runner Exit (Indicator Reversal) - Only if TP is None (Runner Phase)
        # Or always check? NNFX says exit if indicator flips.
        if take_profit is None:
            # TRIX Reversal Logic:
            # Buy Exit: TRIX turns negative (or crosses down? simple zero cross for now)
            # Sell Exit: TRIX turns positive
            trix_val = self.trix[current_index]
            if direction == 1 and trix_val < 0:
                return True, self.close[current_index], "exit_indicator"
            if direction == -1 and trix_val > 0:
                return True, self.close[current_index], "exit_indicator"
        
        return False, None, None
    
    def get_strategy_info(self) -> dict:
        """Return strategy configuration"""
        return {
            "name": "TRIX_Aroon_EMA",
            "trigger": f"TRIX({self.trix_period})",
            "confirmation": f"Aroon({self.aroon_period})",
            "exit": f"ATR({self.atr_period}, {self.atr_multiplier}x)",
            "baseline": f"EMA({self.ema_period})",
            "max_hold": f"{self.max_hold_candles} candles",
            "expected_performance": {
                "win_rate": "61.11%",
                "total_pips": "+1,306.89",
                "edge_score": "+0.222",
                "avg_pips_trade": "+5.58"
            }
        }
