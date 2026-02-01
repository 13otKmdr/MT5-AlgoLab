"""
Unit tests for DiscoveryEngine/logic/nnfx_validation.py

Tests the NNFXValidator class which implements:
- One-Candle Rule for signal alignment
- Bridge Too Far Rule for stale signals
- Baseline cross detection
- Trade simulation with split exits
- Interleaved metrics calculation
"""
import pytest
import numpy as np
import pandas as pd
from DiscoveryEngine.logic.nnfx_validation import NNFXValidator, TradeResult, _ffill_numpy_1d


class TestFFillNumpy1D:
    """Tests for the _ffill_numpy_1d helper function"""

    def test_forward_fill_simple_gaps(self):
        """Test forward fill with simple NaN gaps"""
        arr = np.array([1.0, np.nan, np.nan, 4.0, np.nan, 6.0])
        result = _ffill_numpy_1d(arr)
        expected = np.array([1.0, 1.0, 1.0, 4.0, 4.0, 6.0])
        np.testing.assert_array_equal(result, expected)

    def test_forward_fill_leading_nans(self):
        """Test forward fill with leading NaNs"""
        arr = np.array([np.nan, np.nan, 3.0, 4.0, np.nan])
        result = _ffill_numpy_1d(arr)
        # Leading NaNs remain NaN (no value to forward fill)
        assert result[0] != result[0]  # NaN check
        assert result[1] != result[1]
        assert result[2] == 3.0

    def test_forward_fill_all_nans(self):
        """Test forward fill with all NaNs"""
        arr = np.array([np.nan, np.nan, np.nan])
        result = _ffill_numpy_1d(arr)
        np.testing.assert_array_equal(result, arr)

    def test_forward_fill_no_nans(self):
        """Test forward fill with no NaNs"""
        arr = np.array([1.0, 2.0, 3.0, 4.0])
        result = _ffill_numpy_1d(arr)
        np.testing.assert_array_equal(result, arr)


class TestAlignData:
    """Tests for NNFXValidator.align_data method"""

    def test_align_dict_without_time(self):
        """Test aligning dict without time column"""
        validator = NNFXValidator()
        data = {
            'close': np.array([1.0, np.nan, 3.0, 4.0]),
            'high': np.array([2.0, 3.0, np.nan, 5.0])
        }
        result = validator.align_data(data)
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2  # Only 2 rows without NaN
        assert 'close' in result.columns
        assert 'high' in result.columns

    def test_align_dict_with_time(self):
        """Test aligning dict with time column"""
        validator = NNFXValidator()
        data = {
            'time': pd.date_range('2026-01-01', periods=4),
            'close': np.array([1.0, np.nan, 3.0, 4.0])
        }
        result = validator.align_data(data)
        assert isinstance(result, pd.DataFrame)
        assert result.index.name == 'time'
        assert len(result) == 3  # ffill then dropna

    def test_align_dataframe_input(self):
        """Test aligning DataFrame input"""
        validator = NNFXValidator()
        df = pd.DataFrame({
            'close': [1.0, np.nan, 3.0, 4.0],
            'high': [2.0, 3.0, np.nan, 5.0]
        })
        result = validator.align_data(df)
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2


class TestAlignDataNumpy:
    """Tests for NNFXValidator.align_data_numpy method"""

    def test_align_numpy_arrays(self):
        """Test aligning numpy arrays"""
        validator = NNFXValidator()
        data = {
            'close': np.array([1.0, np.nan, 3.0, 4.0]),
            'high': np.array([2.0, 3.0, np.nan, 5.0])
        }
        result = validator.align_data_numpy(data)
        assert 'close' in result
        assert 'high' in result
        assert len(result['close']) == 2  # Only 2 valid rows

    def test_align_with_pandas_series(self):
        """Test aligning pandas Series inputs"""
        validator = NNFXValidator()
        data = {
            'close': pd.Series([1.0, np.nan, 3.0, 4.0]),
            'high': pd.Series([2.0, 3.0, np.nan, 5.0])
        }
        result = validator.align_data_numpy(data)
        assert isinstance(result['close'], np.ndarray)
        assert isinstance(result['high'], np.ndarray)

    def test_align_non_float_arrays_unchanged(self):
        """Test that non-float arrays are not modified"""
        validator = NNFXValidator()
        data = {
            'signals': np.array([0, 1, 0, -1]),
            'close': np.array([1.0, 2.0, 3.0, 4.0])
        }
        result = validator.align_data_numpy(data)
        np.testing.assert_array_equal(result['signals'], data['signals'])


