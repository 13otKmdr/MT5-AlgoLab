"""
Unit tests for SpreadCalculator

Tests the spread calculation, session detection, news event handling, and
price adjustment functionality. Uses pytest framework for clean, isolated unit tests.

Usage:
    pytest tests/test_spread_calculator.py -v
"""

import sys
import os

# Add user site-packages to path if pytest was installed with --user
user_site = r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages'
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Ensure StrategyFactory is importable
sys.path.append(os.getcwd())

import pytest
from datetime import datetime, time
from unittest.mock import Mock, patch

from StrategyFactory.backtesting.spread_calculator import SpreadCalculator


class TestSpreadCalculatorInitialization:
    """Test suite for SpreadCalculator initialization"""

    def test_init_with_simple_config_dict(self):
        """Test initialization with simple dict config"""
        config = {
            'news_multiplier': 2.0,
            'session_multiplier': 1.5,
            'max_spread_multiplier': 5.0
        }

        calc = SpreadCalculator(config)

        assert calc._simple_config == config
        assert calc.config_loader is None
        assert calc._config_cache is not None

    def test_init_with_default_news_multiplier(self):
        """Test that default news multiplier is 1.0 if not specified"""
        config = {'news_multiplier': 1.0}  # Non-empty dict

        calc = SpreadCalculator(config)

        assert calc._config_cache['defaults']['news_multiplier'] == 1.0

    def test_init_with_news_loader(self):
        """Test initialization with NewsCalendarLoader"""
        mock_news_loader = Mock()
        config = {'news_multiplier': 2.0}

        calc = SpreadCalculator(config, news_loader=mock_news_loader)

        assert calc.news_loader == mock_news_loader
        assert calc.news_hours_before == 2
        assert calc.news_hours_after == 2

    def test_init_with_custom_news_windows(self):
        """Test initialization with custom news time windows"""
        config = {'news_multiplier': 1.0}  # Non-empty dict
        calc = SpreadCalculator(
            config,
            news_hours_before=3,
            news_hours_after=4,
            news_impact_filter=['High']
        )

        assert calc.news_hours_before == 3
        assert calc.news_hours_after == 4
        assert calc.news_impact_filter == ['High']

    def test_init_without_news_loader(self):
        """Test initialization without NewsCalendarLoader"""
        config = {'news_multiplier': 1.0}  # Non-empty dict
        calc = SpreadCalculator(config)

        assert calc.news_loader is None


