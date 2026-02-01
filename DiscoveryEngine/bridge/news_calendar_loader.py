"""
News Calendar Loader - Load economic calendar data from CSV sources

Supports:
- Economic calendar CSV with time, event, currency, impact, actual, forecast, previous
- Event filtering by impact level (High, Medium, Low)
- Date range queries for backtesting

Usage:
    loader = NewsCalendarLoader("data/news")

    # Load all calendar events
    df = loader.load_calendar()

    # Get events for specific date range
    events = loader.get_events_for_date_range(
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 31),
        currencies=['USD', 'EUR'],
        impact_levels=['High']
    )
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class NewsCalendarLoader:
    """Load and query economic calendar data from CSV sources"""

    # Expected columns in economic calendar CSV
    REQUIRED_COLUMNS = ['time', 'event', 'currency', 'impact']
    OPTIONAL_COLUMNS = ['actual', 'forecast', 'previous']

    def __init__(self, data_dir: str = "data/news"):
        """
        Initialize loader with data directory

        Args:
            data_dir: Path to news calendar folder
                      Structure: data_dir/economic_calendar.csv
                      Example: data/news/economic_calendar.csv
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._cache = None  # Cache for loaded calendar data

    def load_calendar(self, force_reload: bool = False) -> pd.DataFrame:
        """
        Load economic calendar from CSV file

        Args:
            force_reload: If True, bypass cache and reload from file

        Returns:
            DataFrame with economic events or empty DataFrame if not found
        """
        # Check cache first
        if self._cache is not None and not force_reload:
            return self._cache.copy()

        # Try to find calendar file
        csv_path = self._find_calendar_file()
        if csv_path is None:
            logger.warning(f"No economic calendar file found in {self.data_dir}")
            return pd.DataFrame(columns=self.REQUIRED_COLUMNS + self.OPTIONAL_COLUMNS)

        try:
            df = self._parse_calendar_csv(csv_path)
            if df is not None and len(df) > 0:
                self._cache = df
                logger.info(f"Loaded {len(df)} events from {csv_path.name}")
                return df.copy()
        except Exception as e:
            logger.error(f"Error loading {csv_path}: {e}")

        return pd.DataFrame(columns=self.REQUIRED_COLUMNS + self.OPTIONAL_COLUMNS)

    def _find_calendar_file(self) -> Optional[Path]:
        """Find calendar CSV file with various naming conventions"""
        patterns = [
            "economic_calendar.csv",
            "calendar.csv",
            "news_events.csv",
            "economic_calendar.csv",
        ]

        for pattern in patterns:
            path = self.data_dir / pattern
            if path.exists():
                return path

        # Also check subdirectories
        for subdir in self.data_dir.iterdir():
            if subdir.is_dir():
                for pattern in patterns:
                    path = subdir / pattern
                    if path.exists():
                        return path

        return None

    def _parse_calendar_csv(self, path: Path) -> Optional[pd.DataFrame]:
        """
        Parse economic calendar CSV file

        Expected format:
        - time: Event time (YYYY-MM-DD HH:MM:SS)
        - event: Event name/description
        - currency: Currency code (USD, EUR, GBP, etc.)
        - impact: Impact level (High, Medium, Low)
        - actual: Actual value (optional)
        - forecast: Forecast value (optional)
        - previous: Previous value (optional)
        """
        try:
            df = pd.read_csv(path)
        except Exception as e:
            logger.error(f"Failed to read {path}: {e}")
            return None

        # Check for required columns
        cols_lower = [c.lower() for c in df.columns]

        # Map columns to standard names
        col_map = {}
        for col in df.columns:
            col_l = col.lower()
            if col_l in ['time', 'datetime', 'date', 'timestamp']:
                col_map[col] = 'time'
            elif col_l in ['event', 'name', 'description', 'title']:
                col_map[col] = 'event'
            elif col_l in ['currency', 'curr', 'ccy']:
                col_map[col] = 'currency'
            elif col_l in ['impact', 'importance', 'priority']:
                col_map[col] = 'impact'
            elif col_l in ['actual']:
                col_map[col] = 'actual'
            elif col_l in ['forecast', 'consensus', 'expected']:
                col_map[col] = 'forecast'
            elif col_l in ['previous', 'prev']:
                col_map[col] = 'previous'

        df = df.rename(columns=col_map)

        # Ensure required columns exist
        missing_cols = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        if missing_cols:
            logger.error(f"Missing required columns: {missing_cols}")
            return None

        # Parse time column and ensure timezone-naive
        df['time'] = pd.to_datetime(df['time'])
        if df['time'].dt.tz is not None:
            df['time'] = df['time'].dt.tz_localize(None)

        # Add missing optional columns with defaults
        for col in self.OPTIONAL_COLUMNS:
            if col not in df.columns:
                df[col] = None

        # Standardize impact levels
        df['impact'] = df['impact'].str.strip().str.title()

        # Standardize currency codes
        df['currency'] = df['currency'].str.strip().str.upper()

        # Select and order columns
        df = df[['time', 'event', 'currency', 'impact', 'actual', 'forecast', 'previous']]

        # Sort by time ascending
        df = df.sort_values('time').reset_index(drop=True)

        # Remove duplicates
        df = df.drop_duplicates(subset=['time', 'event', 'currency'], keep='last')

        return df

    def get_events_for_date_range(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        currencies: Optional[List[str]] = None,
        impact_levels: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Get economic events for a specific date range with filters

        Args:
            start_date: Filter events from this date
            end_date: Filter events until this date
            currencies: List of currency codes to include (e.g., ['USD', 'EUR'])
            impact_levels: List of impact levels to include (e.g., ['High', 'Medium'])

        Returns:
            Filtered DataFrame of economic events
        """
        df = self.load_calendar()

        if df is None or len(df) == 0:
            return pd.DataFrame(columns=self.REQUIRED_COLUMNS + self.OPTIONAL_COLUMNS)

        # Filter by date range
        if start_date:
            df = df[df['time'] >= pd.Timestamp(start_date)]
        if end_date:
            df = df[df['time'] <= pd.Timestamp(end_date)]

        # Filter by currencies
        if currencies:
            currencies_upper = [c.upper() for c in currencies]
            df = df[df['currency'].isin(currencies_upper)]

        # Filter by impact levels
        if impact_levels:
            impact_levels_title = [i.title() for i in impact_levels]
            df = df[df['impact'].isin(impact_levels_title)]

        return df.reset_index(drop=True)

    def has_news_event(
        self,
        timestamp: datetime,
        window_hours_before: int = 2,
        window_hours_after: int = 2,
        currencies: Optional[List[str]] = None,
        impact_levels: Optional[List[str]] = None
    ) -> bool:
        """
        Check if there's a news event within the specified time window

        Args:
            timestamp: Time to check for news events
            window_hours_before: Hours before timestamp to check
            window_hours_after: Hours after timestamp to check
            currencies: Filter by currency codes
            impact_levels: Filter by impact levels

        Returns:
            True if there's a qualifying news event within the window
        """
        if not isinstance(timestamp, pd.Timestamp):
            timestamp = pd.Timestamp(timestamp)

        # Ensure timestamp is timezone-naive
        if timestamp.tz is not None:
            timestamp = timestamp.tz_localize(None)

        # Calculate window
        start_window = timestamp - pd.Timedelta(hours=window_hours_before)
        end_window = timestamp + pd.Timedelta(hours=window_hours_after)

        # Get events in window
        events = self.get_events_for_date_range(
            start_date=start_window,
            end_date=end_window,
            currencies=currencies,
            impact_levels=impact_levels
        )

        return len(events) > 0

    def get_news_events_in_window(
        self,
        timestamp: datetime,
        window_hours_before: int = 2,
        window_hours_after: int = 2,
        currencies: Optional[List[str]] = None,
        impact_levels: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Get all news events within the specified time window

        Args:
            timestamp: Center time for the window
            window_hours_before: Hours before timestamp to include
            window_hours_after: Hours after timestamp to include
            currencies: Filter by currency codes
            impact_levels: Filter by impact levels

        Returns:
            DataFrame of events within the time window
        """
        if not isinstance(timestamp, pd.Timestamp):
            timestamp = pd.Timestamp(timestamp)

        # Ensure timestamp is timezone-naive
        if timestamp.tz is not None:
            timestamp = timestamp.tz_localize(None)

        # Calculate window
        start_window = timestamp - pd.Timedelta(hours=window_hours_before)
        end_window = timestamp + pd.Timedelta(hours=window_hours_after)

        # Get events in window
        events = self.get_events_for_date_range(
            start_date=start_window,
            end_date=end_window,
            currencies=currencies,
            impact_levels=impact_levels
        )

        return events

    def get_date_range(self) -> Optional[tuple]:
        """Get available date range for the calendar data"""
        df = self.load_calendar()
        if df is not None and len(df) > 0:
            return (df['time'].min(), df['time'].max())
        return None

    def list_currencies(self) -> List[str]:
        """List all unique currencies in the calendar"""
        df = self.load_calendar()
        if df is not None and len(df) > 0:
            return sorted(df['currency'].unique().tolist())
        return []

    def get_event_count(self, impact_level: Optional[str] = None) -> Dict[str, int]:
        """
        Get count of events by impact level

        Args:
            impact_level: Specific impact level to count, or None for all

        Returns:
            Dictionary with impact levels as keys and counts as values
        """
        df = self.load_calendar()
        if df is None or len(df) == 0:
            return {}

        if impact_level:
            df = df[df['impact'] == impact_level.title()]
            return {impact_level.title(): len(df)}

        return df['impact'].value_counts().to_dict()


def download_calendar_instructions():
    """Print instructions for downloading economic calendar data"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║           ECONOMIC CALENDAR DATA DOWNLOAD                        ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  Option 1: ForexFactory (Free)                                   ║
║  1. Go to: https://www.forexfactory.com/calendar.php            ║
║  2. Use browser extension or script to export calendar           ║
║  3. Save as: data/news/economic_calendar.csv                     ║
║                                                                  ║
║  Option 2: Investing.com (Free)                                  ║
║  1. Go to: https://www.investing.com/economic-calendar/          ║
║  2. Export or scrape data for desired date range                 ║
║  3. Save as: data/news/economic_calendar.csv                     ║
║                                                                  ║
║  Option 3: Economic.com API (Free tier available)                ║
║  1. Sign up for API key at: https://economic.com                 ║
║  2. Use execution/download_news_calendar.py                      ║
║     python execution/download_news_calendar.py \\                 ║
║         --source api --api-source economic \\                     ║
║         --start-date 2020-01-01 --end-date 2024-12-31            ║
║                                                                  ║
║  CSV Format Requirements:                                         ║
║  Columns: time, event, currency, impact, actual, forecast, prev  ║
║  Time format: YYYY-MM-DD HH:MM:SS                                ║
║  Impact: High, Medium, Low                                       ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
    """)