class TestOneCandleRule:
    """Tests for NNFXValidator.apply_one_candle_rule method"""

    def test_immediate_alignment_entry(self):
        """Test entry when C2 and Volume are immediately aligned"""
        validator = NNFXValidator()
        c1_signals = np.array([0, 1, 0, 0, 0])
        c2_aligned = np.array([False, True, False, False, False])
        vol_aligned = np.array([False, True, False, False, False])

        result = validator.apply_one_candle_rule(c1_signals, c2_aligned, vol_aligned, grace_period=1)
        assert result[1] == 1  # Signal at index 1

    def test_delayed_entry_within_grace_period(self):
        """Test delayed entry when alignment happens within grace period"""
        validator = NNFXValidator()
        c1_signals = np.array([0, 1, 0, 0, 0])
        c2_aligned = np.array([False, False, True, False, False])
        vol_aligned = np.array([False, False, True, False, False])

        result = validator.apply_one_candle_rule(c1_signals, c2_aligned, vol_aligned, grace_period=2)
        assert result[2] == 1  # Delayed signal at index 2

    def test_no_entry_beyond_grace_period(self):
        """Test no entry when alignment is beyond grace period"""
        validator = NNFXValidator()
        c1_signals = np.array([0, 1, 0, 0, 0])
        c2_aligned = np.array([False, False, False, False, True])
        vol_aligned = np.array([False, False, False, False, True])

        result = validator.apply_one_candle_rule(c1_signals, c2_aligned, vol_aligned, grace_period=2)
        # Signal at index 4 is too far (distance 3 > grace_period 2)
        # But since we're looking forward from index 1, index 4 is distance 3
        # So no signal should be generated
        assert result[4] == 0

    def test_partial_c2_alignment_blocks_entry(self):
        """Test that missing C2 alignment blocks entry"""
        validator = NNFXValidator()
        c1_signals = np.array([0, 1, 0, 0, 0])
        c2_aligned = np.array([False, False, False, False, False])
        vol_aligned = np.array([False, True, False, False, False])

        result = validator.apply_one_candle_rule(c1_signals, c2_aligned, vol_aligned, grace_period=2)
        assert np.sum(result) == 0  # No signals


class TestDetectBaselineCross:
    """Tests for NNFXValidator.detect_baseline_cross method"""

    def test_bullish_cross_detection(self):
        """Test bullish cross (price crosses above baseline)"""
        validator = NNFXValidator()
        price = np.array([100, 101, 102, 103])
        baseline = np.array([102, 102, 101, 100])

        result = validator.detect_baseline_cross(price, baseline)
        # Cross happens at index 2 (price 102 > baseline 101, was below before)
        assert result[2] == 1

    def test_bearish_cross_detection(self):
        """Test bearish cross (price crosses below baseline)"""
        validator = NNFXValidator()
        price = np.array([105, 103, 101, 99])
        baseline = np.array([100, 100, 101, 101])

        result = validator.detect_baseline_cross(price, baseline)
        # Cross happens at index where price goes from above to below
        assert result[2] == -1

    def test_no_cross_when_price_stays_above(self):
        """Test no cross when price stays above baseline"""
        validator = NNFXValidator()
        price = np.array([105, 106, 107, 108])
        baseline = np.array([100, 100, 100, 100])

        result = validator.detect_baseline_cross(price, baseline)
        assert np.sum(result) == 0  # No crosses

    def test_no_cross_when_price_stays_below(self):
        """Test no cross when price stays below baseline"""
        validator = NNFXValidator()
        price = np.array([95, 96, 97, 98])
        baseline = np.array([100, 100, 100, 100])

        result = validator.detect_baseline_cross(price, baseline)
        assert np.sum(result) == 0  # No crosses


