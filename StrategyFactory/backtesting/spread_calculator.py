"""
Spread Calculator - Calculate realistic spreads for backtesting

Supports:
- Base spread per symbol from configuration
- Session transition detection (Asian open, London open, NY open, overnight)
- Spread multipliers for session transitions
- News event spread widening (using NewsCalendarLoader)
- Cumulative multipliers with cap at maximum

Usage:
    calc = SpreadCalculator()

    # Get spread for specific time
    spread = calc.get_spread("EURUSD", datetime(2024, 1, 15, 8, 30))

    # Get spread with news event
    spread = calc.get_spread("EURUSD", datetime(2024, 1, 15, 14, 30), has_news=True)

    # Detect session
    session = calc.detect_session(datetime(2024, 1, 15, 8, 0))
"""

import logging
import sys
from datetime import datetime, time
from typing import Optional, Dict, Any, Tuple, List
from pathlib import Path

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    pd = None

from .spread_loader import SpreadConfigLoader

# Add path for NewsCalendarLoader
bridge_path = Path(__file__).parent.parent.parent / "DiscoveryEngine" / "bridge"
if str(bridge_path) not in sys.path:
    sys.path.insert(0, str(bridge_path))

try:
    from news_calendar_loader import NewsCalendarLoader
    NEWS_CALENDAR_AVAILABLE = True
except ImportError:
    NEWS_CALENDAR_AVAILABLE = False
    NewsCalendarLoader = None

logger = logging.getLogger(__name__)


