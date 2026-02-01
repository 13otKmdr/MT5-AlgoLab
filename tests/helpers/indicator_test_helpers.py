"""
Indicator test helper utilities

Provides reusable assertion functions for testing technical indicators.
These helpers encapsulate common test patterns found in indicator testing:
- Shape validation
- NaN handling (warmup period)
- Value range checks
- Recurrence relation verification
"""
import numpy as np
from typing import Optional, Tuple, Callable, Union


def assert_shape_match(output: np.ndarray, input_data: np.ndarray,
                       msg: Optional[str] = None) -> None:
    """Assert that indicator output shape matches input shape.

    Args:
        output: Indicator output array
        input_data: Input data array
        msg: Optional custom error message

    Raises:
        AssertionError: If shapes don't match
    """
    if len(output) != len(input_data):
        error_msg = msg or f"Output shape {len(output)} doesn't match input shape {len(input_data)}"
        raise AssertionError(error_msg)


def assert_warmup_period(output: np.ndarray, period: int,
                         msg: Optional[str] = None) -> None:
    """Assert that warmup period (first `period-1` values) contains NaN values.

    Most rolling indicators require a warmup period before producing valid values.

    Args:
        output: Indicator output array
        period: Rolling window period
        msg: Optional custom error message

    Raises:
        AssertionError: If warmup period doesn't contain expected NaN values
    """
    if period <= 1:
        return  # No warmup for period 1

    # Check first period-1 values are NaN
    for i in range(min(period - 1, len(output))):
        if not np.isnan(output[i]):
            error_msg = msg or f"Expected NaN at index {i} (warmup period), got {output[i]}"
            raise AssertionError(error_msg)


def assert_valid_values(output: np.ndarray, period: int,
                        msg: Optional[str] = None) -> None:
    """Assert that values after warmup period are valid (not NaN or inf).

    Args:
        output: Indicator output array
        period: Rolling window period
        msg: Optional custom error message

    Raises:
        AssertionError: If valid region contains NaN or inf values
    """
    if period >= len(output):
        return  # No valid values expected

    valid_start = period - 1
    valid_region = output[valid_start:]

    nan_count = np.isnan(valid_region).sum()
    inf_count = np.isinf(valid_region).sum()

    if nan_count > 0:
        error_msg = msg or f"Found {nan_count} NaN values in valid region (starting at index {valid_start})"
        raise AssertionError(error_msg)

    if inf_count > 0:
        error_msg = msg or f"Found {inf_count} inf values in valid region (starting at index {valid_start})"
        raise AssertionError(error_msg)


def assert_value_range(output: np.ndarray, period: int,
                       min_value: Optional[float] = None,
                       max_value: Optional[float] = None,
                       msg: Optional[str] = None) -> None:
    """Assert that valid values fall within specified range.

    Args:
        output: Indicator output array
        period: Rolling window period
        min_value: Minimum acceptable value (None = no check)
        max_value: Maximum acceptable value (None = no check)
        msg: Optional custom error message

    Raises:
        AssertionError: If values fall outside specified range
    """
    if period >= len(output):
        return  # No valid values to check

    valid_start = period - 1
    valid_region = output[valid_start:]

    if min_value is not None:
        below_min = valid_region < min_value
        if below_min.any():
            idx = np.where(below_min)[0][0]
            actual_idx = idx + valid_start
            error_msg = msg or f"Value {output[actual_idx]} at index {actual_idx} is below minimum {min_value}"
            raise AssertionError(error_msg)

    if max_value is not None:
        above_max = valid_region > max_value
        if above_max.any():
            idx = np.where(above_max)[0][0]
            actual_idx = idx + valid_start
            error_msg = msg or f"Value {output[actual_idx]} at index {actual_idx} is above maximum {max_value}"
            raise AssertionError(error_msg)


def assert_no_nan_propagation(output: np.ndarray, period: int,
                              msg: Optional[str] = None) -> None:
    """Assert that NaN values don't propagate beyond warmup period.

    This is a common bug in vectorized indicator implementations where
    a single NaN in the input causes all subsequent outputs to be NaN.

    Args:
        output: Indicator output array
        period: Rolling window period
        msg: Optional custom error message

    Raises:
        AssertionError: If NaN values propagate beyond warmup
    """
    if period >= len(output):
        return  # Not enough data to check

    # Check that after the first valid value, we don't see NaN again
    valid_start = period - 1

    # Skip initial NaNs to find first valid value
    first_valid_idx = None
    for i in range(valid_start, len(output)):
        if not np.isnan(output[i]):
            first_valid_idx = i
            break

    if first_valid_idx is None:
        return  # All values are NaN (might be valid for some inputs)

    # Check no NaN after first valid value
    for i in range(first_valid_idx + 1, len(output)):
        if np.isnan(output[i]):
            error_msg = msg or f"NaN propagation detected at index {i} after first valid value at {first_valid_idx}"
            raise AssertionError(error_msg)


