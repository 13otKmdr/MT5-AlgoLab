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


class SessionSlippageModel(SlippageModel):
    """
    Time-based slippage model that varies slippage by trading session.

    This model applies different slippage amounts based on the time of day,
    accounting for liquidity variations across trading sessions. Slippage is
    typically lowest during the Asian session, higher during London and New York,
    and highest during session overlaps when liquidity is deepest but volatility
    is also elevated.

    Trading Sessions (approximate UTC/GMT times):
    - Asian: 00:00 - 08:00
    - London: 08:00 - 16:00
    - New York: 13:00 - 21:00
    - London-NY Overlap: 13:00 - 16:00
    """

    def __init__(
        self,
        asian_pips: float = 0.2,
        london_pips: float = 0.5,
        ny_pips: float = 0.7,
        overlap_pips: float = 1.0
    ):
        """
        Initialize session-based slippage model.

        Args:
            asian_pips: Slippage in pips during Asian session (00:00-08:00 UTC).
                       Typically lowest liquidity, but also lower volatility.
                       Default is 0.2 pips.
            london_pips: Slippage in pips during London session (08:00-16:00 UTC).
                        Default is 0.5 pips.
            ny_pips: Slippage in pips during New York session (13:00-21:00 UTC).
                     Default is 0.7 pips.
            overlap_pips: Slippage in pips during London-NY overlap (13:00-16:00 UTC).
                         This is typically the highest slippage due to high volume
                         and volatility during the overlap period. Default is 1.0 pips.

        Raises:
            ValueError: If any pip value is negative
        """
        if asian_pips < 0:
            raise ValueError(f"asian_pips must be non-negative, got {asian_pips}")
        if london_pips < 0:
            raise ValueError(f"london_pips must be non-negative, got {london_pips}")
        if ny_pips < 0:
            raise ValueError(f"ny_pips must be non-negative, got {ny_pips}")
        if overlap_pips < 0:
            raise ValueError(f"overlap_pips must be non-negative, got {overlap_pips}")

        self.asian_pips = asian_pips
        self.london_pips = london_pips
        self.ny_pips = ny_pips
        self.overlap_pips = overlap_pips

    def _get_session(self, timestamp: datetime) -> str:
        """
        Determine the trading session for a given timestamp.

        Args:
            timestamp: The datetime to analyze

        Returns:
            str: The session name: 'asian', 'london', 'ny', 'overlap', or 'off_hours'
        """
        hour = timestamp.hour

        # London-NY Overlap: 13:00 - 16:00 UTC (highest priority check)
        if 13 <= hour < 16:
            return 'overlap'

        # London Session: 08:00 - 16:00 UTC
        if 8 <= hour < 16:
            return 'london'

        # New York Session: 13:00 - 21:00 UTC
        # Note: Overlap period already handled above
        if 16 <= hour < 21:
            return 'ny'

        # Asian Session: 00:00 - 08:00 UTC
        if 0 <= hour < 8:
            return 'asian'

        # Off-hours (weekend or late NY/early Asian transition)
        return 'off_hours'

    def calculate_slippage(
        self,
        entry_price: float,
        atr: Optional[float] = None,
        timestamp: Optional[datetime] = None
    ) -> float:
        """
        Calculate slippage based on the trading session at the time of the trade.

        This method determines which trading session the timestamp falls into
        and returns the corresponding slippage value. Session overlaps take
        precedence over individual sessions.

        Args:
            entry_price: The entry price of the trade (ignored, kept for interface consistency)
            atr: Optional ATR value (ignored by this model)
            timestamp: Timestamp of the trade. Required for this model.
                      If None, raises ValueError.

        Returns:
            float: Slippage amount in pips based on the trading session

        Raises:
            ValueError: If timestamp is None
        """
        if timestamp is None:
            raise ValueError("SessionSlippageModel requires timestamp parameter")

        session = self._get_session(timestamp)

        # Return slippage based on session
        if session == 'overlap':
            return self.overlap_pips
        elif session == 'london':
            return self.london_pips
        elif session == 'ny':
            return self.ny_pips
        elif session == 'asian':
            return self.asian_pips
        else:  # off_hours - use Asian session as default
            return self.asian_pips

    def __repr__(self) -> str:
        """Return string representation of the slippage model"""
        return (
            f"{self.__class__.__name__}("
            f"asian_pips={self.asian_pips}, "
            f"london_pips={self.london_pips}, "
            f"ny_pips={self.ny_pips}, "
            f"overlap_pips={self.overlap_pips})"
        )


def create_slippage_model(config: dict) -> SlippageModel:
    """
    Factory function to create slippage model instances from configuration.

    This function parses a configuration dictionary and instantiates the appropriate
    slippage model with the specified parameters. It provides a convenient way to
    create models from JSON or YAML configuration files.

    Args:
        config: Configuration dictionary with the following structure:
                - Required key 'model': str specifying the model type
                  ('fixed', 'volatility', or 'session')
                - Optional model-specific parameters:
                  * For 'fixed': 'fixed_pips' (float, default 0.5)
                  * For 'volatility': 'atr_multiplier' (float, default 0.1)
                  * For 'session': 'asian_pips', 'london_pips', 'ny_pips', 'overlap_pips'

    Returns:
        SlippageModel: An instance of the requested slippage model

    Raises:
        ValueError: If 'model' key is missing or model type is unknown

    Examples:
        >>> config = {'model': 'fixed', 'fixed_pips': 0.5}
        >>> model = create_slippage_model(config)
        >>> isinstance(model, FixedSlippageModel)
        True

        >>> config = {'model': 'volatility', 'atr_multiplier': 0.15}
        >>> model = create_slippage_model(config)
        >>> isinstance(model, VolatilitySlippageModel)
        True

        >>> config = {'model': 'session', 'asian_pips': 0.3, 'london_pips': 0.6}
        >>> model = create_slippage_model(config)
        >>> isinstance(model, SessionSlippageModel)
        True
    """
    if 'model' not in config:
        raise ValueError("Config must contain 'model' key specifying slippage model type")

    model_type = config['model'].lower()

    if model_type == 'fixed':
        # Create FixedSlippageModel with optional fixed_pips parameter
        fixed_pips = config.get('fixed_pips', 0.5)
        return FixedSlippageModel(fixed_pips=fixed_pips)

    elif model_type == 'volatility':
        # Create VolatilitySlippageModel with optional atr_multiplier parameter
        atr_multiplier = config.get('atr_multiplier', 0.1)
        return VolatilitySlippageModel(atr_multiplier=atr_multiplier)

    elif model_type == 'session':
        # Create SessionSlippageModel with optional session-specific parameters
        asian_pips = config.get('asian_pips', 0.2)
        london_pips = config.get('london_pips', 0.5)
        ny_pips = config.get('ny_pips', 0.7)
        overlap_pips = config.get('overlap_pips', 1.0)
        return SessionSlippageModel(
            asian_pips=asian_pips,
            london_pips=london_pips,
            ny_pips=ny_pips,
            overlap_pips=overlap_pips
        )

    else:
        # Unknown model type
        raise ValueError(
            f"Unknown slippage model type: '{model_type}'. "
            f"Valid options are: 'fixed', 'volatility', 'session'"
        )
