import pytest
from unittest.mock import MagicMock, patch
from DiscoveryEngine.database.performance_db import StrategyPerformanceDB

class TestPerformanceDbInjection:
    def test_get_historical_performance_sql_injection_days(self):
        """
        Verify that the 'days' parameter in get_historical_performance is safe from SQL injection
        by confirming it rejects non-integer strings or is safely cast.
        """
        db = StrategyPerformanceDB(":memory:")

        # We mock the internal cursor so we don't need a real DB connection
        db.conn = MagicMock()
        db.cursor = MagicMock()

        # The function should throw a ValueError when trying to cast a malicious string to int
        malicious_input = "90' OR 1=1; --"

        with patch('DiscoveryEngine.database.performance_db.logger') as mock_logger:
            # We expect the exception to be caught and logged by the try/except block in the method
            # and it should return an empty list
            result = db.get_historical_performance(strategy_id=1, days=malicious_input)

            # The method returns [] on exception
            assert result == []

            # Verify the error was logged
            mock_logger.error.assert_called_once()
            log_msg = mock_logger.error.call_args[0][0]
            assert "Failed to get historical performance" in log_msg
            assert "invalid literal for int() with base 10" in log_msg or "malicious_input" in str(malicious_input)

    def test_get_historical_performance_valid_days(self):
        """
        Verify that the 'days' parameter in get_historical_performance works correctly
        with a valid integer or string integer.
        """
        db = StrategyPerformanceDB(":memory:")
        db.conn = MagicMock()
        db.cursor = MagicMock()

        # Setup mock cursor description and fetchall
        db.cursor.description = [("id",), ("strategy_id",), ("snapshot_date",)]
        db.cursor.fetchall.return_value = [
            (1, 1, "2023-01-01")
        ]

        # String integer should work
        result = db.get_historical_performance(strategy_id=1, days="30")

        assert len(result) == 1
        assert result[0]["strategy_id"] == 1

        # Verify the execute call used parameterization
        execute_args = db.cursor.execute.call_args[0]
        query = execute_args[0]
        params = execute_args[1]

        assert "date('now', ?)" in query
        assert params == (1, "-30 days")
