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


def test_robustness_score_basic():
    """Verify robustness score runs correctly and returns expected structure."""
    # Create simple trade sequence (mix of wins and losses)
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100
    initial_balance = 10000.0

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=initial_balance
    )

    # Check return structure
    assert isinstance(result, dict)
    assert "robustness_score" in result
    assert "trade_shuffle_score" in result
    assert "equity_randomization_score" in result
    assert "parameter_noise_score" in result
    assert "overall_risk_of_ruin" in result
    assert "worst_max_drawdown" in result
    assert "recommendation" in result

    # Check types
    assert isinstance(result["robustness_score"], float)
    assert isinstance(result["trade_shuffle_score"], float)
    assert isinstance(result["equity_randomization_score"], float)
    assert isinstance(result["parameter_noise_score"], float)
    assert isinstance(result["overall_risk_of_ruin"], float)
    assert isinstance(result["worst_max_drawdown"], float)
    assert isinstance(result["recommendation"], str)

    # Check value ranges
    assert 0.0 <= result["robustness_score"] <= 100.0
    assert 0.0 <= result["trade_shuffle_score"] <= 100.0
    assert 0.0 <= result["equity_randomization_score"] <= 100.0
    assert 0.0 <= result["parameter_noise_score"] <= 100.0
    assert 0.0 <= result["overall_risk_of_ruin"] <= 1.0
    assert 0.0 <= result["worst_max_drawdown"] <= 1.0


def test_robustness_score_empty_trades():
    """Verify empty trades returns safe default values."""
    trades = np.array([])
    iterations = 100

    result = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=iterations)

    # Should return safe defaults indicating high risk
    assert result["robustness_score"] == 0.0
    assert result["trade_shuffle_score"] == 0.0
    assert result["equity_randomization_score"] == 0.0
    assert result["parameter_noise_score"] == 0.0
    assert result["overall_risk_of_ruin"] == 1.0
    assert result["worst_max_drawdown"] == 1.0
    assert result["recommendation"] == "insufficient_data"


def test_robustness_score_scoring_range():
    """Verify all scores stay within valid 0-100 range."""
    np.random.seed(42)

    # Create diverse trade sequences
    trades = np.array([50.0] * 10 + [-30.0] * 5 + [80.0] * 5)
    iterations = 200

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # All scores should be in valid range
    assert 0.0 <= result["robustness_score"] <= 100.0
    assert 0.0 <= result["trade_shuffle_score"] <= 100.0
    assert 0.0 <= result["equity_randomization_score"] <= 100.0
    assert 0.0 <= result["parameter_noise_score"] <= 100.0


def test_robustness_score_component_breakdown():
    """Verify individual component scores contribute to overall score correctly."""
    np.random.seed(43)

    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0])
    iterations = 100

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # Overall score should be weighted average of components
    # Weights: shuffle=0.35, equity=0.35, noise=0.30
    expected_overall = (
        result["trade_shuffle_score"] * 0.35 +
        result["equity_randomization_score"] * 0.35 +
        result["parameter_noise_score"] * 0.30
    )

    assert np.isclose(result["robustness_score"], expected_overall, atol=1e-10), \
        "Overall score should be weighted average of component scores"


def test_robustness_score_recommendations():
    """Verify qualitative recommendations match score ranges."""
    test_cases = [
        # (trades, expected_recommendation_range)
        ([100.0] * 20, "excellent"),  # All wins
        ([50.0] * 10 + [-20.0] * 3, "good"),  # Mostly wins
        ([50.0] * 5 + [-30.0] * 5, "fair"),  # Mixed
        ([-100.0] * 8 + [50.0] * 2, "poor"),  # Mostly losses
    ]

    for trades_list, expected_rec in test_cases:
        trades = np.array(trades_list)
        result = AdvancedMonteCarlo.calculate_robustness_score(
            trades, iterations=100, initial_balance=10000.0
        )

        # Check recommendation matches expected category
        if expected_rec == "excellent":
            assert result["recommendation"] in ["excellent", "good"], \
                f"Score {result['robustness_score']:.1f} should be 'excellent' or 'good'"
        elif expected_rec == "good":
            assert result["recommendation"] in ["excellent", "good", "fair"], \
                f"Score {result['robustness_score']:.1f} should be at least 'fair'"
        elif expected_rec == "fair":
            assert result["recommendation"] in ["fair", "good"], \
                f"Score {result['robustness_score']:.1f} should be 'fair' or 'good'"
        elif expected_rec == "poor":
            assert result["recommendation"] in ["poor", "fair"], \
                f"Score {result['robustness_score']:.1f} should be 'poor' or 'fair'"


def test_robustness_score_list_input():
    """Verify method handles list input (converts to numpy array internally)."""
    # Pass Python list instead of numpy array
    trades = [100.0, -50.0, 80.0, -30.0]
    iterations = 50

    result = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=iterations)

    # Should work the same as numpy array input
    assert 0.0 <= result["robustness_score"] <= 100.0
    assert isinstance(result["trade_shuffle_score"], float)
    assert isinstance(result["equity_randomization_score"], float)
    assert isinstance(result["parameter_noise_score"], float)


def test_robustness_score_deterministic_behavior():
    """Verify simulation produces consistent results with same seed."""
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 100

    # Run twice with same seed
    np.random.seed(123)
    result1 = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=iterations)

    np.random.seed(123)
    result2 = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=iterations)

    # Results should be identical
    assert result1["robustness_score"] == result2["robustness_score"]
    assert result1["trade_shuffle_score"] == result2["trade_shuffle_score"]
    assert result1["equity_randomization_score"] == result2["equity_randomization_score"]
    assert result1["parameter_noise_score"] == result2["parameter_noise_score"]
    assert result1["recommendation"] == result2["recommendation"]