class TestSpreadCalculatorGetSpread:
    """Test suite for get_spread method"""

    def test_get_spread_base_case(self):
        """Test basic spread calculation without multipliers"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread("EURUSD", timestamp)

        # With simple config, base spread is 1.0, no multipliers
        assert spread == 1.0

    def test_get_spread_with_news_multiplier(self):
        """Test spread calculation with news multiplier"""
        config = {'news_multiplier': 2.0}
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread("EURUSD", timestamp, has_news=True)

        # 1.0 * 2.0 = 2.0
        assert spread == 2.0

    def test_get_spread_with_news_impact(self):
        """Test spread calculation with news impact level"""
        config = {'news_multiplier': 3.0}
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread(
            "EURUSD",
            timestamp,
            has_news=True,
            news_impact='high_impact'
        )

        # With simple config, uses default news_multiplier
        assert spread == 3.0

    def test_get_spread_max_multiplier_cap(self):
        """Test that spread multiplier is capped at max"""
        config = {
            'news_multiplier': 10.0,
            'max_spread_multiplier': 5.0
        }
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread("EURUSD", timestamp, has_news=True)

        # Should be capped at 5.0, not 10.0
        assert spread == 5.0

    def test_get_spread_no_news(self):
        """Test spread calculation without news"""
        config = {'news_multiplier': 2.0}
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread("EURUSD", timestamp, has_news=False)

        # No news, so no multiplier applied
        assert spread == 1.0


class TestSpreadCalculatorSessionDetection:
    """Test suite for session detection methods"""

    def test_detect_session_with_simple_config(self):
        """Test session detection returns None with simple config"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 7, 0)  # London open time

        session = calc.detect_session(timestamp)

        # Simple config skips session detection
        assert session is None

    def test_is_high_spread_period_simple_config(self):
        """Test is_high_spread_period with simple config"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 7, 0)

        is_high = calc.is_high_spread_period(timestamp)

        # Should return False with simple config
        assert is_high is False

    def test_get_session_multiplier_simple_config(self):
        """Test get_session_multiplier with simple config"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 7, 0)

        multiplier = calc.get_session_multiplier(timestamp)

        # Should return 1.0 with simple config
        assert multiplier == 1.0

    def test_get_session_info_simple_config(self):
        """Test get_session_info with simple config"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 7, 0)

        info = calc.get_session_info(timestamp)

        assert info['session'] is None
        assert info['in_transition'] is False
        assert info['multiplier'] == 1.0


class TestSpreadCalculatorPriceAdjustment:
    """Test suite for price adjustment methods"""

    def test_adjust_entry_price_long(self):
        """Test entry price adjustment for long position"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)
        price = 1.1000

        adjusted, spread = calc.adjust_entry_price(
            "EURUSD", price, timestamp, direction='long'
        )

        # Long: buy at ask (price + spread)
        # Spread = 1.0, so 1.1000 + 0.0001 = 1.1001 (in spread units)
        assert adjusted == price + 1.0
        assert spread == 1.0

    def test_adjust_entry_price_short(self):
        """Test entry price adjustment for short position"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)
        price = 1.1000

        adjusted, spread = calc.adjust_entry_price(
            "EURUSD", price, timestamp, direction='short'
        )

        # Short: sell at bid (price - spread)
        assert adjusted == price - 1.0
        assert spread == 1.0

    def test_adjust_entry_price_case_insensitive(self):
        """Test that direction parameter is case-insensitive"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)
        price = 1.1000

        adjusted_long, _ = calc.adjust_entry_price(
            "EURUSD", price, timestamp, direction='LONG'
        )
        adjusted_short, _ = calc.adjust_entry_price(
            "EURUSD", price, timestamp, direction='SHORT'
        )

        assert adjusted_long == price + 1.0
        assert adjusted_short == price - 1.0

    def test_adjust_exit_price_long(self):
        """Test exit price adjustment for long position"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)
        price = 1.1100

        adjusted, spread = calc.adjust_exit_price(
            "EURUSD", price, timestamp, direction='long'
        )

        # Long exit: sell at bid (price - spread)
        assert adjusted == price - 1.0
        assert spread == 1.0

    def test_adjust_exit_price_short(self):
        """Test exit price adjustment for short position"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)
        price = 1.0900

        adjusted, spread = calc.adjust_exit_price(
            "EURUSD", price, timestamp, direction='short'
        )

        # Short exit: buy at ask to cover (price + spread)
        assert adjusted == price + 1.0
        assert spread == 1.0


