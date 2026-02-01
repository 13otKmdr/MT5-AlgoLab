"""
Unit tests for WalkForwardAnalyzer
Tests walk-forward window generation, data splitting, and metric aggregation
"""
import numpy as np
import pandas as pd
import pytest
from StrategyFactory.backtesting.walk_forward import WalkForwardAnalyzer


def test_walk_forward_initialization():
    """Verify WalkForwardAnalyzer initializes with correct parameters."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=500,
        test_size_bars=200,
        step_bars=100,
        min_windows=3
    )

    assert analyzer.train_size_bars == 500
    assert analyzer.test_size_bars == 200
    assert analyzer.step_bars == 100
    assert analyzer.min_windows == 3


def test_walk_forward_initialization_invalid_params():
    """Verify WalkForwardAnalyzer rejects invalid parameters."""
    with pytest.raises(ValueError, match="train_size_bars must be positive"):
        WalkForwardAnalyzer(train_size_bars=0)

    with pytest.raises(ValueError, match="test_size_bars must be positive"):
        WalkForwardAnalyzer(test_size_bars=-10)

    with pytest.raises(ValueError, match="step_bars must be positive"):
        WalkForwardAnalyzer(step_bars=0)

    with pytest.raises(ValueError, match="min_windows must be at least 1"):
        WalkForwardAnalyzer(min_windows=0)


def test_generate_windows_basic():
    """Verify basic window generation produces correct indices."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=100,
        test_size_bars=50,
        step_bars=50,
        min_windows=2
    )

    # 1000 bars should generate multiple windows
    windows = analyzer.generate_windows(1000)

    assert len(windows) > 0

    # Check first window
    first_window = windows[0]
    assert first_window['train_start'] == 0
    assert first_window['train_end'] == 100
    assert first_window['test_start'] == 100
    assert first_window['test_end'] == 150
    assert first_window['window_id'] == 0

    # Check second window (stepped by 50)
    second_window = windows[1]
    assert second_window['train_start'] == 50
    assert second_window['train_end'] == 150
    assert second_window['test_start'] == 150
    assert second_window['test_end'] == 200
    assert second_window['window_id'] == 1


def test_generate_windows_insufficient_data():
    """Verify window generation returns empty list for insufficient data."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=500,
        test_size_bars=200,
        step_bars=100,
        min_windows=2
    )

    # Less than train + test size
    windows = analyzer.generate_windows(600)
    assert len(windows) == 0


def test_generate_windows_exactly_minimum():
    """Verify window generation when data equals minimum required."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=100,
        test_size_bars=50,
        step_bars=50,
        min_windows=1
    )

    # Exactly enough for one window
    windows = analyzer.generate_windows(150)
    assert len(windows) == 1


def test_validate_data_sufficiency_sufficient():
    """Verify data sufficiency validation with sufficient data."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=100,
        test_size_bars=50,
        step_bars=50,
        min_windows=2
    )

    is_sufficient, message = analyzer.validate_data_sufficiency(1000)

    assert is_sufficient is True
    assert "Sufficient data" in message


def test_validate_data_sufficiency_insufficient_bars():
    """Verify data sufficiency validation with insufficient bars."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=500,
        test_size_bars=200,
        step_bars=100,
        min_windows=2
    )

    is_sufficient, message = analyzer.validate_data_sufficiency(600)

    assert is_sufficient is False
    assert "Insufficient data" in message
    assert "600 bars" in message


def test_validate_data_sufficiency_insufficient_windows():
    """Verify data sufficiency validation with insufficient windows."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=100,
        test_size_bars=50,
        step_bars=100,  # Large step reduces window count
        min_windows=5
    )

    # 400 bars will only generate 2-3 windows
    is_sufficient, message = analyzer.validate_data_sufficiency(400)

    assert is_sufficient is False
    assert "Insufficient windows" in message


def test_split_data():
    """Verify data splitting creates correct train/test partitions."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=100,
        test_size_bars=50,
        step_bars=50,
        min_windows=2
    )

    # Create sample data
    data = pd.DataFrame({
        'close': np.arange(200.0),
        'volume': np.arange(200)
    })

    window = {
        'train_start': 0,
        'train_end': 100,
        'test_start': 100,
        'test_end': 150
    }

    train_data, test_data = analyzer.split_data(data, window)

    # Verify train data
    assert len(train_data) == 100
    assert train_data['close'].iloc[0] == 0.0
    assert train_data['close'].iloc[-1] == 99.0

    # Verify test data
    assert len(test_data) == 50
    assert test_data['close'].iloc[0] == 100.0
    assert test_data['close'].iloc[-1] == 149.0

    # Verify no overlap
    assert train_data.index[-1] < test_data.index[0]