class TestApplyBridgeTooFar:
    """Tests for NNFXValidator.apply_bridge_too_far method"""

    def test_filters_stale_long_signal(self):
        """Test filtering stale long signal (C1 held too long before baseline cross)"""
        validator = NNFXValidator()
        signals = np.array([0, 0, 0, 0, 0, 0, 0, 1])
        c1_buffer = np.array([1, 1, 1, 1, 1, 1, 1, 1])  # C1 bullish for 7+ candles
        baseline_cross = np.array([0, 0, 0, 0, 0, 0, 0, 1])  # Bullish cross at index 7

        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        assert result[7] == 0  # Signal filtered out

    def test_allows_fresh_long_signal(self):
        """Test allowing fresh long signal (C1 just turned bullish)"""
        validator = NNFXValidator()
        signals = np.array([0, 0, 0, 0, 0, 0, 0, 1])
        c1_buffer = np.array([0, 0, 0, 0, 0, -1, 0, 1])  # C1 just turned bullish
        baseline_cross = np.array([0, 0, 0, 0, 0, 0, 0, 1])

        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        assert result[7] == 1  # Signal allowed

    def test_filters_stale_short_signal(self):
        """Test filtering stale short signal"""
        validator = NNFXValidator()
        signals = np.array([0, 0, 0, 0, 0, 0, 0, -1])
        c1_buffer = np.array([-1, -1, -1, -1, -1, -1, -1, -1])
        baseline_cross = np.array([0, 0, 0, 0, 0, 0, 0, -1])

        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        assert result[7] == 0  # Signal filtered out

    def test_no_baseline_cross_no_filter(self):
        """Test no filtering when there's no baseline cross"""
        validator = NNFXValidator()
        signals = np.array([0, 0, 1, 0, 0])
        c1_buffer = np.array([1, 1, 1, 1, 1])
        baseline_cross = np.array([0, 0, 0, 0, 0])

        result = validator.apply_bridge_too_far(signals, c1_buffer, baseline_cross, threshold=7)
        assert result[2] == 1  # Signal unchanged


class TestGenerateSignals:
    """Tests for NNFXValidator.generate_signals method"""

    def test_generates_buy_signals(self):
        """Test generating buy signals when all conditions align"""
        validator = NNFXValidator()
        data = {
            'trigger': np.array([0, 1, 0, 2, 0]),
            'confirm': np.array([0, 1, 0, 1, 0]),
            'baseline': np.array([100, 100, 100, 100, 100]),
            'volume': np.array([0, 1, 0, 1, 0]),
            'close': np.array([99, 101, 99, 102, 99])
        }

        result = validator.generate_signals(data, {})
        # Index 1: trigger>0, confirm>0, close>baseline, vol>0 -> BUY
        assert result[1] == 1

    def test_generates_sell_signals(self):
        """Test generating sell signals when all conditions align"""
        validator = NNFXValidator()
        data = {
            'trigger': np.array([0, -1, 0, -2, 0]),
            'confirm': np.array([0, -1, 0, -1, 0]),
            'baseline': np.array([100, 100, 100, 100, 100]),
            'volume': np.array([0, 1, 0, 1, 0]),
            'close': np.array([101, 99, 101, 98, 101])
        }

        result = validator.generate_signals(data, {})
        # Index 1: trigger<0, confirm<0, close<baseline, vol>0 -> SELL
        assert result[1] == -1

    def test_no_signal_when_volume_zero(self):
        """Test no signal when volume is zero"""
        validator = NNFXValidator()
        data = {
            'trigger': np.array([0, 1, 0]),
            'confirm': np.array([0, 1, 0]),
            'baseline': np.array([100, 100, 100]),
            'volume': np.array([0, 0, 0]),  # Zero volume
            'close': np.array([99, 101, 99])
        }

        result = validator.generate_signals(data, {})
        assert np.sum(result) == 0  # No signals