class SpreadCalculator:
    """Calculate realistic spreads with session and news detection"""

    # Session definitions (GMT times)
    ASIAN_OPEN = time(0, 0)      # 00:00 GMT
    LONDON_OPEN = time(7, 0)     # 07:00 GMT
    NY_OPEN = time(12, 0)        # 12:00 GMT
    OVERNIGHT_START = time(20, 0) # 20:00 GMT

    def __init__(
        self,
        config_path: Optional[str] = None,
        news_loader=None,
        news_data_dir: Optional[str] = None,
        news_hours_before: int = 2,
        news_hours_after: int = 2,
        news_impact_filter: Optional[List[str]] = None
    ):
        """
        Initialize spread calculator

        Args:
            config_path: Path to spread configuration JSON file
                         If None, uses default StrategyFactory/config/spread_config.json
                         Can also be a dict with simple config for testing
            news_loader: Optional NewsCalendarLoader instance for news-based spread widening
                        If None and news_data_dir is provided, will create NewsCalendarLoader
            news_data_dir: Path to news calendar data directory (e.g., "data/news")
            news_hours_before: Hours before news event to consider for spread widening
            news_hours_after: Hours after news event to consider for spread widening
            news_impact_filter: List of impact levels to filter (e.g., ['High', 'Medium'])
        """
        # Support simple dict initialization for testing
        if isinstance(config_path, dict):
            self._simple_config = config_path
            self.config_loader = None
            self._config_cache = {
                'defaults': {
                    'news_multiplier': config_path.get('news_multiplier', 1.0),
                    'session_multiplier': 1.0,
                    'max_spread_multiplier': 5.0
                },
                'multipliers': {
                    'session_transitions': {},
                    'news_events': {
                        'high_impact': {'multiplier': config_path.get('news_multiplier', 1.0)},
                        'medium_impact': {'multiplier': config_path.get('news_multiplier', 1.0)}
                    }
                },
                'symbols': {}
            }
        else:
            self._simple_config = None
            self.config_loader = SpreadConfigLoader(config_path)
            self._config_cache = None

        # Initialize NewsCalendarLoader
        self.news_loader = news_loader
        self.news_data_dir = news_data_dir
        self.news_hours_before = news_hours_before
        self.news_hours_after = news_hours_after
        self.news_impact_filter = news_impact_filter or ['High', 'Medium']

        # Auto-initialize NewsCalendarLoader if data_dir is provided but no loader
        if self.news_loader is None and news_data_dir and NEWS_CALENDAR_AVAILABLE:
            try:
                self.news_loader = NewsCalendarLoader(news_data_dir)
                logger.info(f"NewsCalendarLoader initialized from {news_data_dir}")
            except Exception as e:
                logger.warning(f"Failed to initialize NewsCalendarLoader: {e}")
                self.news_loader = None

        # Load configuration to validate
        self._load_config()

    def _load_config(self, force_reload: bool = False) -> Dict[str, Any]:
        """
        Load spread configuration from file or cache

        Args:
            force_reload: If True, bypass cache and reload

        Returns:
            Configuration dictionary
        """
        if self._simple_config:
            # Using simple dict config
            return self._config_cache

        if self._config_cache is None or force_reload:
            self._config_cache = self.config_loader.load_config(force_reload)

        return self._config_cache

    def get_spread(
        self,
        symbol: str,
        timestamp: datetime,
        has_news: bool = False,
        news_impact: Optional[str] = None
    ) -> float:
        """
        Calculate spread for a symbol at a specific time

        Args:
            symbol: Symbol name (e.g., 'EURUSD', 'GBPUSD')
            timestamp: Time of trade entry/exit
            has_news: Whether there's a news event at this time.
                     If None and news_loader is available, will auto-detect
            news_impact: Impact level of news ('high_impact', 'medium_impact').
                        If None and news detected, will determine from events

        Returns:
            Spread in price units, with multipliers applied
        """
        config = self._load_config()

        # Get base spread
        if self._simple_config:
            # For simple config, use 1.0 as base for clean testing
            base_spread = 1.0
        else:
            base_spread = self.config_loader.get_base_spread(symbol)

        # Detect session
        session = self._detect_session(timestamp)

        # Calculate multipliers
        multiplier = 1.0

        # Apply session multiplier
        if session and not self._simple_config:
            session_multiplier = self.config_loader.get_session_multiplier(session)
            multiplier *= session_multiplier

        # Auto-detect news if not explicitly provided and news_loader is available
        if has_news is None and self.news_loader is not None:
            has_news = self._has_news_event(symbol, timestamp)

        # Apply news multiplier
        if has_news:
            if self._simple_config:
                # For simple config, use the default news multiplier from config
                news_multiplier = config['defaults']['news_multiplier']
            else:
                # Determine impact level if not provided
                if news_impact is None and self.news_loader is not None:
                    news_impact = self._get_news_impact(symbol, timestamp)

                # Use provided impact or default to high_impact
                impact_key = news_impact or 'high_impact'
                news_multiplier = self.config_loader.get_news_multiplier(impact_key)

            multiplier *= news_multiplier

        # Cap at maximum multiplier
        max_multiplier = config['defaults']['max_spread_multiplier']
        multiplier = min(multiplier, max_multiplier)

        final_spread = base_spread * multiplier

        logger.debug(
            f"Spread calculation for {symbol} at {timestamp}: "
            f"base={base_spread:.6f}, session={session}, "
            f"has_news={has_news}, news_impact={news_impact}, "
            f"multiplier={multiplier:.2f}, final={final_spread:.6f}"
        )

        return final_spread

    def _detect_session(self, timestamp: datetime) -> Optional[str]:
        """
        Detect if timestamp falls within a session transition window

        Args:
            timestamp: Time to check

        Returns:
            Session name ('asian_open', 'london_open', 'ny_open', 'overnight')
            or None if not in a transition window
        """
        config = self._load_config()

        # Skip session detection for simple config
        if self._simple_config:
            return None

        # Get time only (ignore date)
        tm = timestamp.time()

        # Check each session transition window
        for session_name, session_config in config['multipliers']['session_transitions'].items():
            start_time, end_time = self._get_session_window(session_name)

            if start_time <= end_time:
                # Window doesn't cross midnight
                if start_time <= tm <= end_time:
                    return session_name
            else:
                # Window crosses midnight
                if tm >= start_time or tm <= end_time:
                    return session_name

        return None

    def _get_session_window(self, session_name: str) -> Tuple[time, time]:
        """
        Get start and end time for a session transition window

        Args:
            session_name: Name of session ('asian_open', 'london_open', etc.)

        Returns:
            Tuple of (start_time, end_time) as time objects
        """
        # Handle simple config case
        if self._simple_config:
            return (time(0, 0), time(0, 0))

        duration = self.config_loader.get_session_duration(session_name)

        if session_name == 'asian_open':
            start = self.ASIAN_OPEN
        elif session_name == 'london_open':
            start = self.LONDON_OPEN
        elif session_name == 'ny_open':
            start = self.NY_OPEN
        elif session_name == 'overnight':
            start = self.OVERNIGHT_START
        else:
            logger.warning(f"Unknown session: {session_name}")
            return (time(0, 0), time(0, 0))

        # Calculate end time
        start_minutes = start.hour * 60 + start.minute
        end_minutes = (start_minutes + duration) % (24 * 60)
        end = time(end_minutes // 60, end_minutes % 60)

        return (start, end)

    def detect_session(self, timestamp: datetime) -> Optional[str]:
        """
        Public method to detect session for a given timestamp

        Args:
            timestamp: Time to check

        Returns:
            Session name or None
        """
        return self._detect_session(timestamp)

    def get_session_multiplier(self, timestamp: datetime) -> float:
        """
        Get spread multiplier for session at given time

        Args:
            timestamp: Time to check

        Returns:
            Multiplier value (1.0 if no session transition)
        """
        if self._simple_config:
            return 1.0

        session = self._detect_session(timestamp)
        if session:
            return self.config_loader.get_session_multiplier(session)
        return 1.0

    def adjust_entry_price(self, symbol: str, price: float, timestamp: datetime,
                          direction: str = 'long') -> Tuple[float, float]:
        """
        Adjust entry price for spread

        Args:
            symbol: Symbol name
            price: Original entry price
            timestamp: Entry time
            direction: 'long' or 'short'

        Returns:
            Tuple of (adjusted_price, spread_cost)
        """
        spread = self.get_spread(symbol, timestamp)

        if direction.lower() == 'long':
            # Buy at ask (higher price)
            adjusted_price = price + spread
        else:
            # Sell at bid (lower price)
            adjusted_price = price - spread

        return (adjusted_price, spread)

    def adjust_exit_price(self, symbol: str, price: float, timestamp: datetime,
                         direction: str = 'long') -> Tuple[float, float]:
        """
        Adjust exit price for spread

        Args:
            symbol: Symbol name
            price: Original exit price
            timestamp: Exit time
            direction: 'long' or 'short'

        Returns:
            Tuple of (adjusted_price, spread_cost)
        """
        spread = self.get_spread(symbol, timestamp)

        if direction.lower() == 'long':
            # Sell at bid (lower price)
            adjusted_price = price - spread
        else:
            # Buy at ask (higher price) to cover
            adjusted_price = price + spread

        return (adjusted_price, spread)

    def _extract_currency_from_symbol(self, symbol: str) -> Optional[str]:
        """
        Extract currency code from symbol for news filtering

        Args:
            symbol: Symbol name (e.g., 'EURUSD', 'GBPUSD', 'XAUUSD')

        Returns:
            Currency code (e.g., 'USD', 'EUR') or None
        """
        # For forex pairs, extract currencies (e.g., EURUSD -> ['EUR', 'USD'])
        if len(symbol) == 6 and symbol.isalpha():
            return [symbol[:3], symbol[3:]]
        # For commodities with USD suffix (XAUUSD, XAGUSD)
        elif symbol.endswith('USD') and len(symbol) >= 6:
            return ['USD']
        # Default: no specific currency
        return None

    def _has_news_event(self, symbol: str, timestamp: datetime) -> bool:
        """
        Check if there's a news event for the symbol's currency at the given time

        Args:
            symbol: Symbol name (e.g., 'EURUSD')
            timestamp: Time to check for news events

        Returns:
            True if there's a qualifying news event within the time window
        """
        if self.news_loader is None or not PANDAS_AVAILABLE:
            return False

        try:
            # Ensure timestamp is timezone-naive
            if not isinstance(timestamp, pd.Timestamp):
                timestamp = pd.Timestamp(timestamp)
            if timestamp.tz is not None:
                timestamp = timestamp.tz_localize(None)

            # Extract currencies from symbol
            currencies = self._extract_currency_from_symbol(symbol)

            # Check if there's a news event within the time window
            has_news = self.news_loader.has_news_event(
                timestamp=timestamp,
                window_hours_before=self.news_hours_before,
                window_hours_after=self.news_hours_after,
                currencies=currencies,
                impact_levels=self.news_impact_filter
            )

            return has_news

        except Exception as e:
            logger.error(f"Error checking news event for {symbol}: {e}")
            return False

    def _get_news_impact(self, symbol: str, timestamp: datetime) -> Optional[str]:
        """
        Get the impact level of news events for the symbol at the given time

        Args:
            symbol: Symbol name (e.g., 'EURUSD')
            timestamp: Time to check for news events

        Returns:
            Impact level ('high_impact' or 'medium_impact') or None
        """
        if self.news_loader is None or not PANDAS_AVAILABLE:
            return None

        try:
            # Ensure timestamp is timezone-naive
            if not isinstance(timestamp, pd.Timestamp):
                timestamp = pd.Timestamp(timestamp)
            if timestamp.tz is not None:
                timestamp = timestamp.tz_localize(None)

            # Extract currencies from symbol
            currencies = self._extract_currency_from_symbol(symbol)

            # Get news events in the window
            events = self.news_loader.get_news_events_in_window(
                timestamp=timestamp,
                window_hours_before=self.news_hours_before,
                window_hours_after=self.news_hours_after,
                currencies=currencies,
                impact_levels=self.news_impact_filter
            )

            if len(events) == 0:
                return None

            # Check if any high-impact events
            if 'High' in events['impact'].values:
                return 'high_impact'
            elif 'Medium' in events['impact'].values:
                return 'medium_impact'
            else:
                return None

        except Exception as e:
            logger.error(f"Error getting news impact for {symbol}: {e}")
            return None

    def get_spread_with_multipliers(
        self,
        symbol: str,
        timestamp: datetime,
        session_multiplier: float = 1.0,
        news_multiplier: float = 1.0
    ) -> float:
        """
        Calculate spread with explicit multipliers (for testing/custom scenarios)

        Args:
            symbol: Symbol name
            timestamp: Time of trade
            session_multiplier: Session multiplier to apply
            news_multiplier: News multiplier to apply

        Returns:
            Final spread with multipliers applied
        """
        config = self._load_config()

        if self._simple_config:
            base_spread = 1.0
        else:
            base_spread = self.config_loader.get_base_spread(symbol)

        multiplier = session_multiplier * news_multiplier
        max_multiplier = config['defaults']['max_spread_multiplier']
        multiplier = min(multiplier, max_multiplier)

        return base_spread * multiplier

    def get_spread_breakdown(
        self,
        symbol: str,
        timestamp: datetime,
        has_news: bool = False,
        news_impact: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get detailed breakdown of spread calculation

        Args:
            symbol: Symbol name
            timestamp: Time of trade
            has_news: Whether there's a news event
            news_impact: Impact level of news

        Returns:
            Dictionary with breakdown details:
            - base_spread: Base spread for symbol
            - session: Detected session name
            - session_multiplier: Applied session multiplier
            - has_news: Whether news is present
            - news_impact: News impact level
            - news_multiplier: Applied news multiplier
            - total_multiplier: Combined multipliers
            - final_spread: Final spread value
        """
        config = self._load_config()

        if self._simple_config:
            base_spread = 1.0
        else:
            base_spread = self.config_loader.get_base_spread(symbol)

        session = self._detect_session(timestamp)

        session_multiplier = 1.0
        if session and not self._simple_config:
            session_multiplier = self.config_loader.get_session_multiplier(session)

        news_multiplier = 1.0
        if has_news:
            if self._simple_config:
                news_multiplier = config['defaults']['news_multiplier']
            else:
                impact_key = news_impact or 'high_impact'
                news_multiplier = self.config_loader.get_news_multiplier(impact_key)

        total_multiplier = session_multiplier * news_multiplier
        max_multiplier = config['defaults']['max_spread_multiplier']
        total_multiplier = min(total_multiplier, max_multiplier)

        final_spread = base_spread * total_multiplier

        return {
            'base_spread': base_spread,
            'session': session,
            'session_multiplier': session_multiplier,
            'has_news': has_news,
            'news_impact': news_impact,
            'news_multiplier': news_multiplier,
            'total_multiplier': total_multiplier,
            'final_spread': final_spread,
            'is_capped': total_multiplier >= max_multiplier
        }

    def is_high_spread_period(self, timestamp: datetime) -> bool:
        """
        Check if timestamp is in a high-spread period

        Args:
            timestamp: Time to check

        Returns:
            True if in session transition or overnight period
        """
        session = self._detect_session(timestamp)
        return session is not None

    def get_session_info(self, timestamp: datetime) -> Dict[str, Any]:
        """
        Get information about the current session

        Args:
            timestamp: Time to check

        Returns:
            Dictionary with session information
        """
        session = self._detect_session(timestamp)

        if session is None or self._simple_config:
            return {
                'session': None,
                'in_transition': False,
                'multiplier': 1.0
            }

        return {
            'session': session,
            'in_transition': True,
            'multiplier': self.config_loader.get_session_multiplier(session),
            'duration_minutes': self.config_loader.get_session_duration(session)
        }