def test_calculate_aggregate_metrics_empty():
    """Verify aggregate metrics with empty results returns zeros."""
    analyzer = WalkForwardAnalyzer()

    metrics = analyzer.calculate_aggregate_metrics([])

    assert metrics['num_windows'] == 0
    assert metrics['avg_profit'] == 0.0
    assert metrics['avg_win_rate'] == 0.0
    assert metrics['profitable_windows'] == 0
    assert metrics['profitable_window_pct'] == 0.0


def test_calculate_aggregate_metrics_basic():
    """Verify aggregate metrics calculation with sample data."""
    analyzer = WalkForwardAnalyzer()

    window_results = [
        {
            'test_metrics': {
                'total_profit': 1000.0,
                'win_rate': 0.60
            }
        },
        {
            'test_metrics': {
                'total_profit': -200.0,
                'win_rate': 0.45
            }
        },
        {
            'test_metrics': {
                'total_profit': 500.0,
                'win_rate': 0.55
            }
        }
    ]

    metrics = analyzer.calculate_aggregate_metrics(window_results)

    assert metrics['num_windows'] == 3
    assert metrics['avg_profit'] == pytest.approx(433.33, rel=1e-2)  # (1000 - 200 + 500) / 3
    assert metrics['total_profit'] == pytest.approx(1300.0)
    assert metrics['avg_win_rate'] == pytest.approx(0.533, rel=1e-2)  # (0.60 + 0.45 + 0.55) / 3
    assert metrics['profitable_windows'] == 2  # 2 windows with profit > 0
    assert metrics['profitable_window_pct'] == pytest.approx(0.667, rel=1e-2)  # 2/3
    assert metrics['best_window_profit'] == 1000.0
    assert metrics['worst_window_profit'] == -200.0


def test_calculate_aggregate_metrics_missing_metrics():
    """Verify aggregate metrics handles missing metrics gracefully."""
    analyzer = WalkForwardAnalyzer()

    window_results = [
        {
            'test_metrics': {
                'total_profit': 1000.0,
                'win_rate': 0.60
            }
        },
        {
            # Missing test_metrics
        },
        {
            'test_metrics': {
                'total_profit': 500.0,
                'win_rate': 0.55
            }
        }
    ]

    metrics = analyzer.calculate_aggregate_metrics(window_results)

    # Should only count windows with valid metrics
    assert metrics['num_windows'] == 3  # All windows counted
    assert metrics['avg_profit'] == pytest.approx(750.0)  # (1000 + 500) / 2 valid
    assert metrics['avg_win_rate'] == pytest.approx(0.575)  # (0.60 + 0.55) / 2


def test_detect_degradation_insufficient_windows():
    """Verify degradation detection with insufficient windows."""
    analyzer = WalkForwardAnalyzer()

    window_results = [
        {'test_metrics': {'total_profit': 1000.0}}
    ]

    degradation = analyzer.detect_degradation(window_results)

    assert degradation['has_degradation'] is False
    assert degradation['trend'] == 'insufficient_data'
    assert 'Insufficient windows' in degradation['message']


def test_detect_degradation_declining():
    """Verify degradation detection with declining performance."""
    analyzer = WalkForwardAnalyzer(threshold_pct=0.3)

    # First half high profit, second half low profit
    window_results = [
        {'test_metrics': {'total_profit': 1000.0}},
        {'test_metrics': {'total_profit': 900.0}},
        {'test_metrics': {'total_profit': 200.0}},
        {'test_metrics': {'total_profit': 100.0}}
    ]

    degradation = analyzer.detect_degradation(window_results)

    # First half avg: (1000 + 900) / 2 = 950
    # Second half avg: (200 + 100) / 2 = 150
    # Degradation: (950 - 150) / 950 = 0.842 = 84.2%
    assert degradation['has_degradation'] is True
    assert degradation['trend'] == 'declining'
    assert degradation['degradation_pct'] > 0.3
    assert 'declining' in degradation['trend']