class TestCalculateMetrics:
    """Tests for NNFXValidator.calculate_metrics method"""

    def test_empty_trades_list(self):
        """Test metrics with empty trade list"""
        validator = NNFXValidator()
        result = validator.calculate_metrics([])

        assert result['total_trades'] == 0
        assert result['win_rate'] == 0
        assert result['total_pips'] == 0

    def test_all_winning_trades(self):
        """Test metrics with all winning trades"""
        validator = NNFXValidator()
        trades = [
            TradeResult(entry_index=0, entry_time=pd.Timestamp('2026-01-01'),
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       tp1_hit=True, tp1_pips=5.0, runner_closed=True, runner_pips=10.0,
                       total_pips=7.5),
            TradeResult(entry_index=10, entry_time=pd.Timestamp('2026-01-02'),
                       entry_price=100.0, direction=-1, sl_price=105.0, tp1_price=95.0,
                       tp1_hit=True, tp1_pips=5.0, runner_closed=True, runner_pips=8.0,
                       total_pips=6.5)
        ]

        result = validator.calculate_metrics(trades)
        assert result['total_trades'] == 2
        assert result['win_rate'] == 1.0  # 100%
        assert result['total_pips'] == 14.0

    def test_mixed_wins_and_losses(self):
        """Test metrics with mixed wins and losses"""
        validator = NNFXValidator()
        trades = [
            TradeResult(entry_index=0, entry_time=pd.Timestamp('2026-01-01'),
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       tp1_hit=True, tp1_pips=5.0, runner_closed=True, runner_pips=3.0,
                       total_pips=4.0),
            TradeResult(entry_index=10, entry_time=pd.Timestamp('2026-01-02'),
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       tp1_hit=False, runner_closed=True, runner_pips=-2.0,
                       total_pips=-2.0)
        ]

        result = validator.calculate_metrics(trades)
        assert result['total_trades'] == 2
        assert result['win_rate'] == 0.5  # 50%
        assert result['wins'] == 1
        assert result['losses'] == 1


class TestCalculateInterleavedMetrics:
    """Tests for NNFXValidator.calculate_interleaved_metrics method"""

    def test_separates_is_and_oos_trades(self):
        """Test separating in-sample and out-of-sample trades by month"""
        validator = NNFXValidator()
        trades = [
            TradeResult(entry_index=0, entry_time=pd.Timestamp('2026-01-15'),  # Odd month - IS
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       total_pips=5.0),
            TradeResult(entry_index=10, entry_time=pd.Timestamp('2026-02-15'),  # Even month - OOS
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       total_pips=3.0)
        ]

        result = validator.calculate_interleaved_metrics(trades)
        assert result['is_metrics']['total_trades'] == 1
        assert result['oos_metrics']['total_trades'] == 1

    def test_robustness_score_calculation(self):
        """Test robustness score calculation"""
        validator = NNFXValidator()
        trades = [
            TradeResult(entry_index=0, entry_time=pd.Timestamp('2026-01-15'),
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       total_pips=5.0),
            TradeResult(entry_index=10, entry_time=pd.Timestamp('2026-02-15'),
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       total_pips=4.0)
        ]

        result = validator.calculate_interleaved_metrics(trades)
        # IS win rate = 100%, OOS win rate = 100%, variation = 0
        assert result['robustness_score'] == 1.0
        assert result['passed'] == True

    def test_passed_criteria(self):
        """Test the criteria for passing interleaved validation"""
        validator = NNFXValidator()
        trades = [
            TradeResult(entry_index=0, entry_time=pd.Timestamp('2026-01-15'),
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       total_pips=5.0),
            TradeResult(entry_index=10, entry_time=pd.Timestamp('2026-02-15'),
                       entry_price=100.0, direction=1, sl_price=95.0, tp1_price=105.0,
                       total_pips=3.0)
        ]

        result = validator.calculate_interleaved_metrics(trades)
        assert result['passed'] == True

    def test_empty_trades_returns_zero_metrics(self):
        """Test interleaved metrics with empty trade list"""
        validator = NNFXValidator()
        result = validator.calculate_interleaved_metrics([])

        assert result['is_metrics']['win_rate'] == 0
        assert result['oos_metrics']['win_rate'] == 0
        assert result['robustness_score'] == 0
        assert result['passed'] == False
