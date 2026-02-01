"""
Unit tests for Advanced Monte Carlo stress testing module.

Tests the trade_shuffle_with_ci method which performs Monte Carlo simulation
with confidence intervals for robust risk metrics calculation.
"""
import numpy as np
import pytest
from StrategyFactory.backtesting.monte_carlo_advanced import AdvancedMonteCarlo


def test_trade_shuffle_with_ci_basic():
    """Verify trade shuffle with CI runs correctly and returns expected structure."""
    # Create simple trade sequence (mix of wins and losses)
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100
    initial_balance = 10000.0

    result = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=initial_balance
    )

    # Check return structure
    assert isinstance(result, dict)
    assert "risk_of_ruin" in result
    assert "max_dd_95pct_ci" in result
    assert "max_dd_99pct_ci" in result
    assert "median_profit" in result
    assert "iterations" in result
    assert "simulated_trades" in result

    # Check types
    assert isinstance(result["risk_of_ruin"], float)
    assert isinstance(result["max_dd_95pct_ci"], tuple)
    assert len(result["max_dd_95pct_ci"]) == 2
    assert isinstance(result["median_profit"], float)
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == len(trades)

    # Check value ranges
    assert 0.0 <= result["risk_of_ruin"] <= 1.0
    assert 0.0 <= result["max_dd_95pct_ci"][0] <= 1.0
    assert 0.0 <= result["max_dd_95pct_ci"][1] <= 1.0
    assert result["max_dd_95pct_ci"][0] <= result["max_dd_95pct_ci"][1]  # Lower <= Upper
    assert 0.0 <= result["max_dd_99pct_ci"][0] <= 1.0
    assert 0.0 <= result["max_dd_99pct_ci"][1] <= 1.0
    assert result["max_dd_99pct_ci"][0] <= result["max_dd_99pct_ci"][1]


def test_trade_shuffle_with_ci_empty_trades():
    """Verify empty trades returns safe default values."""
    trades = np.array([])
    iterations = 100

    result = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=iterations)

    # Should return safe defaults indicating high risk
    assert result["risk_of_ruin"] == 1.0
    assert result["max_dd_95pct_ci"] == (1.0, 1.0)
    assert result["max_dd_99pct_ci"] == (1.0, 1.0)
    assert result["median_profit"] == 0.0
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == 0


def test_trade_shuffle_with_ci_confidence_interval_accuracy():
    """Verify confidence intervals are calculated correctly using deterministic input."""
    # Set seed for reproducibility
    np.random.seed(42)

    # Create larger sample for better statistical properties
    trades = np.array([50.0] * 10 + [-30.0] * 5 + [80.0] * 5)  # Positive expectancy
    iterations = 500

    result = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # 95% CI should be narrower than 99% CI (more conservative)
    ci_95_lower, ci_95_upper = result["max_dd_95pct_ci"]
    ci_99_lower, ci_99_upper = result["max_dd_99pct_ci"]

    # 99% CI should be wider (more conservative bounds)
    assert ci_99_lower <= ci_95_lower, "99% CI lower bound should be <= 95% CI lower"
    assert ci_99_upper >= ci_95_upper, "99% CI upper bound should be >= 95% CI upper"

    # With positive expectancy, risk of ruin should be low
    assert result["risk_of_ruin"] < 0.5, "Positive expectancy should have low risk of ruin"

    # Median profit should be positive
    assert result["median_profit"] > 0, "Positive expectancy should yield positive median profit"


def test_trade_shuffle_with_ci_risk_of_ruin_calculation():
    """Verify risk of ruin is calculated correctly for losing strategies."""
    np.random.seed(43)

    # Create losing trade sequence (negative expectancy)
    trades = np.array([-100.0] * 8 + [50.0] * 2)  # Net negative
    iterations = 200
    initial_balance = 1000.0  # Lower balance to increase risk of ruin

    result = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=initial_balance
    )

    # With negative expectancy and lower balance, risk of ruin should be higher
    assert result["risk_of_ruin"] > 0.3, "Negative expectancy should have higher risk of ruin"

    # Median profit should be negative
    assert result["median_profit"] < 0, "Negative expectancy should yield negative median profit"


def test_trade_shuffle_with_ci_custom_confidence_levels():
    """Verify custom confidence levels are handled correctly."""
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0])
    iterations = 100

    # Test with only 95% confidence level
    result = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades,
        iterations=iterations,
        confidence_levels=[0.95]
    )

    assert "max_dd_95pct_ci" in result
    assert result["max_dd_95pct_ci"] != (0.0, 0.0)
    # 99% should default to (0.0, 0.0) when not requested
    assert result["max_dd_99pct_ci"] == (0.0, 0.0)


