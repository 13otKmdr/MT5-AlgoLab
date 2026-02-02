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


class FixedSlippageModel(SlippageModel):
    """
    Fixed slippage model that applies a constant pip amount to all trades.

    This model is useful for simulating a consistent slippage cost regardless
    of market conditions, time of day, or volatility levels.
    """

    def __init__(self, fixed_pips: float = 0.5):
        """
        Initialize fixed slippage model.

        Args:
            fixed_pips: Constant slippage amount in pips to apply to all trades.
                       Must be non-negative. Default is 0.5 pips.

        Raises:
            ValueError: If fixed_pips is negative
        """
        if fixed_pips < 0:
            raise ValueError(f"fixed_pips must be non-negative, got {fixed_pips}")

        self.fixed_pips = fixed_pips

    def calculate_slippage(
        self,
        entry_price: float,
        atr: Optional[float] = None,
        timestamp: Optional[datetime] = None
    ) -> float:
        """
        Calculate slippage as a fixed pip amount.

        This method ignores entry_price, atr, and timestamp parameters,
        always returning the fixed_pips value set during initialization.

        Args:
            entry_price: The entry price of the trade (ignored)
            atr: Optional ATR value (ignored)
            timestamp: Optional timestamp of the trade (ignored)

        Returns:
            float: Fixed slippage amount in pips
        """
        return self.fixed_pips

    def __repr__(self) -> str:
        """Return string representation of the slippage model"""
        return f"{self.__class__.__name__}(fixed_pips={self.fixed_pips})"