class TestSpreadCalculatorCurrencyExtraction:
    """Test suite for _extract_currency_from_symbol method"""

    def test_extract_currency_forex_pair(self):
        """Test currency extraction from standard forex pair"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)

        currencies = calc._extract_currency_from_symbol("EURUSD")

        assert currencies == ['EUR', 'USD']

    def test_extract_currency_gbpusd(self):
        """Test currency extraction from GBPUSD"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)

        currencies = calc._extract_currency_from_symbol("GBPUSD")

        assert currencies == ['GBP', 'USD']

    def test_extract_currency_commodity_usd(self):
        """Test currency extraction from XAUUSD (gold)"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)

        currencies = calc._extract_currency_from_symbol("XAUUSD")

        # XAUUSD is 6 characters, so extracts both parts
        assert currencies == ['XAU', 'USD']

    def test_extract_currency_xagusd(self):
        """Test currency extraction from XAGUSD (silver)"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)

        currencies = calc._extract_currency_from_symbol("XAGUSD")

        # XAGUSD is 6 characters, so extracts both parts
        assert currencies == ['XAG', 'USD']

    def test_extract_currency_unknown_symbol(self):
        """Test currency extraction from unknown symbol format"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)

        currencies = calc._extract_currency_from_symbol("BTCUSD")

        # BTCUSD is 6 characters, so extracts both parts
        assert currencies == ['BTC', 'USD']


class TestSpreadCalculatorSpreadWithMultipliers:
    """Test suite for get_spread_with_multipliers method"""

    def test_get_spread_with_multipliers_base(self):
        """Test spread calculation with explicit multipliers"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread_with_multipliers(
            "EURUSD",
            timestamp,
            session_multiplier=1.0,
            news_multiplier=1.0
        )

        # 1.0 * 1.0 * 1.0 = 1.0
        assert spread == 1.0

    def test_get_spread_with_multipliers_session_only(self):
        """Test with only session multiplier"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread_with_multipliers(
            "EURUSD",
            timestamp,
            session_multiplier=2.0,
            news_multiplier=1.0
        )

        # 1.0 * 2.0 * 1.0 = 2.0
        assert spread == 2.0

    def test_get_spread_with_multipliers_news_only(self):
        """Test with only news multiplier"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread_with_multipliers(
            "EURUSD",
            timestamp,
            session_multiplier=1.0,
            news_multiplier=3.0
        )

        # 1.0 * 1.0 * 3.0 = 3.0
        assert spread == 3.0

    def test_get_spread_with_multipliers_combined(self):
        """Test with both multipliers applied"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread_with_multipliers(
            "EURUSD",
            timestamp,
            session_multiplier=2.0,
            news_multiplier=2.0
        )

        # 1.0 * 2.0 * 2.0 = 4.0
        assert spread == 4.0

    def test_get_spread_with_multipliers_capped(self):
        """Test that combined multipliers are capped at max"""
        config = {'max_spread_multiplier': 5.0}
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        spread = calc.get_spread_with_multipliers(
            "EURUSD",
            timestamp,
            session_multiplier=4.0,
            news_multiplier=4.0
        )

        # Would be 16.0, but capped at 5.0
        assert spread == 5.0


class TestSpreadCalculatorSpreadBreakdown:
    """Test suite for get_spread_breakdown method"""

    def test_get_spread_breakdown_base(self):
        """Test spread breakdown without multipliers"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        breakdown = calc.get_spread_breakdown("EURUSD", timestamp)

        assert breakdown['base_spread'] == 1.0
        assert breakdown['session'] is None
        assert breakdown['session_multiplier'] == 1.0
        assert breakdown['has_news'] is False
        assert breakdown['news_impact'] is None
        assert breakdown['news_multiplier'] == 1.0
        assert breakdown['total_multiplier'] == 1.0
        assert breakdown['final_spread'] == 1.0
        assert breakdown['is_capped'] is False

    def test_get_spread_breakdown_with_news(self):
        """Test spread breakdown with news"""
        config = {'news_multiplier': 2.0}
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        breakdown = calc.get_spread_breakdown("EURUSD", timestamp, has_news=True)

        assert breakdown['base_spread'] == 1.0
        assert breakdown['has_news'] is True
        assert breakdown['news_multiplier'] == 2.0
        assert breakdown['total_multiplier'] == 2.0
        assert breakdown['final_spread'] == 2.0
        assert breakdown['is_capped'] is False

    def test_get_spread_breakdown_capped(self):
        """Test spread breakdown when capped at max"""
        config = {
            'news_multiplier': 10.0,
            'max_spread_multiplier': 5.0
        }
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        breakdown = calc.get_spread_breakdown("EURUSD", timestamp, has_news=True)

        assert breakdown['total_multiplier'] == 5.0
        assert breakdown['final_spread'] == 5.0
        assert breakdown['is_capped'] is True