def test_trade_shuffle_with_ci_list_input():
    """Verify method handles list input (converts to numpy array internally)."""
    # Pass Python list instead of numpy array
    trades = [100.0, -50.0, 80.0, -30.0]
    iterations = 50

    result = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=iterations)

    # Should work the same as numpy array input
    assert result["simulated_trades"] == len(trades)
    assert 0.0 <= result["risk_of_ruin"] <= 1.0
    assert isinstance(result["median_profit"], float)


def test_trade_shuffle_with_ci_deterministic_behavior():
    """Verify simulation produces consistent results with same seed."""
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100

    # Run twice with same seed
    np.random.seed(123)
    result1 = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=iterations)

    np.random.seed(123)
    result2 = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=iterations)

    # Results should be identical
    assert result1["risk_of_ruin"] == result2["risk_of_ruin"]
    assert result1["median_profit"] == result2["median_profit"]
    assert result1["max_dd_95pct_ci"] == result2["max_dd_95pct_ci"]
    assert result1["max_dd_99pct_ci"] == result2["max_dd_99pct_ci"]


def test_trade_shuffle_with_ci_large_sample():
    """Verify method handles larger trade samples efficiently."""
    # Generate larger sample
    np.random.seed(44)
    trades = np.random.normal(50, 100, 100)  # 100 trades with mean 50
    iterations = 1000

    result = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # Should handle large samples without issues
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == 100
    assert isinstance(result["risk_of_ruin"], float)
    assert not np.isnan(result["risk_of_ruin"])
    assert not np.isnan(result["median_profit"])


def test_trade_shuffle_with_ci_zero_variance_trades():
    """Verify behavior with zero variance (all trades identical)."""
    # All trades are identical
    trades = np.array([100.0, 100.0, 100.0, 100.0, 100.0])
    iterations = 100

    result = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # With all positive trades, risk of ruin should be 0
    assert result["risk_of_ruin"] == 0.0

    # Confidence intervals should be very tight (zero variance)
    ci_width = result["max_dd_95pct_ci"][1] - result["max_dd_95pct_ci"][0]
    assert ci_width < 0.01, "Zero variance should produce very tight CI"

    # Median profit should be positive
    assert result["median_profit"] > 0


def test_trade_shuffle_with_ci_initial_balance_parameter():
    """Verify initial_balance parameter affects calculations correctly."""
    trades = np.array([100.0, -50.0, 80.0, -30.0])
    iterations = 100

    # Test with low initial balance (higher risk of ruin)
    result_low = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=100.0
    )

    # Test with high initial balance (lower risk of ruin)
    result_high = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=100000.0
    )

    # Lower balance should have higher risk of ruin
    assert result_low["risk_of_ruin"] >= result_high["risk_of_ruin"]


def test_trade_shuffle_with_ci_iteration_count():
    """Verify iterations parameter is correctly reflected in output."""
    trades = np.array([100.0, -50.0, 80.0, -30.0])

    for iter_count in [10, 50, 100, 500, 1000]:
        result = AdvancedMonteCarlo.trade_shuffle_with_ci(
            trades, iterations=iter_count
        )
        assert result["iterations"] == iter_count, \
            f"Iterations should match input: {iter_count}"


def test_equity_curve_randomization_basic():
    """Verify equity curve randomization runs correctly and returns expected structure."""
    # Create simple trade sequence (mix of wins and losses)
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100
    initial_balance = 10000.0

    result = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=initial_balance
    )

    # Check return structure
    assert isinstance(result, dict)
    assert "risk_of_ruin" in result
    assert "max_drawdown_95pct" in result
    assert "median_profit" in result
    assert "iterations" in result
    assert "simulated_trades" in result

    # Check types
    assert isinstance(result["risk_of_ruin"], float)
    assert isinstance(result["max_drawdown_95pct"], float)
    assert isinstance(result["median_profit"], float)
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == len(trades)

    # Check value ranges
    assert 0.0 <= result["risk_of_ruin"] <= 1.0
    assert 0.0 <= result["max_drawdown_95pct"] <= 1.0


def test_equity_curve_randomization_empty_trades():
    """Verify empty trades returns safe default values."""
    trades = np.array([])
    iterations = 100

    result = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=iterations)

    # Should return safe defaults indicating high risk
    assert result["risk_of_ruin"] == 1.0
    assert result["max_drawdown_95pct"] == 1.0
    assert result["median_profit"] == 0.0
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == 0


