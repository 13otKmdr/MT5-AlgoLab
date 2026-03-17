"""
Security tests for SQL Injection vulnerabilities in PerformanceDB
"""
import pytest
import sqlite3
from datetime import datetime, timedelta
import logging

from DiscoveryEngine.database.performance_db import StrategyPerformanceDB

@pytest.fixture
def test_db():
    """Create a temporary in-memory database for testing"""
    db = StrategyPerformanceDB(":memory:")
    db.connect()

    # Insert some test data to ensure we have something to query against
    now = datetime.now()

    # Insert snapshots
    for i in range(5):
        date_str = (now - timedelta(days=i)).date().isoformat()
        db.record_daily_snapshot({
            "strategy_id": 1,
            "strategy_name": "Test Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "snapshot_date": date_str,
            "total_trades": 10 + i,
            "winning_trades": 5 + i,
            "losing_trades": 5,
            "win_rate": 50.0 + i,
            "total_pnl": 100.0 * i
        })

    yield db
    db.disconnect()

def test_get_historical_performance_sql_injection(test_db):
    """
    Test that get_historical_performance is immune to SQL injection via the days parameter.
    """
    # 1. Test normal execution
    normal_results = test_db.get_historical_performance(strategy_id=1, days=3)
    # The "-3 days" modifier actually includes today (0 days ago) and 3 days before today
    # so it returns 4 rows (e.g. if today is 17th, it returns 14th, 15th, 16th, 17th).
    assert len(normal_results) == 4, "Should return 4 days of snapshots (including today)"

    # 2. Test SQL injection payload
    # This payload attempts to bypass the date filter:
    # If the code was: date(snapshot_date) >= date('now', '-{days} days')
    # and days was: 1 days') OR 1=1; --
    # it would become: date(snapshot_date) >= date('now', '-1 days') OR 1=1; -- days')

    injection_payload = "1 days') OR 1=1; --"

    # The parameterized query should treat this as a literal string like '-1 days') OR 1=1; -- days'
    # which sqlite's date() function will fail to parse and likely return NULL,
    # meaning the date comparison fails and we get 0 results, OR it ignores the invalid modifier.
    # The key is that it shouldn't crash with a syntax error or return all rows (bypassing the filter).

    try:
        results = test_db.get_historical_performance(strategy_id=1, days=injection_payload)

        # If the injection succeeded (OR 1=1 was evaluated), it would return ALL 5 rows
        # If the injection failed (was parameterized), it should either return 0 rows
        # (because the modifier is invalid) or maybe just 1 row depending on how sqlite handles it
        assert len(results) < 5, "SQL Injection succeeded! The 'OR 1=1' condition was evaluated."

    except sqlite3.OperationalError as e:
        # A syntax error means the payload broke the query structure, which shouldn't happen
        # with proper parameterization.
        pytest.fail(f"Query execution failed due to potential SQL injection vulnerability: {e}")