def test_robustness_score_large_sample():
    """Verify method handles larger trade samples efficiently."""
    # Generate larger sample
    np.random.seed(44)
    trades = np.random.normal(50, 100, 100)  # 100 trades with mean 50
    iterations = 500

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # Should handle large samples without issues
    assert 0.0 <= result["robustness_score"] <= 100.0
    assert isinstance(result["robustness_score"], float)
    assert not np.isnan(result["robustness_score"])
    assert not np.isnan(result["trade_shuffle_score"])
    assert not np.isnan(result["equity_randomization_score"])
    assert not np.isnan(result["parameter_noise_score"])


def test_robustness_score_positive_expectancy():
    """Verify robust strategy (positive expectancy) gets good score."""
    np.random.seed(45)

    # Create consistent winning strategy
    trades = np.array([100.0] * 15 + [-50.0] * 3)  # High win rate and positive expectancy
    iterations = 200
    initial_balance = 10000.0

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=initial_balance
    )

    # Positive expectancy strategy should have good scores
    assert result["robustness_score"] >= 40.0, \
        "Positive expectancy should yield at least 'fair' score"
    assert result["overall_risk_of_ruin"] < 0.5, \
        "Positive expectancy should have relatively low risk of ruin"
    assert result["recommendation"] in ["good", "excellent", "fair"], \
        "Positive expectancy should have at least 'fair' recommendation"


def test_robustness_score_negative_expectancy():
    """Verify weak strategy (negative expectancy) gets poor score."""
    np.random.seed(46)

    # Create losing strategy
    trades = np.array([-100.0] * 10 + [50.0] * 2)  # Negative expectancy
    iterations = 200
    initial_balance = 5000.0  # Lower balance to increase risk

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=initial_balance
    )

    # Negative expectancy strategy should have poor scores
    assert result["robustness_score"] < 60.0, \
        "Negative expectancy should yield less than 'good' score"
    assert result["overall_risk_of_ruin"] > 0.2, \
        "Negative expectancy should have elevated risk of ruin"
    assert result["recommendation"] in ["fair", "poor"], \
        "Negative expectancy should have 'fair' or 'poor' recommendation"


def test_robustness_score_initial_balance_parameter():
    """Verify initial_balance parameter affects calculations correctly."""
    trades = np.array([100.0, -50.0, 80.0, -30.0])
    iterations = 100

    # Test with low initial balance (higher risk)
    result_low = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=100.0
    )

    # Test with high initial balance (lower risk)
    result_high = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=100000.0
    )

    # Lower balance should result in lower robustness score (higher risk)
    assert result_low["robustness_score"] <= result_high["robustness_score"], \
        "Lower balance should result in lower or equal robustness score"

    # Overall risk of ruin should be higher with lower balance
    assert result_low["overall_risk_of_ruin"] >= result_high["overall_risk_of_ruin"], \
        "Lower balance should have higher or equal risk of ruin"


def test_robustness_score_iteration_count():
    """Verify iterations parameter affects statistical consistency."""
    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0])

    # Run with different iteration counts
    result_50 = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=50)
    result_500 = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=500)

    # Both should return valid results
    assert 0.0 <= result_50["robustness_score"] <= 100.0
    assert 0.0 <= result_500["robustness_score"] <= 100.0

    # Both should have same structure
    assert set(result_50.keys()) == set(result_500.keys())


def test_robustness_score_zero_variance_trades():
    """Verify behavior with zero variance (all trades identical)."""
    # All trades are identical and positive
    trades = np.array([100.0, 100.0, 100.0, 100.0, 100.0])
    iterations = 100

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # With all positive trades, should have excellent score
    assert result["robustness_score"] > 70.0, \
        "All winning trades should yield high robustness score"

    # Risk of ruin should be zero
    assert result["overall_risk_of_ruin"] == 0.0, \
        "All winning trades should have zero risk of ruin"

    # Recommendation should be excellent or good
    assert result["recommendation"] in ["excellent", "good"], \
        "All winning trades should have excellent or good recommendation"


def test_robustness_score_aggregate_metrics():
    """Verify aggregate risk metrics are calculated correctly."""
    np.random.seed(47)

    trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
    iterations = 200

    result = AdvancedMonteCarlo.calculate_robustness_score(
        trades, iterations=iterations, initial_balance=10000.0
    )

    # Run individual methods to verify aggregation
    shuffle_result = AdvancedMonteCarlo.trade_shuffle_with_ci(
        trades, iterations=iterations, initial_balance=10000.0
    )
    equity_result = AdvancedMonteCarlo.equity_curve_randomization(
        trades, iterations=iterations, initial_balance=10000.0
    )
    noise_result = AdvancedMonteCarlo.parameter_noise_injection(
        trades, noise_pct=0.10, iterations=iterations, initial_balance=10000.0
    )

    # Overall risk of ruin should be maximum of all methods
    expected_max_ror = max(
        shuffle_result["risk_of_ruin"],
        equity_result["risk_of_ruin"],
        noise_result["risk_of_ruin"]
    )
    assert result["overall_risk_of_ruin"] == expected_max_ror, \
        "Overall risk of ruin should be max of all methods"

    # Worst max drawdown should be reasonable
    assert result["worst_max_drawdown"] >= 0.0, \
        "Worst max drawdown should be non-negative"
