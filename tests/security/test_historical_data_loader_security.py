
import pytest
import os
import pandas as pd
from DiscoveryEngine.bridge.historical_data_loader import HistoricalDataLoader

class TestHistoricalDataLoaderSecurity:

    @pytest.fixture
    def loader(self, tmp_path):
        # Create a temporary directory for data
        data_dir = tmp_path / "data" / "historical"
        data_dir.mkdir(parents=True)
        return HistoricalDataLoader(str(data_dir))

    def test_path_traversal_prevention_load_csv(self, loader):
        """Test that load_csv prevents path traversal characters"""

        # Test 1: Directory traversal via symbol
        with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
            loader.load_csv("../secret", "H1")

        with pytest.raises(ValueError, match="Path traversal attempt"):
            loader.load_csv("..", "H1")

        # Test 2: Separators in symbol
        with pytest.raises(ValueError, match="Invalid characters"):
            loader.load_csv("folder/file", "H1")

        # Test 3: Traversal via timeframe
        with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
            loader.load_csv("EURUSD", "../H1")

        with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
            loader.load_csv("EURUSD", "H1/../../secret")

    def test_path_traversal_prevention_extend_mt5(self, loader):
        """Test that extend_mt5_data prevents path traversal"""
        df = pd.DataFrame() # Empty DF

        with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
            loader.extend_mt5_data(df, "../secret", "H1")

        with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
            loader.extend_mt5_data(df, "EURUSD", "../H1")

    def test_reproduction_scenario(self, loader):
        """Verify the specific reproduction scenario is blocked"""
        # The specific exploit found: symbol="." and timeframe="../secret"

        # Note: "." might be valid if checking strictly for separators/traversal,
        # but timeframe having "../" should trigger.

        with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
            loader.load_csv(".", "../secret_traversal")

    def test_valid_inputs_allowed(self, loader):
        """Ensure valid inputs are still allowed"""
        # Should not raise exception (return None because file doesn't exist)
        assert loader.load_csv("EURUSD", "H1") is None
        assert loader.load_csv("BTCUSD", "D1") is None
        # Symbol with dots (like FTMO tickers) should be allowed if they don't form traversal
        assert loader.load_csv("XAUG26.sim", "H1") is None
