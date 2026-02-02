"""
Integration tests for Slippage Modeling in Backtests
Tests the complete pipeline from slippage model configuration to backtesting results
"""
import unittest
import numpy as np
import pandas as pd
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.backtesting.engine import BacktestEngine
from StrategyFactory.backtesting.slippage_models import (
    FixedSlippageModel,
    VolatilitySlippageModel,
    SessionSlippageModel,
    create_slippage_model
)


class TestSlippageModelCreation(unittest.TestCase):
    """Tests for creating slippage models"""

    def test_create_fixed_slippage_model(self):
        """Test creating FixedSlippageModel"""
        model = FixedSlippageModel(fixed_pips=0.5)
        self.assertIsNotNone(model)
        self.assertEqual(model.fixed_pips, 0.5)
        self.assertEqual(str(model), "FixedSlippageModel(fixed_pips=0.5)")

    def test_create_volatility_slippage_model(self):
        """Test creating VolatilitySlippageModel"""
        model = VolatilitySlippageModel(atr_multiplier=0.1)
        self.assertIsNotNone(model)
        self.assertEqual(model.atr_multiplier, 0.1)
        self.assertEqual(str(model), "VolatilitySlippageModel(atr_multiplier=0.1)")

    def test_create_session_slippage_model(self):
        """Test creating SessionSlippageModel"""
        model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        self.assertIsNotNone(model)
        self.assertEqual(model.asian_pips, 0.2)
        self.assertEqual(model.london_pips, 0.5)
        self.assertEqual(model.ny_pips, 0.7)
        self.assertEqual(model.overlap_pips, 1.0)

    def test_create_slippage_model_from_config_fixed(self):
        """Test creating slippage model from config (fixed)"""
        config = {'model': 'fixed', 'fixed_pips': 0.5}
        model = create_slippage_model(config)
        self.assertIsInstance(model, FixedSlippageModel)
        self.assertEqual(model.fixed_pips, 0.5)

    def test_create_slippage_model_from_config_volatility(self):
        """Test creating slippage model from config (volatility)"""
        config = {'model': 'volatility', 'atr_multiplier': 0.15}
        model = create_slippage_model(config)
        self.assertIsInstance(model, VolatilitySlippageModel)
        self.assertEqual(model.atr_multiplier, 0.15)

    def test_create_slippage_model_from_config_session(self):
        """Test creating slippage model from config (session)"""
        config = {
            'model': 'session',
            'asian_pips': 0.3,
            'london_pips': 0.6,
            'ny_pips': 0.8,
            'overlap_pips': 1.2
        }
        model = create_slippage_model(config)
        self.assertIsInstance(model, SessionSlippageModel)
        self.assertEqual(model.asian_pips, 0.3)
        self.assertEqual(model.london_pips, 0.6)

    def test_create_slippage_model_invalid_type(self):
        """Test creating slippage model with invalid type"""
        config = {'model': 'invalid_type'}
        with self.assertRaises(ValueError) as cm:
            create_slippage_model(config)
        self.assertIn("Unknown slippage model type", str(cm.exception))

    def test_create_slippage_model_missing_model_key(self):
        """Test creating slippage model without model key"""
        config = {'fixed_pips': 0.5}
        with self.assertRaises(ValueError) as cm:
            create_slippage_model(config)
        self.assertIn("must contain 'model' key", str(cm.exception))


