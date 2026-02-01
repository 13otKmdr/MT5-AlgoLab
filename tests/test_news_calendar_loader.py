"""
Unit tests for NewsCalendarLoader

Tests the calendar loading, event lookup, filtering, and caching functionality.
Uses pytest framework for clean, isolated unit tests.

Usage:
    pytest tests/test_news_calendar_loader.py -v
"""

import sys
import os

# Add user site-packages to path if pytest was installed with --user
user_site = r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages'
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Ensure DiscoveryEngine is importable
sys.path.append(os.getcwd())

import pytest
import pandas as pd
from datetime import datetime
from pathlib import Path
import tempfile

from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader


class TestNewsCalendarLoader:
    """Test suite for NewsCalendarLoader class"""

    @pytest.fixture
    def sample_data(self):
        """Create sample calendar data for testing"""
        data = {
            'time': [
                '2024-01-15 14:30:00',
                '2024-01-16 10:00:00',
                '2024-01-17 09:30:00',
                '2024-01-18 08:30:00',
                '2024-01-19 15:00:00'
            ],
            'event': [
                'US Non-Farm Payrolls',
                'EU GDP Growth Rate',
                'UK CPI y/y',
                'JP Trade Balance',
                'US Retail Sales m/m'
            ],
            'currency': ['USD', 'EUR', 'GBP', 'JPY', 'USD'],
            'impact': ['High', 'High', 'High', 'Medium', 'High'],
            'actual': ['353000', '0.1', '4.0', '-150', '0.5'],
            'forecast': ['180000', '0.2', '4.2', '-100', '0.3'],
            'previous': ['216000', '0.0', '3.9', '-200', '0.2']
        }
        return pd.DataFrame(data)

    @pytest.fixture
    def temp_calendar_dir(self, sample_data):
        """Create temporary directory with sample calendar file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / 'economic_calendar.csv'
            sample_data.to_csv(csv_path, index=False)
            yield tmpdir

    @pytest.fixture
    def loader(self, temp_calendar_dir):
        """Create NewsCalendarLoader instance with test data"""
        return NewsCalendarLoader(temp_calendar_dir)

    def test_calendar_loads_successfully(self, loader):
        """Test that calendar loads correctly from CSV"""
        df = loader.load_calendar()

        assert df is not None
        assert len(df) == 5
        assert 'time' in df.columns
        assert 'event' in df.columns
        assert 'currency' in df.columns
        assert 'impact' in df.columns

    def test_calendar_parsing_time_column(self, loader):
        """Test that time column is correctly parsed as datetime"""
        df = loader.load_calendar()

        assert pd.api.types.is_datetime64_any_dtype(df['time'])
        # Ensure timezone-naive
        assert df['time'].dt.tz is None

    def test_calendar_standardizes_impact_levels(self, loader):
        """Test that impact levels are standardized to title case"""
        df = loader.load_calendar()

        # Check that impact values are properly title-cased
        assert all(df['impact'].isin(['High', 'Medium', 'Low']))

    def test_calendar_standardizes_currency_codes(self, loader):
        """Test that currency codes are standardized to uppercase"""
        df = loader.load_calendar()

        # Check that currency values are uppercase
        assert all(df['currency'] == df['currency'].str.upper())

    def test_calendar_sorts_by_time(self, loader):
        """Test that calendar is sorted by time ascending"""
        df = loader.load_calendar()

        # Check that time is monotonically increasing
        assert all(df['time'].diff().dropna() > pd.Timedelta(0))

    def test_get_events_for_date_range(self, loader):
        """Test filtering events by date range"""
        # Get events for specific date range
        events = loader.get_events_for_date_range(
            start_date=datetime(2024, 1, 16),
            end_date=datetime(2024, 1, 18, 23, 59, 59)
        )

        # Should include events from Jan 16-18
        # Jan 16 10:00, Jan 17 09:30, Jan 18 08:30
        assert len(events) == 3
        assert all(events['time'] >= pd.Timestamp('2024-01-16'))
        assert all(events['time'] <= pd.Timestamp('2024-01-18 23:59:59'))

    def test_get_events_filters_by_currency(self, loader):
        """Test filtering events by currency"""
        # Get only USD events
        usd_events = loader.get_events_for_date_range(currencies=['USD'])

        assert len(usd_events) == 2
        assert all(usd_events['currency'] == 'USD')

    def test_get_events_filters_by_impact(self, loader):
        """Test filtering events by impact level"""
        # Get only High impact events
        high_events = loader.get_events_for_date_range(impact_levels=['High'])

        assert len(high_events) == 4
        assert all(high_events['impact'] == 'High')

    def test_get_events_combined_filters(self, loader):
        """Test filtering by both currency and impact"""
        # Get USD High impact events
        usd_high = loader.get_events_for_date_range(
            currencies=['USD'],
            impact_levels=['High']
        )

        assert len(usd_high) == 2
        assert all(usd_high['currency'] == 'USD')
        assert all(usd_high['impact'] == 'High')

    def test_has_news_event_exact_timestamp(self, loader):
        """Test has_news_event detects event at exact timestamp"""
        test_time = pd.Timestamp('2024-01-15 14:30:00')

        has_event = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=0,
            window_hours_after=0
        )

        assert has_event is True

    def test_has_news_event_within_window(self, loader):
        """Test has_news_event detects events within time window"""
        test_time = pd.Timestamp('2024-01-15 15:30:00')  # 1 hour after NFP

        has_event = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=2,
            window_hours_after=2
        )

        assert has_event is True

    def test_has_news_event_outside_window(self, loader):
        """Test has_news_event returns False when no events in window"""
        test_time = pd.Timestamp('2024-01-15 20:00:00')  # 5.5 hours after NFP

        has_event = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=2,
            window_hours_after=2
        )

        assert has_event is False

    def test_has_news_event_with_currency_filter(self, loader):
        """Test has_news_event with currency filter"""
        test_time = pd.Timestamp('2024-01-15 14:30:00')

        # Should find USD event
        has_usd = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=0,
            window_hours_after=0,
            currencies=['USD']
        )
        assert has_usd is True

        # Should NOT find EUR event
        has_eur = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=0,
            window_hours_after=0,
            currencies=['EUR']
        )
        assert has_eur is False

    def test_has_news_event_with_impact_filter(self, loader):
        """Test has_news_event with impact level filter"""
        test_time = pd.Timestamp('2024-01-15 14:30:00')

        # Should find High impact event
        has_high = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=0,
            window_hours_after=0,
            impact_levels=['High']
        )
        assert has_high is True

        # Should NOT find Low impact event (none in test data)
        has_low = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=0,
            window_hours_after=0,
            impact_levels=['Low']
        )
        assert has_low is False

    def test_get_news_events_in_window(self, loader):
        """Test get_news_events_in_window returns events within window"""
        test_time = pd.Timestamp('2024-01-17 10:00:00')

        events = loader.get_news_events_in_window(
            timestamp=test_time,
            window_hours_before=2,
            window_hours_after=2
        )

        # Should find events within 2 hours of 10:00 on Jan 17
        # UK CPI at 09:30 is within window
        assert len(events) >= 1
        assert any(events['time'] == pd.Timestamp('2024-01-17 09:30:00'))

    def test_get_date_range(self, loader):
        """Test get_date_range returns correct date range"""
        date_range = loader.get_date_range()

        assert date_range is not None
        assert isinstance(date_range, tuple)
        assert len(date_range) == 2

        min_date, max_date = date_range
        assert min_date == pd.Timestamp('2024-01-15 14:30:00')
        assert max_date == pd.Timestamp('2024-01-19 15:00:00')

    def test_list_currencies(self, loader):
        """Test list_currencies returns unique currencies"""
        currencies = loader.list_currencies()

        assert isinstance(currencies, list)
        assert len(currencies) == 4  # USD, EUR, GBP, JPY
        assert sorted(currencies) == ['EUR', 'GBP', 'JPY', 'USD']

    def test_get_event_count_all(self, loader):
        """Test get_event_count returns counts for all impact levels"""
        counts = loader.get_event_count()

        assert isinstance(counts, dict)
        assert 'High' in counts
        assert 'Medium' in counts
        assert counts['High'] == 4
        assert counts['Medium'] == 1

    def test_get_event_count_specific_impact(self, loader):
        """Test get_event_count for specific impact level"""
        high_count = loader.get_event_count(impact_level='High')

        assert isinstance(high_count, dict)
        assert 'High' in high_count
        assert high_count['High'] == 4

    def test_calendar_caching(self, loader):
        """Test that calendar data is cached properly"""
        # First load
        df1 = loader.load_calendar()
        # Second load (should use cache)
        df2 = loader.load_calendar()

        # Should return same data
        assert len(df1) == len(df2)
        assert all(df1['time'] == df2['time'])

    def test_calendar_force_reload(self, loader, temp_calendar_dir):
        """Test force_reload bypasses cache"""
        # Load first time
        df1 = loader.load_calendar()
        assert len(df1) == 5

        # Modify the CSV file
        csv_path = Path(temp_calendar_dir) / 'economic_calendar.csv'
        new_data = df1.iloc[[-1]].copy()  # Take just one row
        new_data.to_csv(csv_path, index=False)

        # Load with force_reload
        df2 = loader.load_calendar(force_reload=True)
        assert len(df2) == 1

    def test_empty_directory_handling(self):
        """Test loader behavior when no calendar file exists"""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = NewsCalendarLoader(tmpdir)
            df = loader.load_calendar()

            # Should return empty DataFrame with correct columns
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 0
            assert 'time' in df.columns
            assert 'event' in df.columns

    def test_timezone_aware_timestamp_conversion(self, loader):
        """Test that timezone-aware timestamps are converted to naive"""
        # Create timezone-aware timestamp
        test_time_tz = pd.Timestamp('2024-01-15 14:30:00', tz='US/Eastern')

        has_event = loader.has_news_event(
            timestamp=test_time_tz,
            window_hours_before=0,
            window_hours_after=0
        )

        # Should handle timezone-aware timestamp correctly
        assert has_event is True

    def test_get_events_for_date_range_with_datetime_objects(self, loader):
        """Test get_events_for_date_range with datetime objects (not pd.Timestamp)"""
        events = loader.get_events_for_date_range(
            start_date=datetime(2024, 1, 16),
            end_date=datetime(2024, 1, 18, 23, 59, 59)
        )

        # Should include events from Jan 16-18 (3 events)
        assert len(events) == 3