def test_equity_curve_randomization_accuracy():
    """Verify 95th percentile drawdown is calculated correctly using deterministic input."""
    # Set seed for reproducibility
    np.random.seed(42)

    # Create larger sample for better statistical properties
    trades = np.array([50.0] * 10 + [-30.0] * 5 + [80.0] * 5)  # Positive expectancy
    iterations = 500

    result = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # With positive expectancy, risk of ruin should be low
    assert result["risk_of_ruin"] < 0.5, "Positive expectancy should have low risk of ruin"

    # Median profit should be positive
    assert result["median_profit"] > 0, "Positive expectancy should yield positive median profit"

    # 95th percentile drawdown should be reasonable (not 0 or 1)
    assert 0.0 < result["max_drawdown_95pct"] < 1.0, "95th percentile DD should be in valid range"


def test_equity_curve_randomization_risk_of_ruin_calculation():
    """Verify risk of ruin is calculated correctly for losing strategies."""
    np.random.seed(43)

    # Create losing trade sequence (negative expectancy)
    trades = np.array([-100.0] * 8 + [50.0] * 2)  # Net negative
    iterations = 200
    initial_balance = 1000.0  # Lower balance to increase risk of ruin

    result = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=initial_balance
    )

    # With negative expectancy and lower balance, risk of ruin should be higher
    assert result["risk_of_ruin"] > 0.3, "Negative expectancy should have higher risk of ruin"

    # Median profit should be negative
    assert result["median_profit"] < 0, "Negative expectancy should yield negative median profit"


def test_equity_curve_randomization_list_input():
    """Verify method handles list input (converts to numpy array internally)."""
    # Pass Python list instead of numpy array
    trades = [100.0, -50.0, 80.0, -30.0]
    iterations = 50

    result = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=iterations)

    # Should work the same as numpy array input
    assert result["simulated_trades"] == len(trades)
    assert 0.0 <= result["risk_of_ruin"] <= 1.0
    assert isinstance(result["median_profit"], float)


def test_equity_curve_randomization_deterministic_behavior():
    """Verify simulation produces consistent results with same seed."""
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100

    # Run twice with same seed
    np.random.seed(123)
    result1 = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=iterations)

    np.random.seed(123)
    result2 = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=iterations)

    # Results should be identical
    assert result1["risk_of_ruin"] == result2["risk_of_ruin"]
    assert result1["median_profit"] == result2["median_profit"]
    assert result1["max_drawdown_95pct"] == result2["max_drawdown_95pct"]


def test_equity_curve_randomization_large_sample():
    """Verify method handles larger trade samples efficiently."""
    # Generate larger sample
    np.random.seed(44)
    trades = np.random.normal(50, 100, 100)  # 100 trades with mean 50
    iterations = 1000

    result = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # Should handle large samples without issues
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == 100
    assert isinstance(result["risk_of_ruin"], float)
    assert not np.isnan(result["risk_of_ruin"])
    assert not np.isnan(result["median_profit"])
    assert not np.isnan(result["max_drawdown_95pct"])


def test_equity_curve_randomization_zero_variance_trades():
    """Verify behavior with zero variance (all trades identical)."""
    # All trades are identical
    trades = np.array([100.0, 100.0, 100.0, 100.0, 100.0])
    iterations = 100

    result = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # With all positive trades, risk of ruin should be 0
    assert result["risk_of_ruin"] == 0.0

    # 95th percentile drawdown should be 0 (always profitable)
    assert result["max_drawdown_95pct"] == 0.0

    # Median profit should be positive
    assert result["median_profit"] > 0


def test_equity_curve_randomization_initial_balance_parameter():
    """Verify initial_balance parameter affects calculations correctly."""
    trades = np.array([100.0, -50.0, 80.0, -30.0])
    iterations = 100

    # Test with low initial balance (higher risk of ruin)
    result_low = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=100.0
    )

    # Test with high initial balance (lower risk of ruin)
    result_high = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=100000.0
    )

    # Lower balance should have higher risk of ruin
    assert result_low["risk_of_ruin"] >= result_high["risk_of_ruin"]


def test_equity_curve_randomization_iteration_count():
    """Verify iterations parameter is correctly reflected in output."""
    trades = np.array([100.0, -50.0, 80.0, -30.0])

    for iter_count in [10, 50, 100, 500, 1000]:
        result = AdvancedMonteCarlo.equity_curve_randomization(
            trades, iterations=iter_count
        )
        assert result["iterations"] == iter_count, \
            f"Iterations should match input: {iter_count}"