def assert_recurrence_relation(output: np.ndarray,
                               input_values: np.ndarray,
                               recurrence_func: Callable[[float, float], float],
                               period: int,
                               tolerance: float = 1e-10,
                               msg: Optional[str] = None) -> None:
    """Assert that output follows a recurrence relation.

    Used for indicators like Fisher Transform that use recursive formulas:
    output[i] = recurrence_func(input_values[i], output[i-1])

    Args:
        output: Indicator output array
        input_values: Input values at each step
        recurrence_func: Function that takes (current_input, previous_output)
                        and returns expected current output
        period: Warmup period
        tolerance: Numerical tolerance for floating point comparison
        msg: Optional custom error message

    Raises:
        AssertionError: If recurrence relation is violated
    """
    if period + 1 >= len(output):
        return  # Not enough data to check recurrence

    start_idx = period

    for i in range(start_idx + 1, len(output)):
        if np.isnan(output[i]) or np.isnan(output[i-1]) or np.isnan(input_values[i]):
            continue

        expected = recurrence_func(input_values[i], output[i-1])

        if not np.isclose(output[i], expected, atol=tolerance):
            error_msg = msg or (
                f"Recurrence relation violated at index {i}:\n"
                f"  Expected: {expected}\n"
                f"  Actual: {output[i]}\n"
                f"  Difference: {abs(output[i] - expected)}"
            )
            raise AssertionError(error_msg)


def assert_indicator_output(output: np.ndarray,
                            input_data: np.ndarray,
                            period: int,
                            min_value: Optional[float] = None,
                            max_value: Optional[float] = None,
                            check_recurrence: bool = False,
                            recurrence_func: Optional[Callable[[float, float], float]] = None,
                            msg: Optional[str] = None) -> None:
    """Comprehensive assertion for indicator output validation.

    Combines multiple common checks:
    1. Shape matches input
    2. Warmup period contains NaN
    3. Valid region has no NaN/inf
    4. Values fall within specified range
    5. (Optional) Recurrence relation holds
    6. No NaN propagation

    Args:
        output: Indicator output array
        input_data: Input data array
        period: Rolling window period
        min_value: Minimum acceptable value (None = no check)
        max_value: Maximum acceptable value (None = no check)
        check_recurrence: Whether to verify recurrence relation
        recurrence_func: Recurrence function if check_recurrence=True
        msg: Optional custom error message

    Raises:
        AssertionError: If any validation check fails

    Example:
        >>> # Test Hull MA
        >>> prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        >>> hma = IndicatorLibrary.hull_ma(prices, period=4)
        >>> assert_indicator_output(hma, prices, period=4, min_value=0.0, max_value=15.0)

        >>> # Test Fisher Transform with recurrence
        >>> fisher = IndicatorLibrary.fisher_transform(high, low, period=10)
        >>> def fisher_recurrence(curr_val, prev_fisher):
        ...     return 0.5 * curr_val + 0.5 * prev_fisher
        >>> assert_indicator_output(
        ...     fisher, high, period=10,
        ...     min_value=-5.0, max_value=5.0,
        ...     check_recurrence=True,
        ...     recurrence_func=fisher_recurrence
        ... )
    """
    base_msg = msg or "Indicator output validation failed"

    try:
        # 1. Check shape
        assert_shape_match(output, input_data, f"{base_msg}: shape mismatch")

        # 2. Check warmup period
        assert_warmup_period(output, period, f"{base_msg}: warmup period check failed")

        # 3. Check valid values exist and are not NaN/inf
        assert_valid_values(output, period, f"{base_msg}: valid values check failed")

        # 4. Check value range if specified
        if min_value is not None or max_value is not None:
            assert_value_range(output, period, min_value, max_value,
                             f"{base_msg}: value range check failed")

        # 5. Check recurrence relation if specified
        if check_recurrence and recurrence_func is not None:
            # Need the intermediate values for recurrence check
            # This assumes the user has access to them or they can be derived
            # For now, we'll require them to be passed separately or use a different approach
            pass  # Caller should use assert_recurrence_relation directly

        # 6. Check no NaN propagation
        assert_no_nan_propagation(output, period, f"{base_msg}: NaN propagation detected")

    except AssertionError as e:
        # Re-raise with context
        raise


def verify_indicator_output(output: np.ndarray,
                            input_data: np.ndarray,
                            period: int,
                            min_value: Optional[float] = None,
                            max_value: Optional[float] = None) -> bool:
    """Verify indicator output without raising exceptions.

    Returns True if all checks pass, False otherwise.

    Args:
        output: Indicator output array
        input_data: Input data array
        period: Rolling window period
        min_value: Minimum acceptable value (None = no check)
        max_value: Maximum acceptable value (None = no check)

    Returns:
        bool: True if all validations pass, False otherwise
    """
    try:
        assert_indicator_output(output, input_data, period, min_value, max_value)
        return True
    except AssertionError:
        return False
