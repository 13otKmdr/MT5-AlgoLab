"""
Position Management Class
Tracks individual trade positions with entry, exit, and P&L
"""
from datetime import datetime


class Position:
    """Represents a single trading position"""
    
    def __init__(self, entry_index: int, entry_price: float, stop_loss: float,
                 take_profit: float, lot_size: float = 0.01, entry_spread: float = 0.0):
        """
        Initialize a new position

        Args:
            entry_index: Bar index where position was entered
            entry_price: Entry price
            stop_loss: Stop loss level
            take_profit: Take profit level
            lot_size: Position size in lots
            entry_spread: Spread cost at entry (in price units)
        """
        self.entry_index = entry_index
        self.entry_price = entry_price
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.lot_size = lot_size

        # Spread cost tracking
        self.entry_spread = entry_spread
        self.exit_spread = 0.0
        self.tp1_exit_spread = 0.0
        self.total_spread_cost = entry_spread  # Entry spread cost incurred immediately

        self.tp1_exit_index = None
        self.tp1_exit_price = None
        self.tp1_pips = 0.0
        self.tp1_profit = 0.0

        self.runner_exit_index = None
        self.runner_exit_price = None
        self.runner_pips = 0.0
        self.runner_profit = 0.0

        self.is_partial_closed = False

        # Trailing stop tracking
        self.direction = None           # 1 = Long, -1 = Short
        self.trailing_active = False    # True after TP1 hit
        self.trailing_high = None       # Highest high since TP1 (longs)
        self.trailing_low = None        # Lowest low since TP1 (shorts)
        self.trailing_sl = None         # Current trailing stop level

        # Slippage tracking
        self.entry_slippage = 0.0       # Slippage on entry (price units)
        self.exit_slippage = 0.0        # Slippage on exit (price units)
        self.total_slippage = 0.0       # Total slippage (sum)
        
    def update_trailing_stop(self, high: float, low: float, atr: float, trail_mult: float) -> float:
        """
        Update trailing stop based on current bar's high/low and ATR.
        Returns the updated trailing SL level.
        """
        if not self.trailing_active:
            return self.stop_loss

        if self.direction == 1:  # Long
            # Track highest high since TP1
            if self.trailing_high is None or high > self.trailing_high:
                self.trailing_high = high
            # Trail below highest high
            new_sl = self.trailing_high - (trail_mult * atr)
            # Only ratchet up, never down
            if self.trailing_sl is None or new_sl > self.trailing_sl:
                self.trailing_sl = new_sl
        else:  # Short
            # Track lowest low since TP1
            if self.trailing_low is None or low < self.trailing_low:
                self.trailing_low = low
            # Trail above lowest low
            new_sl = self.trailing_low + (trail_mult * atr)
            # Only ratchet down, never up
            if self.trailing_sl is None or new_sl < self.trailing_sl:
                self.trailing_sl = new_sl

        return self.trailing_sl

    def close_partial(self, exit_index: int, exit_price: float, percent: float = 0.5, exit_spread: float = 0.0):
        """
        Close a portion of the position (TP1)

        Args:
            exit_index: Bar index where partial close occurred
            exit_price: Exit price for partial close
            percent: Percentage of position to close (default 0.5 = 50%)
            exit_spread: Spread cost at partial exit (in price units)
        """
        self.tp1_exit_index = exit_index
        self.tp1_exit_price = exit_price
        self.is_partial_closed = True
        self.tp1_exit_spread = exit_spread

        partial_lots = self.lot_size * percent
        self.tp1_pips = (exit_price - self.entry_price) * 10000
        if self.entry_price > 10: self.tp1_pips /= 100 # JPY adjustment simplified

        self.tp1_profit = self.tp1_pips * partial_lots * 10

        # Track partial exit spread cost (proportional to position size closed)
        self.total_spread_cost += exit_spread * percent 
        
    def close(self, exit_index: int, exit_price: float, exit_reason: str, exit_spread: float = 0.0):
        """
        Close the remainder of the position

        Args:
            exit_index: Bar index where position was closed
            exit_price: Exit price
            exit_reason: Reason for exit ('sl', 'tp', 'signal', etc.)
            exit_spread: Spread cost at exit (in price units)
        """
        self.exit_index = exit_index
        self.exit_price = exit_price
        self.exit_reason = exit_reason
        self.exit_spread = exit_spread
        self.is_closed = True

        # Calculate Runner P&L (Remaining 50%)
        # Note: If partial open, this closes remainder. If full open, closes all.
        remaining_lots = self.lot_size * 0.5 if self.is_partial_closed else self.lot_size

        raw_pips = (exit_price - self.entry_price) * 10000
        if self.entry_price > 10: raw_pips /= 100

        self.runner_pips = raw_pips
        self.runner_profit = self.runner_pips * remaining_lots * 10

        # Aggregate
        self.pips = self.tp1_pips + self.runner_pips
        self.profit = self.tp1_profit + self.runner_profit

        # Track final exit spread cost
        # If partial already closed, add remaining portion's exit spread
        # Otherwise, add full exit spread (entry_spread already tracked in __init__)
        if self.is_partial_closed:
            # Remaining 50% exit spread
            self.total_spread_cost += exit_spread * 0.5
        else:
            # Full position exit spread
            self.total_spread_cost += exit_spread
        
    def get_hold_time(self) -> int:
        """Return number of candles position was held"""
        if not getattr(self, 'is_closed', False):
            return None
        return self.exit_index - self.entry_index
    
    def is_winner(self) -> bool:
        """Return True if position was profitable"""
        if not getattr(self, 'is_closed', False):
            return None
        return self.profit > 0
    
    def to_dict(self) -> dict:
        """Convert position to dictionary"""
        return {
            "entry_index": int(self.entry_index),
            "entry_price": float(self.entry_price),
            "exit_index": int(self.exit_index) if hasattr(self, 'exit_index') and self.exit_index is not None else None,
            "exit_price": float(self.exit_price) if hasattr(self, 'exit_price') and self.exit_price is not None else None,
            "exit_reason": getattr(self, 'exit_reason', None),
            "stop_loss": float(self.stop_loss) if self.stop_loss else 0.0,
            "take_profit": float(self.take_profit) if self.take_profit else 0.0,
            "lot_size": float(self.lot_size),
            "pips": float(self.pips) if hasattr(self, 'pips') and self.pips is not None else None,
            "profit": float(self.profit) if hasattr(self, 'profit') and self.profit is not None else None,
            "hold_time": int(self.get_hold_time()) if self.get_hold_time() is not None else None,
            "is_winner": bool(self.is_winner()) if self.is_winner() is not None else None,
            "tp1_hit": self.is_partial_closed,
            "trailing_active": self.trailing_active,
            "trailing_sl": float(self.trailing_sl) if self.trailing_sl else None,
<<<<<<< HEAD
            "entry_slippage": float(self.entry_slippage),
            "exit_slippage": float(self.exit_slippage),
            "total_slippage": float(self.total_slippage)
=======
            "entry_spread": float(self.entry_spread),
            "tp1_exit_spread": float(self.tp1_exit_spread),
            "exit_spread": float(self.exit_spread),
            "total_spread_cost": float(self.total_spread_cost)
>>>>>>> auto-claude/008-spread-widening-simulation
        }