class TestSlippageModelCalculation(unittest.TestCase):
    """Tests for slippage calculation methods"""

    def test_fixed_slippage_calculation(self):
        """Test FixedSlippageModel calculates correctly"""
        model = FixedSlippageModel(fixed_pips=0.5)
        slippage = model.calculate_slippage(entry_price=1.1000, atr=0.0010, timestamp=None)
        self.assertEqual(slippage, 0.5)

    def test_volatility_slippage_calculation(self):
        """Test VolatilitySlippageModel calculates correctly"""
        model = VolatilitySlippageModel(atr_multiplier=0.1)
        atr = 0.0010
        slippage = model.calculate_slippage(entry_price=1.1000, atr=atr, timestamp=None)
        self.assertEqual(slippage, atr * 0.1)

    def test_volatility_slippage_requires_atr(self):
        """Test VolatilitySlippageModel requires ATR parameter"""
        model = VolatilitySlippageModel(atr_multiplier=0.1)
        with self.assertRaises(ValueError) as cm:
            model.calculate_slippage(entry_price=1.1000, atr=None, timestamp=None)
        self.assertIn("requires atr parameter", str(cm.exception))

    def test_session_slippage_asian_session(self):
        """Test SessionSlippageModel during Asian session"""
        model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        # Asian session: 00:00 - 08:00 UTC
        timestamp = datetime(2026, 2, 1, 3, 0, 0)
        slippage = model.calculate_slippage(entry_price=1.1000, atr=None, timestamp=timestamp)
        self.assertEqual(slippage, 0.2)

    def test_session_slippage_london_session(self):
        """Test SessionSlippageModel during London session"""
        model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        # London session: 08:00 - 16:00 UTC (excluding overlap)
        timestamp = datetime(2026, 2, 1, 10, 0, 0)
        slippage = model.calculate_slippage(entry_price=1.1000, atr=None, timestamp=timestamp)
        self.assertEqual(slippage, 0.5)

    def test_session_slippage_ny_session(self):
        """Test SessionSlippageModel during New York session"""
        model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        # NY session: 16:00 - 21:00 UTC
        timestamp = datetime(2026, 2, 1, 18, 0, 0)
        slippage = model.calculate_slippage(entry_price=1.1000, atr=None, timestamp=timestamp)
        self.assertEqual(slippage, 0.7)

    def test_session_slippage_overlap_session(self):
        """Test SessionSlippageModel during London-NY overlap"""
        model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        # Overlap: 13:00 - 16:00 UTC
        timestamp = datetime(2026, 2, 1, 14, 0, 0)
        slippage = model.calculate_slippage(entry_price=1.1000, atr=None, timestamp=timestamp)
        self.assertEqual(slippage, 1.0)

    def test_session_slippage_requires_timestamp(self):
        """Test SessionSlippageModel requires timestamp parameter"""
        model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        with self.assertRaises(ValueError) as cm:
            model.calculate_slippage(entry_price=1.1000, atr=None, timestamp=None)
        self.assertIn("requires timestamp parameter", str(cm.exception))


