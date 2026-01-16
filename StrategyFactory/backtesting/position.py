"""
Position Management Class
Tracks individual trade positions with entry, exit, and P&L
"""
from datetime import datetime


class Position:
    """Represents a single trading position"""
    
    def __init__(self, entry_index: int, entry_price: float, stop_loss: float, 
                 take_profit: float, lot_size: float = 0.01):
        """
        Initialize a new position
        
        Args:
            entry_index: Bar index where position was entered
            entry_price: Entry price
            stop_loss: Stop loss level
            take_profit: Take profit level
            lot_size: Position size in lots
        """
        self.entry_index = entry_index
        self.entry_price = entry_price
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.lot_size = lot_size
        
        self.exit_index = None
        self.exit_price = None
        self.exit_reason = None
        self.pips = None
        self.profit = None
        self.is_closed = False
        
    def close(self, exit_index: int, exit_price: float, exit_reason: str):
        """
        Close the position
        
        Args:
            exit_index: Bar index where position was closed
            exit_price: Exit price
            exit_reason: Reason for exit ('stop_loss', 'take_profit', 'max_hold')
        """
        self.exit_index = exit_index
        self.exit_price = exit_price
        self.exit_reason = exit_reason
        self.is_closed = True
        
        # Calculate P&L
        self.pips = (exit_price - self.entry_price) * 10000  # For 4-digit pairs
        self.profit = self.pips * self.lot_size * 10  # $10 per pip per 0.01 lot
        
    def get_hold_time(self) -> int:
        """Return number of candles position was held"""
        if not self.is_closed:
            return None
        return self.exit_index - self.entry_index
    
    def is_winner(self) -> bool:
        """Return True if position was profitable"""
        if not self.is_closed:
            return None
        return self.pips > 0
    
    def to_dict(self) -> dict:
        """Convert position to dictionary"""
        return {
            "entry_index": int(self.entry_index),
            "entry_price": float(self.entry_price),
            "exit_index": int(self.exit_index) if self.exit_index is not None else None,
            "exit_price": float(self.exit_price) if self.exit_price is not None else None,
            "exit_reason": self.exit_reason,
            "stop_loss": float(self.stop_loss),
            "take_profit": float(self.take_profit),
            "lot_size": float(self.lot_size),
            "pips": float(self.pips) if self.pips is not None else None,
            "profit": float(self.profit) if self.profit is not None else None,
            "hold_time": int(self.get_hold_time()) if self.get_hold_time() is not None else None,
            "is_winner": bool(self.is_winner()) if self.is_winner() is not None else None
        }