def test_parameter_noise_injection():
    """Verify parameter noise injection runs correctly and returns expected structure."""
    # Create simple trade sequence (mix of wins and losses)
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100
    initial_balance = 10000.0
    noise_pct = 0.10

    result = AdvancedMonteCarlo.parameter_noise_injection(
        trades, noise_pct=noise_pct, iterations=iterations, initial_balance=initial_balance
    )

    # Check return structure
    assert isinstance(result, dict)
    assert "risk_of_ruin" in result
    assert "max_drawdown_95pct" in result
    assert "median_profit" in result
    assert "param_sensitivity_score" in result
    assert "original_profit" in result
    assert "iterations" in result
    assert "simulated_trades" in result

    # Check types
    assert isinstance(result["risk_of_ruin"], float)
    assert isinstance(result["max_drawdown_95pct"], float)
    assert isinstance(result["median_profit"], float)
    assert isinstance(result["param_sensitivity_score"], float)
    assert isinstance(result["original_profit"], float)
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == len(trades)

    # Check value ranges
    assert 0.0 <= result["risk_of_ruin"] <= 1.0
    assert 0.0 <= result["max_drawdown_95pct"] <= 1.0
    assert 0.0 <= result["param_sensitivity_score"] <= 100.0

    # Original profit should match input trades sum
    assert result["original_profit"] == trades.sum()


def test_parameter_noise_injection_empty_trades():
    """Verify empty trades returns safe default values."""
    trades = np.array([])
    iterations = 100

    result = AdvancedMonteCarlo.parameter_noise_injection(trades, iterations=iterations)

    # Should return safe defaults indicating high risk
    assert result["risk_of_ruin"] == 1.0
    assert result["max_drawdown_95pct"] == 1.0
    assert result["median_profit"] == 0.0
    assert result["param_sensitivity_score"] == 0.0
    assert result["original_profit"] == 0.0
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == 0


def test_parameter_noise_injection_sensitivity_score():
    """Verify parameter sensitivity score is calculated correctly."""
    np.random.seed(42)

    # Create consistent winning trades (low sensitivity expected)
    trades = np.array([50.0] * 20)  # All wins
    iterations = 500
    initial_balance = 10000.0

    result = AdvancedMonteCarlo.parameter_noise_injection(
        trades, noise_pct=0.10, iterations=iterations, initial_balance=initial_balance
    )

    # With consistent winning trades, sensitivity score should be high (robust)
    assert result["param_sensitivity_score"] > 50.0, \
        "Consistent wins should yield high sensitivity score (robust)"

    # Risk of ruin should be 0
    assert result["risk_of_ruin"] == 0.0

    # Original profit should be positive
    assert result["original_profit"] > 0


def test_parameter_noise_injection_noise_levels():
    """Verify different noise levels affect results appropriately."""
    np.random.seed(43)

    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 200

    # Test with low noise (5%)
    result_low = AdvancedMonteCarlo.parameter_noise_injection(
        trades, noise_pct=0.05, iterations=iterations
    )

    # Test with high noise (20%)
    result_high = AdvancedMonteCarlo.parameter_noise_injection(
        trades, noise_pct=0.20, iterations=iterations
    )

    # Higher noise should generally reduce sensitivity score (more sensitive)
    assert result_high["param_sensitivity_score"] <= result_low["param_sensitivity_score"], \
        "Higher noise should reduce or keep same sensitivity score"

    # Original profit should be the same regardless of noise
    assert result_low["original_profit"] == result_high["original_profit"]


def test_parameter_noise_injection_list_input():
    """Verify method handles list input (converts to numpy array internally)."""
    # Pass Python list instead of numpy array
    trades = [100.0, -50.0, 80.0, -30.0]
    iterations = 50

    result = AdvancedMonteCarlo.parameter_noise_injection(trades, iterations=iterations)

    # Should work the same as numpy array input
    assert result["simulated_trades"] == len(trades)
    assert 0.0 <= result["risk_of_ruin"] <= 1.0
    assert isinstance(result["median_profit"], float)
    assert isinstance(result["param_sensitivity_score"], float)


def test_parameter_noise_injection_deterministic_behavior():
    """Verify simulation produces consistent results with same seed."""
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100

    # Run twice with same seed
    np.random.seed(123)
    result1 = AdvancedMonteCarlo.parameter_noise_injection(trades, iterations=iterations)

    np.random.seed(123)
    result2 = AdvancedMonteCarlo.parameter_noise_injection(trades, iterations=iterations)

    # Results should be identical
    assert result1["risk_of_ruin"] == result2["risk_of_ruin"]
    assert result1["median_profit"] == result2["median_profit"]
    assert result1["param_sensitivity_score"] == result2["param_sensitivity_score"]
    assert result1["max_drawdown_95pct"] == result2["max_drawdown_95pct"]


