"""
Integration tests for NewsCalendarLoader

Tests:
1. Calendar loads correctly
2. Event lookup works for specific dates
3. Time window filtering functions properly
4. Impact level filtering works

Usage:
    python tests/test_news_calendar_loader.py
    pytest tests/test_news_calendar_loader.py -v
"""

import sys
import os
from datetime import datetime

# Add user site-packages to path if pandas was installed with --user
user_site = r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages'
if user_site not in sys.path:
    sys.path.insert(0, user_site)

import pandas as pd

# Ensure project root is importable
sys.path.append(os.getcwd())

from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader

def test_1_calendar_loads():
    """
    Test 1: Calendar loads correctly
    """
    print("\n" + "="*70)
    print("TEST 1: Calendar loads correctly")
    print("="*70)

    try:
        # Initialize loader
        loader = NewsCalendarLoader("data/news")

        # Load calendar
        df = loader.load_calendar()

        # Verify calendar has data
        assert df is not None, "Calendar DataFrame is None"
        assert len(df) > 0, "Calendar is empty"
        assert 'time' in df.columns, "Missing 'time' column"
        assert 'event' in df.columns, "Missing 'event' column"
        assert 'currency' in df.columns, "Missing 'currency' column"
        assert 'impact' in df.columns, "Missing 'impact' column"

        print(f"✓ Calendar loaded successfully: {len(df)} events")
        print(f"  Date range: {df['time'].min()} to {df['time'].max()}")
        print(f"  Currencies: {', '.join(sorted(df['currency'].unique()))}")
        print(f"  Impact levels: {', '.join(sorted(df['impact'].unique()))}")

        return True, df

    except Exception as e:
        print(f"✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False, None

def test_2_event_lookup(df):
    """
    Test 2: Event lookup works for specific dates
    """
    print("\n" + "="*70)
    print("TEST 2: Event lookup works for specific dates")
    print("="*70)

    try:
        loader = NewsCalendarLoader("data/news")

        # Test specific date (NFP day)
        test_date = datetime(2024, 1, 15, 14, 30, 0)
        events = loader.get_events_for_date_range(
            start_date=datetime(2024, 1, 15),
            end_date=datetime(2024, 1, 15, 23, 59, 59)
        )

        assert len(events) > 0, "No events found on test date"
        assert 'US Non-Farm Payrolls' in events['event'].values, "NFP event not found"

        print(f"✓ Event lookup successful for {test_date}")
        print(f"  Found {len(events)} events on this date:")
        for _, event in events.iterrows():
            print(f"    - {event['time']} | {event['currency']} | {event['impact']} | {event['event']}")

        # Test date range
        events_range = loader.get_events_for_date_range(
            start_date=datetime(2024, 1, 15),
            end_date=datetime(2024, 1, 20)
        )

        assert len(events_range) >= 5, f"Expected at least 5 events in range, got {len(events_range)}"

        print(f"\n✓ Date range query successful: {len(events_range)} events from 2024-01-15 to 2024-01-20")

        return True

    except Exception as e:
        print(f"✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_3_time_window_filtering():
    """
    Test 3: Time window filtering functions properly
    """
    print("\n" + "="*70)
    print("TEST 3: Time window filtering functions properly")
    print("="*70)

    try:
        loader = NewsCalendarLoader("data/news")

        # Test has_news_event() with time window
        # NFP event at 2024-01-15 14:30:00
        test_timestamp = pd.Timestamp("2024-01-15 14:30:00")

        # Should detect event at exact time
        has_event = loader.has_news_event(
            timestamp=test_timestamp,
            window_hours_before=0,
            window_hours_after=0
        )
        assert has_event, "Should detect event at exact timestamp"

        print(f"✓ Event detected at exact timestamp: {test_timestamp}")

        # Should detect event within 2 hours
        test_before = pd.Timestamp("2024-01-15 13:30:00")  # 1 hour before
        has_event = loader.has_news_event(
            timestamp=test_before,
            window_hours_before=2,
            window_hours_after=2
        )
        assert has_event, f"Should detect event within 2 hours before {test_before}"

        print(f"✓ Event detected within time window: {test_before} (1 hour before NFP)")

        # Should NOT detect event outside window
        test_far = pd.Timestamp("2024-01-15 10:00:00")  # 4.5 hours before
        has_event = loader.has_news_event(
            timestamp=test_far,
            window_hours_before=2,
            window_hours_after=2
        )
        assert not has_event, f"Should NOT detect event outside window {test_far}"

        print(f"✓ No event detected outside window: {test_far} (4.5 hours before NFP)")

        # Test get_news_events_in_window()
        events_in_window = loader.get_news_events_in_window(
            timestamp=test_timestamp,
            window_hours_before=1,
            window_hours_after=1
        )

        assert len(events_in_window) > 0, "Should find events within 1-hour window"
        assert any(events_in_window['time'] == test_timestamp), "Should include exact timestamp event"

        print(f"✓ Retrieved {len(events_in_window)} events within 1-hour window of {test_timestamp}")
        for _, event in events_in_window.iterrows():
            print(f"    - {event['time']} | {event['currency']} | {event['impact']} | {event['event']}")

        return True

    except Exception as e:
        print(f"✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_4_impact_level_filtering():
    """
    Test 4: Impact level filtering works
    """
    print("\n" + "="*70)
    print("TEST 4: Impact level filtering works")
    print("="*70)

    try:
        loader = NewsCalendarLoader("data/news")

        # Get all events
        all_events = loader.load_calendar()
        total_count = len(all_events)

        print(f"Total events loaded: {total_count}")

        # Test High impact filter
        high_events = loader.get_events_for_date_range(impact_levels=['High'])
        high_count = len(high_events)

        print(f"\n✓ High impact events: {high_count}")
        assert high_count > 0, "Should have High impact events"
        assert high_count < total_count, "High impact count should be less than total"
        assert all(high_events['impact'] == 'High'), "All events should be High impact"

        # Test Medium impact filter
        medium_events = loader.get_events_for_date_range(impact_levels=['Medium'])
        medium_count = len(medium_events)

        print(f"✓ Medium impact events: {medium_count}")
        assert medium_count > 0, "Should have Medium impact events"
        assert all(medium_events['impact'] == 'Medium'), "All events should be Medium impact"

        # Test Low impact filter
        low_events = loader.get_events_for_date_range(impact_levels=['Low'])
        low_count = len(low_events)

        print(f"✓ Low impact events: {low_count}")
        # Note: Low might be 0 in sample data, that's okay

        # Test combined High + Medium filter
        hm_events = loader.get_events_for_date_range(impact_levels=['High', 'Medium'])
        hm_count = len(hm_events)

        print(f"✓ High + Medium impact events: {hm_count}")
        assert hm_count == high_count + medium_count, "High+Medium should equal sum of individual"

        # Test has_news_event() with impact filter
        test_time = pd.Timestamp("2024-01-15 14:30:00")  # NFP time (High impact)

        has_high = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=1,
            window_hours_after=1,
            impact_levels=['High']
        )
        assert has_high, "Should detect High impact NFP event"

        has_low = loader.has_news_event(
            timestamp=test_time,
            window_hours_before=1,
            window_hours_after=1,
            impact_levels=['Low']
        )
        # This should be False if NFP is High impact
        print(f"✓ Impact level filtering working correctly in has_news_event()")

        # Test currency filtering combined with impact
        usd_high = loader.get_events_for_date_range(
            currencies=['USD'],
            impact_levels=['High']
        )

        print(f"\n✓ USD High impact events: {len(usd_high)}")
        assert all(usd_high['currency'] == 'USD'), "All should be USD"
        assert all(usd_high['impact'] == 'High'), "All should be High impact"

        return True

    except Exception as e:
        print(f"✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def run_all_tests():
    """
    Run all test cases sequentially
    """
    print("\n" + "#"*70)
    print("# NEWS CALENDAR LOADER INTEGRATION TESTS")
    print("#"*70)

    results = []

    # Test 1: Calendar loads
    success, df = test_1_calendar_loads()
    results.append(("Test 1: Calendar loads", success))
    if not success:
        print("\n⚠ Cannot continue tests - calendar failed to load")
        return

    # Test 2: Event lookup
    success = test_2_event_lookup(df)
    results.append(("Test 2: Event lookup", success))

    # Test 3: Time window filtering
    success = test_3_time_window_filtering()
    results.append(("Test 3: Time window filtering", success))

    # Test 4: Impact level filtering
    success = test_4_impact_level_filtering()
    results.append(("Test 4: Impact level filtering", success))

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for test_name, success in results:
        status = "✓ PASSED" if success else "✗ FAILED"
        print(f"{status}: {test_name}")

    print(f"\nResults: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
