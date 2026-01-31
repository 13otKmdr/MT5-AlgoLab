"""
Unit tests for StrategyValidator
"""
import pytest
import numpy as np
from logic.validation import StrategyValidator

@pytest.fixture
def validator():
    return StrategyValidator(lookforward_candles=5, min_samples=2)

def test_align_buffers(validator):
    buf1 = [1.0, 2.0, np.nan, 4.0]
    buf2 = [10.0, np.nan, 30.0, 40.0]
    
    # Test ffill
    b1, b2 = validator.align_buffers(buf1, buf2, fill_method="ffill")
    # b1: [1.0, 2.0, 2.0, 4.0] -> dropna drops nothing if initial nan handled?
    # Actually pd.fillna(method='ffill') with nan at start might leave nan.
    # Let's check logic: buf1[2] is nan, becomes buf1[1]=2.0. buf2[1] is nan, becomes buf2[0]=10.0.
    assert len(b1) == len(b2)
    assert b1[2] == 2.0
    assert b2[1] == 10.0

def test_detect_trigger_signals_cross_zero(validator):
    buffer = np.array([-1.0, 1.0, 0.5, -0.5, -1.0, 1.0])
    signals = validator.detect_trigger_signals(buffer, signal_type="cross_zero")
    
    # Index 1: -1 -> 1 (Buy)
    assert signals[1] == 1
    # Index 3: 0.5 -> -0.5 (Sell)
    assert signals[3] == -1
    # Index 5: -1 -> 1 (Buy)
    assert signals[5] == 1

def test_validate_with_confirmation(validator):
    trigger_signals = np.array([0, 1, 0, -1, 0])
    confirmation_buffer = np.array([0, 1.5, 0, -1.5, 0])
    
    # same_direction: signal 1 needs buffer > 0, signal -1 needs buffer < 0
    valid = validator.validate_with_confirmation(trigger_signals, confirmation_buffer)
    assert valid[1] == True
    assert valid[3] == True
    assert valid[0] == False

def test_calculate_forward_returns(validator):
    prices = np.array([1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6])
    signals = np.array([0, 1, 0, -1, 0, 0, 0])
    # lookforward=2
    # Signal 1 at index 1 -> price 1.1. Exit at index 1+2=3 -> price 1.3. Return = 1.3 - 1.1 = 0.2
    # Signal -1 at index 3 -> price 1.3. Exit at index 3+2=5 -> price 1.5. Return = 2*1.3 - 1.5 = 1.1 (Wait, logic check)
    # Logic in code: exit_prices = np.where(signals_at_entry == -1, 2 * entry_prices - exit_prices, exit_prices)
    # For short (-1): Return = exit_prices - entry_prices_short = (2*entry - exit_at_forward) - entry = entry - exit_at_forward
    # 1.3 - 1.5 = -0.2. Correct.
    
    entry, exit = validator.calculate_forward_returns(prices, signals, lookforward=2)
    assert len(entry) == 2
    assert entry[0] == 1.1
    assert exit[0] == 1.3
    assert entry[1] == 1.3
    assert exit[1] == 1.1 # 2*1.3 - 1.5 = 1.1

def test_strategy_combination_numpy_arrays(validator):
    # Setup numpy arrays
    N = 50
    # Create deterministic data
    trigger_buffer = np.zeros(N)
    confirmation_buffer = np.zeros(N)
    price_buffer = np.linspace(100.0, 200.0, N)

    # Create signals
    # Buy at 10
    trigger_buffer[9] = -1.0
    trigger_buffer[10] = 1.0
    confirmation_buffer[10] = 1.0

    # Buy at 20
    trigger_buffer[19] = -1.0
    trigger_buffer[20] = 1.0
    confirmation_buffer[20] = 1.0

    trigger_config = {"signal_type": "cross_zero"}
    confirmation_config = {"confirmation_type": "same_direction"}

    # Pass numpy arrays directly
    result = validator.test_strategy_combination(
        trigger_buffer=trigger_buffer,
        confirmation_buffer=confirmation_buffer,
        price_buffer=price_buffer,
        trigger_config=trigger_config,
        confirmation_config=confirmation_config
    )

    assert result is not None
    assert result["total_trades"] >= 2
    assert isinstance(result["win_rate"], float)