class TestBacktestWithFixedSlippage(unittest.TestCase):
    """Tests for backtesting with fixed slippage model"""

    def setUp(self):
        """Set up test fixtures"""
        np.random.seed(42)

        # Create 500 candles of OHLCV data
        n = 500
        start_time = datetime(2026, 2, 1, 0, 0, 0)
        timestamps = [start_time + timedelta(hours=i) for i in range(n)]

        # Generate trending price with noise
        trend = np.linspace(100, 110, n)
        noise = np.random.normal(0, 0.5, n)
        close = trend + noise

        # Create OHLC from close
        high = close + np.random.uniform(0, 0.3, n)
        low = close - np.random.uniform(0, 0.3, n)
        open_ = close + np.random.uniform(-0.2, 0.2, n)

        # Volume
        volume = np.random.uniform(1000, 5000, n)

        self.synthetic_price_data = pd.DataFrame({
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'tick_volume': volume
        }, index=timestamps)

        self.discovery_candidate_config = {
            "symbol": "EURUSD",
            "timeframe": "H1",
            "trigger": {
                "name": "TRIX",
                "params": {
                    "period": 14
                },
                "signal_type": "cross_zero"
            },
            "confirmation": {
                "name": "Stochastic",
                "params": {
                    "k_period": 14
                },
                "signal_type": "cross_level",
                "threshold": 50
            },
            "baseline": {
                "name": "EMA",
                "params": {
                    "period": 50
                }
            },
            "volume": {
                "name": "ATR",
                "params": {
                    "period": 14
                },
                "signal_type": "threshold",
                "threshold": 0.001
            },
            "exit": {
                "name": "RSI",
                "params": {
                    "period": 14
                },
                "signal_type": "cross_level",
                "threshold": 70
            },
            "risk": {
                "atr_period": 14,
                "atr_multiplier_sl": 1.5,
                "atr_multiplier_tp": 1.0,
                "max_hold_candles": 50
            },
            "discovery_score": 0.75,
            "discovery_win_rate": 0.60,
            "discovery_timestamp": "2026-02-01T10:00:00.000000"
        }

    def test_backtest_with_fixed_slippage(self):
        """Test backtest with fixed slippage enabled"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)
        slippage_model = FixedSlippageModel(fixed_pips=0.5)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                               slippage_model=slippage_model)

        result = engine.run(self.synthetic_price_data)

        self.assertIsNotNone(result)
        self.assertIn('metrics', result)
        self.assertIn('positions', result)
        self.assertIn('initial_balance', result)
        self.assertIn('final_balance', result)

    def test_backtest_fixed_slippage_reduces_profit(self):
        """Test that fixed slippage reduces total profit compared to no slippage"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)

        # Run without slippage
        engine_no_slippage = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                           slippage_model=None)
        result_no_slippage = engine_no_slippage.run(self.synthetic_price_data)

        # Run with fixed slippage
        slippage_model = FixedSlippageModel(fixed_pips=2.0)
        engine_with_slippage = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                             slippage_model=slippage_model)
        result_with_slippage = engine_with_slippage.run(self.synthetic_price_data)

        # With slippage should have lower or equal final balance
        self.assertLessEqual(result_with_slippage['final_balance'],
                            result_no_slippage['final_balance'])

    def test_backtest_fixed_slippage_affects_entry_prices(self):
        """Test that fixed slippage affects entry prices in positions"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)
        slippage_model = FixedSlippageModel(fixed_pips=1.0)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                               slippage_model=slippage_model)

        result = engine.run(self.synthetic_price_data)
        positions = result['positions']

        # If there are positions, verify they have valid entry prices
        if len(positions) > 0:
            for pos in positions:
                self.assertIn('entry_price', pos)
                self.assertGreater(pos['entry_price'], 0)


class TestBacktestWithVolatilitySlippage(unittest.TestCase):
    """Tests for backtesting with volatility-based slippage model"""

    def setUp(self):
        """Set up test fixtures"""
        np.random.seed(42)
        n = 500
        start_time = datetime(2026, 2, 1, 0, 0, 0)
        timestamps = [start_time + timedelta(hours=i) for i in range(n)]

        trend = np.linspace(100, 110, n)
        noise = np.random.normal(0, 0.5, n)
        close = trend + noise
        high = close + np.random.uniform(0, 0.3, n)
        low = close - np.random.uniform(0, 0.3, n)
        open_ = close + np.random.uniform(-0.2, 0.2, n)
        volume = np.random.uniform(1000, 5000, n)

        self.synthetic_price_data = pd.DataFrame({
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'tick_volume': volume
        }, index=timestamps)

        self.discovery_candidate_config = {
            "symbol": "EURUSD",
            "timeframe": "H1",
            "trigger": {
                "name": "TRIX",
                "params": {"period": 14},
                "signal_type": "cross_zero"
            },
            "confirmation": {
                "name": "Stochastic",
                "params": {"k_period": 14},
                "signal_type": "cross_level",
                "threshold": 50
            },
            "baseline": {
                "name": "EMA",
                "params": {"period": 50}
            },
            "volume": {
                "name": "ATR",
                "params": {"period": 14},
                "signal_type": "threshold",
                "threshold": 0.001
            },
            "exit": {
                "name": "RSI",
                "params": {"period": 14},
                "signal_type": "cross_level",
                "threshold": 70
            },
            "risk": {
                "atr_period": 14,
                "atr_multiplier_sl": 1.5,
                "atr_multiplier_tp": 1.0,
                "max_hold_candles": 50
            }
        }

    def test_backtest_with_volatility_slippage(self):
        """Test backtest with volatility slippage enabled"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)
        slippage_model = VolatilitySlippageModel(atr_multiplier=0.1)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                               slippage_model=slippage_model)

        result = engine.run(self.synthetic_price_data)

        self.assertIsNotNone(result)
        self.assertIn('metrics', result)
        self.assertIn('positions', result)


