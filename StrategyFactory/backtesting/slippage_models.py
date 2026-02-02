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


class VolatilitySlippageModel(SlippageModel):
    """
    Volatility-based slippage model that scales slippage with ATR.

    This model calculates slippage as a percentage of the ATR (Average True Range),
    allowing slippage to increase during high volatility periods and decrease during
    low volatility periods. This is more realistic than fixed slippage as market
    conditions vary significantly throughout the trading day and week.
    """

    def __init__(self, atr_multiplier: float = 0.1):
        """
        Initialize volatility-based slippage model.

        Args:
            atr_multiplier: Multiplier to apply to ATR value to calculate slippage.
                           Slippage in pips = ATR * atr_multiplier.
                           Typical values range from 0.05 to 0.2.
                           For example, with ATR=0.0010 and multiplier=0.1,
                           slippage = 0.0010 * 0.1 = 0.0001 (1 pip for most pairs).
                           Must be non-negative. Default is 0.1.

        Raises:
            ValueError: If atr_multiplier is negative
        """
        if atr_multiplier < 0:
            raise ValueError(f"atr_multiplier must be non-negative, got {atr_multiplier}")

        self.atr_multiplier = atr_multiplier

    def calculate_slippage(
        self,
        entry_price: float,
        atr: Optional[float] = None,
        timestamp: Optional[datetime] = None
    ) -> float:
        """
        Calculate slippage based on ATR (Average True Range).

        Slippage scales with volatility: higher ATR = more slippage.
        This accounts for the reality that during high volatility periods,
        spreads widen and price moves more between signal and execution.

        Args:
            entry_price: The entry price of the trade (ignored, kept for interface consistency)
            atr: ATR (Average True Range) value representing current volatility.
                 Required for this model. If None, raises ValueError.
            timestamp: Optional timestamp of the trade (ignored)

        Returns:
            float: Slippage amount in pips (ATR * atr_multiplier)

        Raises:
            ValueError: If atr is None or negative
        """
        if atr is None:
            raise ValueError("VolatilitySlippageModel requires atr parameter")
        if atr < 0:
            raise ValueError(f"atr must be non-negative, got {atr}")

        return atr * self.atr_multiplier

    def __repr__(self) -> str:
        """Return string representation of the slippage model"""
        return f"{self.__class__.__name__}(atr_multiplier={self.atr_multiplier})"