def test_parameter_noise_injection_large_sample():
    """Verify method handles larger trade samples efficiently."""
    # Generate larger sample
    np.random.seed(44)
    trades = np.random.normal(50, 100, 100)  # 100 trades with mean 50
    iterations = 1000

    result = AdvancedMonteCarlo.parameter_noise_injection(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # Should handle large samples without issues
    assert result["iterations"] == iterations
    assert result["simulated_trades"] == 100
    assert isinstance(result["risk_of_ruin"], float)
    assert not np.isnan(result["risk_of_ruin"])
    assert not np.isnan(result["median_profit"])
    assert not np.isnan(result["param_sensitivity_score"])


def test_parameter_noise_injection_zero_variance_trades():
    """Verify behavior with zero variance (all trades identical)."""
    # All trades are identical
    trades = np.array([100.0, 100.0, 100.0, 100.0, 100.0])
    iterations = 100

    result = AdvancedMonteCarlo.parameter_noise_injection(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # With all positive trades, risk of ruin should be 0
    assert result["risk_of_ruin"] == 0.0

    # Sensitivity score should be high (robust to noise when all trades are same)
    assert result["param_sensitivity_score"] > 70.0, \
        "Zero variance trades should have high sensitivity score"

    # Median profit should be positive
    assert result["median_profit"] > 0


def test_parameter_noise_injection_initial_balance_parameter():
    """Verify initial_balance parameter affects calculations correctly."""
    trades = np.array([100.0, -50.0, 80.0, -30.0])
    iterations = 100

    # Test with low initial balance (higher risk of ruin)
    result_low = AdvancedMonteCarlo.parameter_noise_injection(
        trades, iterations=iterations, initial_balance=100.0
    )

    # Test with high initial balance (lower risk of ruin)
    result_high = AdvancedMonteCarlo.parameter_noise_injection(
        trades, iterations=iterations, initial_balance=100000.0
    )

    # Lower balance should have higher or equal risk of ruin
    assert result_low["risk_of_ruin"] >= result_high["risk_of_ruin"]

    # Original profit should be the same
    assert result_low["original_profit"] == result_high["original_profit"]


def test_parameter_noise_injection_iteration_count():
    """Verify iterations parameter is correctly reflected in output."""
    trades = np.array([100.0, -50.0, 80.0, -30.0])

    for iter_count in [10, 50, 100, 500, 1000]:
        result = AdvancedMonteCarlo.parameter_noise_injection(
            trades, iterations=iter_count
        )
        assert result["iterations"] == iter_count, \
            f"Iterations should match input: {iter_count}"


def test_parameter_noise_injection_negative_expectancy():
    """Verify parameter noise injection handles losing strategies correctly."""
    np.random.seed(45)

    # Create losing trade sequence (negative expectancy)
    trades = np.array([-100.0] * 8 + [50.0] * 2)  # Net negative
    iterations = 200
    initial_balance = 1000.0

    result = AdvancedMonteCarlo.parameter_noise_injection(
        trades, noise_pct=0.10, iterations=iterations, initial_balance=initial_balance
    )

    # Original profit should be negative
    assert result["original_profit"] < 0

    # Risk of ruin should be higher for losing strategies
    assert result["risk_of_ruin"] > 0.3, "Negative expectancy should have higher risk of ruin"

    # Median profit should be negative
    assert result["median_profit"] < 0, "Negative expectancy should yield negative median profit"


def test_parameter_noise_injection_extreme_noise():
    """Verify behavior with extreme noise levels."""
    np.random.seed(46)

    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0])
    iterations = 100

    # Test with very high noise (50%)
    result = AdvancedMonteCarlo.parameter_noise_injection(
        trades, noise_pct=0.50, iterations=iterations, initial_balance=10000.0
    )

    # Should still return valid results even with extreme noise
    assert 0.0 <= result["risk_of_ruin"] <= 1.0
    assert 0.0 <= result["max_drawdown_95pct"] <= 1.0
    assert 0.0 <= result["param_sensitivity_score"] <= 100.0
    assert isinstance(result["median_profit"], float)
    assert not np.isnan(result["risk_of_ruin"])
    assert not np.isnan(result["param_sensitivity_score"])