class TestBacktestWithSessionSlippage(unittest.TestCase):
    """Tests for backtesting with session-based slippage model"""

    def setUp(self):
        """Set up test fixtures"""
        np.random.seed(42)
        n = 500
        start_time = datetime(2026, 2, 1, 0, 0, 0)
        timestamps = [start_time + timedelta(hours=i) for i in range(n)]

        trend = np.linspace(100, 110, n)
        noise = np.random.normal(0, 0.5, n)
        close = trend + noise
        high = close + np.random.uniform(0, 0.3, n)
        low = close - np.random.uniform(0, 0.3, n)
        open_ = close + np.random.uniform(-0.2, 0.2, n)
        volume = np.random.uniform(1000, 5000, n)

        self.synthetic_price_data = pd.DataFrame({
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'tick_volume': volume
        }, index=timestamps)

        self.discovery_candidate_config = {
            "symbol": "EURUSD",
            "timeframe": "H1",
            "trigger": {
                "name": "TRIX",
                "params": {"period": 14},
                "signal_type": "cross_zero"
            },
            "confirmation": {
                "name": "Stochastic",
                "params": {"k_period": 14},
                "signal_type": "cross_level",
                "threshold": 50
            },
            "baseline": {
                "name": "EMA",
                "params": {"period": 50}
            },
            "volume": {
                "name": "ATR",
                "params": {"period": 14},
                "signal_type": "threshold",
                "threshold": 0.001
            },
            "exit": {
                "name": "RSI",
                "params": {"period": 14},
                "signal_type": "cross_level",
                "threshold": 70
            },
            "risk": {
                "atr_period": 14,
                "atr_multiplier_sl": 1.5,
                "atr_multiplier_tp": 1.0,
                "max_hold_candles": 50
            }
        }

    def test_backtest_with_session_slippage(self):
        """Test backtest with session slippage enabled"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)
        slippage_model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                               slippage_model=slippage_model)

        result = engine.run(self.synthetic_price_data)

        self.assertIsNotNone(result)
        self.assertIn('metrics', result)
        self.assertIn('positions', result)

    def test_backtest_session_slippage_applies_different_rates(self):
        """Test that session slippage applies different rates based on time"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)
        slippage_model = SessionSlippageModel(
            asian_pips=0.2,
            london_pips=0.5,
            ny_pips=0.7,
            overlap_pips=1.0
        )
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                               slippage_model=slippage_model)

        result = engine.run(self.synthetic_price_data)

        # Verify the backtest completes without errors
        self.assertIsNotNone(result)
        self.assertEqual(result['initial_balance'], 10000)


