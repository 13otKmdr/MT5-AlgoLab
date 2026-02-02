"""
Slippage Model Classes
Provides configurable slippage modeling for backtests
"""
from abc import ABC, abstractmethod
from typing import Optional
from datetime import datetime


class SlippageModel(ABC):
    """
    Base interface for slippage models.

    All slippage models must implement the calculate_slippage method
    which returns slippage in pips based on market conditions.
    """

    @abstractmethod
    def calculate_slippage(
        self,
        entry_price: float,
        atr: Optional[float] = None,
        timestamp: Optional[datetime] = None
    ) -> float:
        """
        Calculate slippage in pips for a trade.

        Args:
            entry_price: The entry price of the trade
            atr: Optional ATR (Average True Range) value for volatility-based models
            timestamp: Optional timestamp of the trade for session-based models

        Returns:
            float: Slippage amount in pips (positive value)

        Raises:
            NotImplementedError: This method must be implemented by subclasses
        """
        raise NotImplementedError("SlippageModel subclasses must implement calculate_slippage()")

    def __repr__(self) -> str:
        """Return string representation of the slippage model"""
        return f"{self.__class__.__name__}()"
