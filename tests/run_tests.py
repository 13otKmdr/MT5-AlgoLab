"""
Test runner script for Monte Carlo advanced tests.
Runs all tests and reports results.
"""
import sys
import traceback
import site

# Add user site-packages to path for --user installed packages
sys.path.append(site.USER_SITE)

# Add project root to path
sys.path.insert(0, '.')

def run_tests():
    """Run all tests programmatically."""
    import numpy as np
    from StrategyFactory.backtesting.monte_carlo_advanced import AdvancedMonteCarlo

    test_results = []
    total_tests = 0
    passed_tests = 0
    failed_tests = 0

    # Trade shuffle tests
    print("=" * 70)
    print("Testing Trade Shuffle with CI")
    print("=" * 70)

    try:
        total_tests += 1
        print("\n1. test_trade_shuffle_with_ci_basic...", end=" ")
        trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
        result = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=100, initial_balance=10000.0)
        assert isinstance(result, dict)
        assert "risk_of_ruin" in result
        assert "max_dd_95pct_ci" in result
        assert "max_dd_99pct_ci" in result
        assert isinstance(result["max_dd_95pct_ci"], tuple)
        assert len(result["max_dd_95pct_ci"]) == 2
        assert 0.0 <= result["risk_of_ruin"] <= 1.0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_trade_shuffle_with_ci_basic", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_trade_shuffle_with_ci_basic", "FAILED", str(e)))

    try:
        total_tests += 1
        print("2. test_trade_shuffle_with_ci_empty_trades...", end=" ")
        trades = np.array([])
        result = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=100)
        assert result["risk_of_ruin"] == 1.0
        assert result["max_dd_95pct_ci"] == (1.0, 1.0)
        assert result["median_profit"] == 0.0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_trade_shuffle_with_ci_empty_trades", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_trade_shuffle_with_ci_empty_trades", "FAILED", str(e)))

    try:
        total_tests += 1
        print("3. test_trade_shuffle_with_ci_confidence_interval_accuracy...", end=" ")
        np.random.seed(42)
        trades = np.array([50.0] * 10 + [-30.0] * 5 + [80.0] * 5)
        result = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=500, initial_balance=10000.0)
        ci_95_lower, ci_95_upper = result["max_dd_95pct_ci"]
        ci_99_lower, ci_99_upper = result["max_dd_99pct_ci"]
        assert ci_99_lower <= ci_95_lower, "99% CI lower bound should be <= 95% CI lower"
        assert ci_99_upper >= ci_95_upper, "99% CI upper bound should be >= 95% CI upper"
        assert result["risk_of_ruin"] < 0.5
        assert result["median_profit"] > 0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_trade_shuffle_with_ci_confidence_interval_accuracy", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_trade_shuffle_with_ci_confidence_interval_accuracy", "FAILED", str(e)))

    # Equity curve randomization tests
    print("\n" + "=" * 70)
    print("Testing Equity Curve Randomization")
    print("=" * 70)

    try:
        total_tests += 1
        print("\n4. test_equity_curve_randomization_basic...", end=" ")
        trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
        result = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=100, initial_balance=10000.0)
        assert isinstance(result, dict)
        assert "risk_of_ruin" in result
        assert "max_drawdown_95pct" in result
        assert isinstance(result["max_drawdown_95pct"], float)
        assert 0.0 <= result["risk_of_ruin"] <= 1.0
        assert 0.0 <= result["max_drawdown_95pct"] <= 1.0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_equity_curve_randomization_basic", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_equity_curve_randomization_basic", "FAILED", str(e)))

    try:
        total_tests += 1
        print("5. test_equity_curve_randomization_empty_trades...", end=" ")
        trades = np.array([])
        result = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=100)
        assert result["risk_of_ruin"] == 1.0
        assert result["max_drawdown_95pct"] == 1.0
        assert result["median_profit"] == 0.0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_equity_curve_randomization_empty_trades", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_equity_curve_randomization_empty_trades", "FAILED", str(e)))

    try:
        total_tests += 1
        print("6. test_equity_curve_randomization_accuracy...", end=" ")
        np.random.seed(42)
        trades = np.array([50.0] * 10 + [-30.0] * 5 + [80.0] * 5)
        result = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=500, initial_balance=10000.0)
        assert result["risk_of_ruin"] < 0.5
        assert result["median_profit"] > 0
        assert 0.0 < result["max_drawdown_95pct"] < 1.0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_equity_curve_randomization_accuracy", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_equity_curve_randomization_accuracy", "FAILED", str(e)))

    # Parameter noise injection tests
    print("\n" + "=" * 70)
    print("Testing Parameter Noise Injection")
    print("=" * 70)

    try:
        total_tests += 1
        print("\n7. test_parameter_noise_injection...", end=" ")
        trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
        result = AdvancedMonteCarlo.parameter_noise_injection(trades, noise_pct=0.10, iterations=100, initial_balance=10000.0)
        assert isinstance(result, dict)
        assert "risk_of_ruin" in result
        assert "param_sensitivity_score" in result
        assert "original_profit" in result
        assert 0.0 <= result["risk_of_ruin"] <= 1.0
        assert 0.0 <= result["param_sensitivity_score"] <= 100.0
        assert result["original_profit"] == trades.sum()
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_parameter_noise_injection", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_parameter_noise_injection", "FAILED", str(e)))

    try:
        total_tests += 1
        print("8. test_parameter_noise_injection_empty_trades...", end=" ")
        trades = np.array([])
        result = AdvancedMonteCarlo.parameter_noise_injection(trades, iterations=100)
        assert result["risk_of_ruin"] == 1.0
        assert result["max_drawdown_95pct"] == 1.0
        assert result["param_sensitivity_score"] == 0.0
        assert result["original_profit"] == 0.0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_parameter_noise_injection_empty_trades", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_parameter_noise_injection_empty_trades", "FAILED", str(e)))

    try:
        total_tests += 1
        print("9. test_parameter_noise_injection_sensitivity_score...", end=" ")
        np.random.seed(42)
        trades = np.array([50.0] * 20)
        result = AdvancedMonteCarlo.parameter_noise_injection(trades, noise_pct=0.10, iterations=500, initial_balance=10000.0)
        assert result["param_sensitivity_score"] > 50.0
        assert result["risk_of_ruin"] == 0.0
        assert result["original_profit"] > 0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_parameter_noise_injection_sensitivity_score", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_parameter_noise_injection_sensitivity_score", "FAILED", str(e)))

    # Robustness score tests
    print("\n" + "=" * 70)
    print("Testing Robustness Score")
    print("=" * 70)

    try:
        total_tests += 1
        print("\n10. test_robustness_score_basic...", end=" ")
        trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
        result = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=100, initial_balance=10000.0)
        assert isinstance(result, dict)
        assert "robustness_score" in result
        assert "trade_shuffle_score" in result
        assert "equity_randomization_score" in result
        assert "parameter_noise_score" in result
        assert "recommendation" in result
        assert 0.0 <= result["robustness_score"] <= 100.0
        assert isinstance(result["recommendation"], str)
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_robustness_score_basic", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_robustness_score_basic", "FAILED", str(e)))

    try:
        total_tests += 1
        print("11. test_robustness_score_empty_trades...", end=" ")
        trades = np.array([])
        result = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=100)
        assert result["robustness_score"] == 0.0
        assert result["trade_shuffle_score"] == 0.0
        assert result["equity_randomization_score"] == 0.0
        assert result["parameter_noise_score"] == 0.0
        assert result["recommendation"] == "insufficient_data"
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_robustness_score_empty_trades", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_robustness_score_empty_trades", "FAILED", str(e)))

    try:
        total_tests += 1
        print("12. test_robustness_score_component_breakdown...", end=" ")
        np.random.seed(43)
        trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0])
        result = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=100, initial_balance=10000.0)
        expected_overall = (
            result["trade_shuffle_score"] * 0.35 +
            result["equity_randomization_score"] * 0.35 +
            result["parameter_noise_score"] * 0.30
        )
        assert np.isclose(result["robustness_score"], expected_overall, atol=1e-10)
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_robustness_score_component_breakdown", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_robustness_score_component_breakdown", "FAILED", str(e)))

    try:
        total_tests += 1
        print("13. test_robustness_score_aggregate_metrics...", end=" ")
        np.random.seed(47)
        trades = np.array([100.0, -50.0, 80.0, -30.0, 120.0, -40.0, 60.0])
        result = AdvancedMonteCarlo.calculate_robustness_score(trades, iterations=200, initial_balance=10000.0)
        shuffle_result = AdvancedMonteCarlo.trade_shuffle_with_ci(trades, iterations=200, initial_balance=10000.0)
        equity_result = AdvancedMonteCarlo.equity_curve_randomization(trades, iterations=200, initial_balance=10000.0)
        noise_result = AdvancedMonteCarlo.parameter_noise_injection(trades, noise_pct=0.10, iterations=200, initial_balance=10000.0)
        expected_max_ror = max(
            shuffle_result["risk_of_ruin"],
            equity_result["risk_of_ruin"],
            noise_result["risk_of_ruin"]
        )
        assert result["overall_risk_of_ruin"] == expected_max_ror
        assert result["worst_max_drawdown"] >= 0.0
        print("PASSED ✓")
        passed_tests += 1
        test_results.append(("test_robustness_score_aggregate_metrics", "PASSED", None))
    except Exception as e:
        print(f"FAILED ✗\n{traceback.format_exc()}")
        failed_tests += 1
        test_results.append(("test_robustness_score_aggregate_metrics", "FAILED", str(e)))

    # Print summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"Total Tests: {total_tests}")
    print(f"Passed: {passed_tests} ✓")
    print(f"Failed: {failed_tests} ✗")
    print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")
    print("=" * 70)

    if failed_tests > 0:
        print("\nFailed Tests:")
        for name, status, error in test_results:
            if status == "FAILED":
                print(f"  - {name}: {error}")
        print("\n" + "=" * 70)
        return False
    else:
        print("\n✓ All tests passed!")
        print("=" * 70)
        return True

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