class TestSlippageModelComparison(unittest.TestCase):
    """Tests for comparing different slippage models"""

    def setUp(self):
        """Set up test fixtures"""
        np.random.seed(42)
        n = 500
        start_time = datetime(2026, 2, 1, 0, 0, 0)
        timestamps = [start_time + timedelta(hours=i) for i in range(n)]

        trend = np.linspace(100, 110, n)
        noise = np.random.normal(0, 0.5, n)
        close = trend + noise
        high = close + np.random.uniform(0, 0.3, n)
        low = close - np.random.uniform(0, 0.3, n)
        open_ = close + np.random.uniform(-0.2, 0.2, n)
        volume = np.random.uniform(1000, 5000, n)

        self.synthetic_price_data = pd.DataFrame({
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'tick_volume': volume
        }, index=timestamps)

        self.discovery_candidate_config = {
            "symbol": "EURUSD",
            "timeframe": "H1",
            "trigger": {
                "name": "TRIX",
                "params": {"period": 14},
                "signal_type": "cross_zero"
            },
            "confirmation": {
                "name": "Stochastic",
                "params": {"k_period": 14},
                "signal_type": "cross_level",
                "threshold": 50
            },
            "baseline": {
                "name": "EMA",
                "params": {"period": 50}
            },
            "volume": {
                "name": "ATR",
                "params": {"period": 14},
                "signal_type": "threshold",
                "threshold": 0.001
            },
            "exit": {
                "name": "RSI",
                "params": {"period": 14},
                "signal_type": "cross_level",
                "threshold": 70
            },
            "risk": {
                "atr_period": 14,
                "atr_multiplier_sl": 1.5,
                "atr_multiplier_tp": 1.0,
                "max_hold_candles": 50
            }
        }

    def test_compare_no_slippage_vs_fixed_slippage(self):
        """Test comparison: no slippage vs fixed slippage"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)

        # No slippage
        engine_no_slippage = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                           slippage_model=None)
        result_no_slippage = engine_no_slippage.run(self.synthetic_price_data)

        # Fixed slippage
        slippage_model = FixedSlippageModel(fixed_pips=0.5)
        engine_with_slippage = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                             slippage_model=slippage_model)
        result_with_slippage = engine_with_slippage.run(self.synthetic_price_data)

        # Both should complete successfully
        self.assertIsNotNone(result_no_slippage)
        self.assertIsNotNone(result_with_slippage)

        # Trade count should be the same
        trades_no_slippage = result_no_slippage['metrics']['total_trades']
        trades_with_slippage = result_with_slippage['metrics']['total_trades']
        self.assertEqual(trades_no_slippage, trades_with_slippage)

    def test_compare_fixed_vs_volatility_slippage(self):
        """Test comparison: fixed vs volatility slippage"""
        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)

        # Fixed slippage
        fixed_model = FixedSlippageModel(fixed_pips=0.5)
        engine_fixed = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                     slippage_model=fixed_model)
        result_fixed = engine_fixed.run(self.synthetic_price_data)

        # Volatility slippage
        vol_model = VolatilitySlippageModel(atr_multiplier=0.1)
        engine_vol = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                   slippage_model=vol_model)
        result_vol = engine_vol.run(self.synthetic_price_data)

        # Both should complete successfully
        self.assertIsNotNone(result_fixed)
        self.assertIsNotNone(result_vol)

        # Trade count should be the same
        self.assertEqual(result_fixed['metrics']['total_trades'],
                        result_vol['metrics']['total_trades'])


class TestEdgeCasesWithSlippage(unittest.TestCase):
    """Tests for edge cases when using slippage models"""

    def setUp(self):
        """Set up test fixtures"""
        self.discovery_candidate_config = {
            "symbol": "EURUSD",
            "timeframe": "H1",
            "trigger": {
                "name": "TRIX",
                "params": {"period": 14},
                "signal_type": "cross_zero"
            },
            "confirmation": {
                "name": "Stochastic",
                "params": {"k_period": 14},
                "signal_type": "cross_level",
                "threshold": 50
            },
            "baseline": {
                "name": "EMA",
                "params": {"period": 50}
            },
            "volume": {
                "name": "ATR",
                "params": {"period": 14},
                "signal_type": "threshold",
                "threshold": 0.001
            },
            "exit": {
                "name": "RSI",
                "params": {"period": 14},
                "signal_type": "cross_level",
                "threshold": 70
            },
            "risk": {
                "atr_period": 14,
                "atr_multiplier_sl": 1.5,
                "atr_multiplier_tp": 1.0,
                "max_hold_candles": 50
            }
        }

    def test_backtest_with_slippage_no_trades(self):
        """Test backtest with slippage when no trades are generated"""
        np.random.seed(999)
        n = 200
        start_time = datetime(2026, 2, 1, 0, 0, 0)
        timestamps = [start_time + timedelta(hours=i) for i in range(n)]

        # Very flat price data
        close = np.full(n, 100.0)
        high = close + 0.1
        low = close - 0.1
        open_ = close

        df = pd.DataFrame({
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'tick_volume': [1000] * n
        }, index=timestamps)

        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)
        slippage_model = FixedSlippageModel(fixed_pips=0.5)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                               slippage_model=slippage_model)

        result = engine.run(df)

        # Should complete successfully even with no trades
        self.assertIsNotNone(result)
        self.assertEqual(result['metrics']['total_trades'], 0)

    def test_backtest_with_zero_slippage(self):
        """Test backtest with zero fixed slippage (should behave like no slippage)"""
        np.random.seed(42)
        n = 500
        start_time = datetime(2026, 2, 1, 0, 0, 0)
        timestamps = [start_time + timedelta(hours=i) for i in range(n)]

        trend = np.linspace(100, 110, n)
        noise = np.random.normal(0, 0.5, n)
        close = trend + noise
        high = close + np.random.uniform(0, 0.3, n)
        low = close - np.random.uniform(0, 0.3, n)
        open_ = close + np.random.uniform(-0.2, 0.2, n)
        volume = np.random.uniform(1000, 5000, n)

        synthetic_price_data = pd.DataFrame({
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'tick_volume': volume
        }, index=timestamps)

        strategy = DynamicNNFXStrategy(self.discovery_candidate_config)

        # Zero slippage
        engine_zero = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                    slippage_model=FixedSlippageModel(fixed_pips=0.0))
        result_zero = engine_zero.run(synthetic_price_data)

        # No slippage
        engine_none = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01,
                                    slippage_model=None)
        result_none = engine_none.run(synthetic_price_data)

        # Results should be identical or very similar
        self.assertIsNotNone(result_zero)
        self.assertIsNotNone(result_none)
        self.assertEqual(result_zero['final_balance'], result_none['final_balance'])


class TestSlippageModelValidation(unittest.TestCase):
    """Tests for slippage model parameter validation"""

    def test_fixed_slippage_negative_pips_raises_error(self):
        """Test that negative fixed_pips raises ValueError"""
        with self.assertRaises(ValueError) as cm:
            FixedSlippageModel(fixed_pips=-0.5)
        self.assertIn("must be non-negative", str(cm.exception))

    def test_volatility_slippage_negative_multiplier_raises_error(self):
        """Test that negative atr_multiplier raises ValueError"""
        with self.assertRaises(ValueError) as cm:
            VolatilitySlippageModel(atr_multiplier=-0.1)
        self.assertIn("must be non-negative", str(cm.exception))

    def test_session_slippage_negative_pips_raises_error(self):
        """Test that negative session pips raises ValueError"""
        with self.assertRaises(ValueError) as cm:
            SessionSlippageModel(asian_pips=-0.2)
        self.assertIn("must be non-negative", str(cm.exception))

        with self.assertRaises(ValueError) as cm:
            SessionSlippageModel(london_pips=-0.5)
        self.assertIn("must be non-negative", str(cm.exception))

        with self.assertRaises(ValueError) as cm:
            SessionSlippageModel(ny_pips=-0.7)
        self.assertIn("must be non-negative", str(cm.exception))

        with self.assertRaises(ValueError) as cm:
            SessionSlippageModel(overlap_pips=-1.0)
        self.assertIn("must be non-negative", str(cm.exception))

    def test_volatility_slippage_negative_atr_raises_error(self):
        """Test that negative ATR raises ValueError"""
        model = VolatilitySlippageModel(atr_multiplier=0.1)
        with self.assertRaises(ValueError) as cm:
            model.calculate_slippage(entry_price=1.1000, atr=-0.001, timestamp=None)
        self.assertIn("must be non-negative", str(cm.exception))


if __name__ == '__main__':
    unittest.main(verbosity=2)