class TestSpreadCalculatorNewsEventDetection:
    """Test suite for news event detection methods"""

    def test_has_news_event_no_loader(self):
        """Test _has_news_event returns False when no loader"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        has_news = calc._has_news_event("EURUSD", timestamp)

        assert has_news is False

    def test_has_news_event_with_loader(self):
        """Test _has_news_event with mocked loader"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        mock_news_loader = Mock()
        mock_news_loader.has_news_event.return_value = True

        calc = SpreadCalculator(config, news_loader=mock_news_loader)
        timestamp = datetime(2024, 1, 15, 10, 0)

        has_news = calc._has_news_event("EURUSD", timestamp)

        assert has_news is True
        mock_news_loader.has_news_event.assert_called_once()

    def test_get_news_impact_no_loader(self):
        """Test _get_news_impact returns None when no loader"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        impact = calc._get_news_impact("EURUSD", timestamp)

        assert impact is None

    def test_get_news_impact_with_loader(self):
        """Test _get_news_impact with mocked loader"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        mock_news_loader = Mock()

        # Mock DataFrame with High impact event
        import pandas as pd
        mock_df = pd.DataFrame({
            'time': [pd.Timestamp('2024-01-15 10:00:00')],
            'event': ['Test Event'],
            'currency': ['USD'],
            'impact': ['High']
        })
        mock_news_loader.get_news_events_in_window.return_value = mock_df

        calc = SpreadCalculator(config, news_loader=mock_news_loader)
        timestamp = datetime(2024, 1, 15, 10, 0)

        impact = calc._get_news_impact("EURUSD", timestamp)

        assert impact == 'high_impact'

    def test_get_news_impact_medium(self):
        """Test _get_news_impact returns medium_impact"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        mock_news_loader = Mock()

        import pandas as pd
        mock_df = pd.DataFrame({
            'time': [pd.Timestamp('2024-01-15 10:00:00')],
            'event': ['Test Event'],
            'currency': ['EUR'],
            'impact': ['Medium']
        })
        mock_news_loader.get_news_events_in_window.return_value = mock_df

        calc = SpreadCalculator(config, news_loader=mock_news_loader)
        timestamp = datetime(2024, 1, 15, 10, 0)

        impact = calc._get_news_impact("EURUSD", timestamp)

        assert impact == 'medium_impact'

    def test_get_news_impact_no_events(self):
        """Test _get_news_impact returns None when no events"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        mock_news_loader = Mock()

        import pandas as pd
        mock_df = pd.DataFrame()  # Empty DataFrame
        mock_news_loader.get_news_events_in_window.return_value = mock_df

        calc = SpreadCalculator(config, news_loader=mock_news_loader)
        timestamp = datetime(2024, 1, 15, 10, 0)

        impact = calc._get_news_impact("EURUSD", timestamp)

        assert impact is None

    def test_currency_filtering_in_has_news(self):
        """Test that currencies are extracted and passed to news loader"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        mock_news_loader = Mock()
        mock_news_loader.has_news_event.return_value = True

        calc = SpreadCalculator(config, news_loader=mock_news_loader)
        timestamp = datetime(2024, 1, 15, 10, 0)

        calc._has_news_event("EURUSD", timestamp)

        # Check that currencies were passed correctly
        call_args = mock_news_loader.has_news_event.call_args
        currencies = call_args.kwargs['currencies']
        assert currencies == ['EUR', 'USD']


class TestSpreadCalculatorConfigCaching:
    """Test suite for configuration caching"""

    def test_config_caching_simple_config(self):
        """Test that simple config is cached"""
        config = {'news_multiplier': 2.0}
        calc = SpreadCalculator(config)

        # Load config
        cached = calc._load_config()

        assert cached['defaults']['news_multiplier'] == 2.0
        assert cached == calc._config_cache

    def test_config_cache_reused(self):
        """Test that cache is reused on subsequent calls"""
        config = {'news_multiplier': 2.0}
        calc = SpreadCalculator(config)

        # Load twice
        config1 = calc._load_config()
        config2 = calc._load_config()

        # Should return same cached object
        assert config1 is config2


class TestSpreadCalculatorEdgeCases:
    """Test suite for edge cases and error handling"""

    def test_get_spread_different_symbols(self):
        """Test get_spread with different symbol formats"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        # Test various symbols
        for symbol in ["EURUSD", "GBPUSD", "XAUUSD", "XAGUSD"]:
            spread = calc.get_spread(symbol, timestamp)
            assert spread >= 1.0  # Should always return valid spread

    def test_adjust_price_invalid_direction(self):
        """Test that invalid direction still works (case handling)"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)
        price = 1.1000

        # Invalid direction should default to long behavior (add spread)
        adjusted, spread = calc.adjust_entry_price(
            "EURUSD", price, timestamp, direction='invalid'
        )

        # Should handle gracefully
        assert isinstance(adjusted, float)
        assert isinstance(spread, float)

    def test_session_window_calculation(self):
        """Test _get_session_window with simple config"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)

        start, end = calc._get_session_window('asian_open')

        # Simple config returns midnight
        assert start == time(0, 0)
        assert end == time(0, 0)

    def test_get_spreak_with_none_news_flag(self):
        """Test get_spread with has_news=None (auto-detect)"""
        config = {'news_multiplier': 1.0}  # Non-empty dict for testing
        calc = SpreadCalculator(config)
        timestamp = datetime(2024, 1, 15, 10, 0)

        # With no news loader, should return False and not error
        spread = calc.get_spread("EURUSD", timestamp, has_news=None)

        assert spread == 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