def test_detect_degradation_stable():
    """Verify degradation detection with stable performance."""
    analyzer = WalkForwardAnalyzer(threshold_pct=0.3)

    window_results = [
        {'test_metrics': {'total_profit': 500.0}},
        {'test_metrics': {'total_profit': 480.0}},
        {'test_metrics': {'total_profit': 520.0}},
        {'test_metrics': {'total_profit': 490.0}}
    ]

    degradation = analyzer.detect_degradation(window_results)

    assert degradation['has_degradation'] is False
    assert degradation['trend'] == 'stable'
    assert 'stable' in degradation['trend'].lower()


def test_detect_degradation_improving():
    """Verify degradation detection with improving performance."""
    analyzer = WalkForwardAnalyzer(threshold_pct=0.3)

    # First half low profit, second half high profit
    window_results = [
        {'test_metrics': {'total_profit': 100.0}},
        {'test_metrics': {'total_profit': 150.0}},
        {'test_metrics': {'total_profit': 800.0}},
        {'test_metrics': {'total_profit': 900.0}}
    ]

    degradation = analyzer.detect_degradation(window_results)

    assert degradation['has_degradation'] is False
    assert degradation['trend'] == 'improving'
    assert degradation['degradation_pct'] < 0  # Negative means improvement


def test_detect_degradation_negative_first_half():
    """Verify degradation detection handles negative first half correctly."""
    analyzer = WalkForwardAnalyzer(threshold_pct=0.3)

    window_results = [
        {'test_metrics': {'total_profit': -500.0}},
        {'test_metrics': {'total_profit': -400.0}},
        {'test_metrics': {'total_profit': 100.0}},
        {'test_metrics': {'total_profit': 200.0}}
    ]

    degradation = analyzer.detect_degradation(window_results)

    # When first half is negative, degradation_pct should be 0 (no division by zero)
    assert degradation['first_half_avg'] < 0
    assert degradation['degradation_pct'] == 0.0


def test_window_step_forward():
    """Verify windows step forward correctly by step_bars."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=100,
        test_size_bars=50,
        step_bars=75,
        min_windows=2
    )

    windows = analyzer.generate_windows(500)

    # Check that windows are spaced correctly
    for i in range(1, len(windows)):
        prev_window = windows[i-1]
        curr_window = windows[i]

        # Train start should increase by step_bars
        assert curr_window['train_start'] == prev_window['train_start'] + 75
        assert curr_window['window_id'] == i


def test_window_boundaries():
    """Verify window boundaries don't exceed data range."""
    analyzer = WalkForwardAnalyzer(
        train_size_bars=100,
        test_size_bars=50,
        step_bars=50,
        min_windows=2
    )

    # Exactly 400 bars should fit exactly
    windows = analyzer.generate_windows(400)

    for window in windows:
        assert window['train_end'] <= 400
        assert window['test_end'] <= 400
        assert window['train_start'] >= 0
        assert window['test_start'] >= 0


def test_median_metrics():
    """Verify median calculation in aggregate metrics."""
    analyzer = WalkForwardAnalyzer()

    window_results = [
        {'test_metrics': {'total_profit': 100.0, 'win_rate': 0.50}},
        {'test_metrics': {'total_profit': 500.0, 'win_rate': 0.60}},
        {'test_metrics': {'total_profit': 1000.0, 'win_rate': 0.70}},
        {'test_metrics': {'total_profit': 2000.0, 'win_rate': 0.80}}
    ]

    metrics = analyzer.calculate_aggregate_metrics(window_results)

    # Median of [100, 500, 1000, 2000] should be (500 + 1000) / 2 = 750
    assert metrics['median_profit'] == pytest.approx(750.0)

    # Median of [0.50, 0.60, 0.70, 0.80] should be (0.60 + 0.70) / 2 = 0.65
    assert metrics['median_win_rate'] == pytest.approx(0.65)
