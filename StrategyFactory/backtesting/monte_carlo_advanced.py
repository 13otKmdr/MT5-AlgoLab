"""
Advanced Monte Carlo stress testing module for Strategy Factory
Provides enhanced permutation methods: trade shuffling with confidence intervals,
equity curve randomization, parameter noise injection, and robustness scoring.
"""
import numpy as np
from typing import List, Dict, Any, Optional


class AdvancedMonteCarlo:
    """
    Advanced Monte Carlo simulation methods for comprehensive strategy stress testing.

    This class provides enhanced permutation methods beyond basic trade shuffling:
    - Trade shuffling with confidence intervals (95%, 99%)
    - Equity curve randomization
    - Parameter noise injection (±5-10%)
    - Robustness score calculation
    - Worst-case drawdown estimation
    """

    @staticmethod
    def trade_shuffle_with_ci(
        trades: np.ndarray,
        iterations: int = 1000,
        initial_balance: float = 10000.0,
        confidence_levels: Optional[List[float]] = None
    ) -> Dict[str, Any]:
        """
        Run trade shuffling Monte Carlo simulation with confidence intervals.

        This method randomly permutes the order of trades with replacement to
        generate multiple equity curve scenarios and calculates confidence
        intervals for key risk metrics.

        Args:
            trades: Array of profit/loss amounts from a backtest
            iterations: Number of simulations to run
            initial_balance: Starting account balance
            confidence_levels: List of confidence levels to calculate (e.g., [0.95, 0.99])

        Returns:
            Dictionary with robustness metrics including confidence intervals:
            - risk_of_ruin: Probability of account dropping to 50% of initial balance
            - max_dd_95pct_ci: Tuple of (lower, upper) bounds for 95% CI
            - max_dd_99pct_ci: Tuple of (lower, upper) bounds for 99% CI
            - median_profit: Median final profit across all simulations
            - iterations: Number of simulations run
            - simulated_trades: Number of trades in each simulation
        """
        if confidence_levels is None:
            confidence_levels = [0.95, 0.99]

        if len(trades) == 0:
            return {
                "risk_of_ruin": 1.0,
                "max_dd_95pct_ci": (1.0, 1.0),
                "max_dd_99pct_ci": (1.0, 1.0),
                "median_profit": 0.0,
                "iterations": iterations,
                "simulated_trades": 0
            }

        # Ensure trades is a numpy array
        if not isinstance(trades, np.ndarray):
            trades = np.array(trades)

        num_trades = len(trades)

        # Matrix of random samples (with replacement)
        # Shape: (iterations, num_trades)
        samples = np.random.choice(trades, size=(iterations, num_trades), replace=True)

        # Calculate equity curves for all iterations
        # Shape: (iterations, num_trades + 1)
        equity_curves = np.zeros((iterations, num_trades + 1))
        equity_curves[:, 0] = initial_balance
        equity_curves[:, 1:] = initial_balance + np.cumsum(samples, axis=1)

        # Calculate Peak Equity for each curve to get Drawdown
        # Shape: (iterations, num_trades + 1)
        peaks = np.maximum.accumulate(equity_curves, axis=1)
        drawdowns = (peaks - equity_curves) / peaks

        # Metrics per iteration
        iter_max_dds = np.max(drawdowns, axis=1)
        iter_final_profits = equity_curves[:, -1] - initial_balance

        # Global metrics
        risk_of_ruin_count = np.sum(np.any(equity_curves <= initial_balance * 0.5, axis=1))
        risk_of_ruin = float(risk_of_ruin_count) / iterations

        median_profit = float(np.median(iter_final_profits))

        # Calculate confidence intervals for max drawdown
        ci_results = {}
        for level in sorted(confidence_levels, reverse=True):
            alpha = 1.0 - level
            lower_pct = (alpha / 2.0) * 100
            upper_pct = (1.0 - alpha / 2.0) * 100
            ci_lower = float(np.percentile(iter_max_dds, lower_pct))
            ci_upper = float(np.percentile(iter_max_dds, upper_pct))

            if level == 0.95:
                ci_results["max_dd_95pct_ci"] = (ci_lower, ci_upper)
            elif level == 0.99:
                ci_results["max_dd_99pct_ci"] = (ci_lower, ci_upper)

        return {
            "risk_of_ruin": risk_of_ruin,
            "max_dd_95pct_ci": ci_results.get("max_dd_95pct_ci", (0.0, 0.0)),
            "max_dd_99pct_ci": ci_results.get("max_dd_99pct_ci", (0.0, 0.0)),
            "median_profit": median_profit,
            "iterations": iterations,
            "simulated_trades": num_trades
        }

    @staticmethod
    def equity_curve_randomization(
        trades: np.ndarray,
        iterations: int = 1000,
        initial_balance: float = 10000.0
    ) -> Dict[str, Any]:
        """
        Run equity curve randomization Monte Carlo simulation.

        This method randomizes the sequence of returns by treating each trade's
        return as a random draw from the return distribution, creating synthetic
        equity curves that preserve the statistical properties of the original.

        Args:
            trades: Array of profit/loss amounts from a backtest
            iterations: Number of simulations to run
            initial_balance: Starting account balance

        Returns:
            Dictionary with robustness metrics from equity curve randomization:
            - risk_of_ruin: Probability of account dropping to 50% of initial balance
            - max_drawdown_95pct: 95th percentile maximum drawdown across simulations
            - median_profit: Median final profit across all simulations
            - iterations: Number of simulations run
            - simulated_trades: Number of trades in each simulation
        """
        if len(trades) == 0:
            return {
                "risk_of_ruin": 1.0,
                "max_drawdown_95pct": 1.0,
                "median_profit": 0.0,
                "iterations": iterations,
                "simulated_trades": 0
            }

        # Ensure trades is a numpy array
        if not isinstance(trades, np.ndarray):
            trades = np.array(trades)

        num_trades = len(trades)

        # Matrix of random samples (with replacement)
        # Shape: (iterations, num_trades)
        samples = np.random.choice(trades, size=(iterations, num_trades), replace=True)

        # Calculate equity curves for all iterations
        # Shape: (iterations, num_trades + 1)
        equity_curves = np.zeros((iterations, num_trades + 1))
        equity_curves[:, 0] = initial_balance
        equity_curves[:, 1:] = initial_balance + np.cumsum(samples, axis=1)

        # Calculate Peak Equity for each curve to get Drawdown
        # Shape: (iterations, num_trades + 1)
        peaks = np.maximum.accumulate(equity_curves, axis=1)
        drawdowns = (peaks - equity_curves) / peaks

        # Metrics per iteration
        iter_max_dds = np.max(drawdowns, axis=1)
        iter_final_profits = equity_curves[:, -1] - initial_balance

        # Global metrics
        risk_of_ruin_count = np.sum(np.any(equity_curves <= initial_balance * 0.5, axis=1))
        risk_of_ruin = float(risk_of_ruin_count) / iterations

        max_dd_95pct = float(np.percentile(iter_max_dds, 95))
        median_profit = float(np.median(iter_final_profits))

        return {
            "risk_of_ruin": risk_of_ruin,
            "max_drawdown_95pct": max_dd_95pct,
            "median_profit": median_profit,
            "iterations": iterations,
            "simulated_trades": num_trades
        }

    @staticmethod
    def parameter_noise_injection(
        trades: np.ndarray,
        noise_pct: float = 0.10,
        iterations: int = 1000,
        initial_balance: float = 10000.0
    ) -> Dict[str, Any]:
        """
        Run parameter noise injection Monte Carlo simulation.

        This method injects random noise into trade outcomes to test parameter
        sensitivity. Each trade is adjusted by a random percentage within ±noise_pct.

        Args:
            trades: Array of profit/loss amounts from a backtest
            noise_pct: Percentage of noise to inject (e.g., 0.10 for ±10%)
            iterations: Number of simulations to run
            initial_balance: Starting account balance

        Returns:
            Dictionary with robustness metrics including parameter sensitivity score:
            - risk_of_ruin: Probability of account dropping to 50% of initial balance
            - max_drawdown_95pct: 95th percentile maximum drawdown across simulations
            - median_profit: Median final profit across all simulations
            - param_sensitivity_score: Score from 0-100 (higher = more robust)
            - original_profit: Original median profit without noise
            - iterations: Number of simulations run
            - simulated_trades: Number of trades in each simulation
        """
        if len(trades) == 0:
            return {
                "risk_of_ruin": 1.0,
                "max_drawdown_95pct": 1.0,
                "median_profit": 0.0,
                "param_sensitivity_score": 0.0,
                "original_profit": 0.0,
                "iterations": iterations,
                "simulated_trades": 0
            }

        # Ensure trades is a numpy array
        if not isinstance(trades, np.ndarray):
            trades = np.array(trades)

        num_trades = len(trades)

        # Calculate original metrics without noise for baseline comparison
        original_equity = initial_balance + np.cumsum(trades)
        original_peaks = np.maximum.accumulate(original_equity)
        original_drawdowns = (original_peaks - original_equity) / original_peaks
        original_max_dd = float(np.max(original_drawdowns))
        original_profit = float(trades.sum())

        # Matrix of random samples (with replacement)
        # Shape: (iterations, num_trades)
        samples = np.random.choice(trades, size=(iterations, num_trades), replace=True)

        # Inject noise: multiply each trade by (1 + uniform(-noise_pct, +noise_pct))
        # Shape: (iterations, num_trades)
        noise_factors = 1.0 + np.random.uniform(
            -noise_pct,
            noise_pct,
            size=(iterations, num_trades)
        )
        noisy_samples = samples * noise_factors

        # Calculate equity curves for all iterations
        # Shape: (iterations, num_trades + 1)
        equity_curves = np.zeros((iterations, num_trades + 1))
        equity_curves[:, 0] = initial_balance
        equity_curves[:, 1:] = initial_balance + np.cumsum(noisy_samples, axis=1)

        # Calculate Peak Equity for each curve to get Drawdown
        # Shape: (iterations, num_trades + 1)
        peaks = np.maximum.accumulate(equity_curves, axis=1)
        drawdowns = (peaks - equity_curves) / peaks

        # Metrics per iteration
        iter_max_dds = np.max(drawdowns, axis=1)
        iter_final_profits = equity_curves[:, -1] - initial_balance

        # Global metrics
        risk_of_ruin_count = np.sum(np.any(equity_curves <= initial_balance * 0.5, axis=1))
        risk_of_ruin = float(risk_of_ruin_count) / iterations

        max_dd_95pct = float(np.percentile(iter_max_dds, 95))
        median_profit = float(np.median(iter_final_profits))

        # Calculate parameter sensitivity score
        # Compare noisy results to original baseline
        # Higher score = strategy is more robust to parameter variations
        # Score based on: profit stability and drawdown stability
        profit_std = float(np.std(iter_final_profits))
        profit_cv = abs(profit_std / (abs(median_profit) + 1e-6))  # Coefficient of variation

        # Drawdown sensitivity: how much max DD increases with noise
        dd_increase = max_dd_95pct - original_max_dd
        dd_sensitivity = max(0, dd_increase / (original_max_dd + 1e-6))

        # Combined sensitivity score (0-100, higher is better/more robust)
        # Low profit CV and low DD sensitivity = high score
        robustness_factor = 1.0 / (1.0 + profit_cv + dd_sensitivity)
        param_sensitivity_score = float(robustness_factor * 100)
        param_sensitivity_score = max(0.0, min(100.0, param_sensitivity_score))

        return {
            "risk_of_ruin": risk_of_ruin,
            "max_drawdown_95pct": max_dd_95pct,
            "median_profit": median_profit,
            "param_sensitivity_score": param_sensitivity_score,
            "original_profit": original_profit,
            "iterations": iterations,
            "simulated_trades": num_trades
        }

    @staticmethod
    def calculate_robustness_score(
        trades: np.ndarray,
        iterations: int = 1000,
        initial_balance: float = 10000.0
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive robustness score combining all permutation methods.

        This method runs multiple Monte Carlo simulations and combines results
        into a single robustness score (0-100) indicating strategy resilience.

        The robustness score incorporates:
        - Trade shuffle stability (order independence)
        - Equity curve randomization resilience
        - Parameter sensitivity (noise tolerance)

        Args:
            trades: Array of profit/loss amounts from a backtest
            iterations: Number of simulations to run for each method
            initial_balance: Starting account balance

        Returns:
            Dictionary with comprehensive robustness metrics:
            - robustness_score: Overall score 0-100 (higher = more robust)
            - trade_shuffle_score: Score from trade shuffling method
            - equity_randomization_score: Score from equity curve method
            - parameter_noise_score: Score from parameter noise method
            - overall_risk_of_ruin: Combined risk of ruin across methods
            - worst_max_drawdown: Worst-case max drawdown across methods
            - recommendation: Qualitative assessment (excellent/good/fair/poor)
        """
        if len(trades) == 0:
            return {
                "robustness_score": 0.0,
                "trade_shuffle_score": 0.0,
                "equity_randomization_score": 0.0,
                "parameter_noise_score": 0.0,
                "overall_risk_of_ruin": 1.0,
                "worst_max_drawdown": 1.0,
                "recommendation": "insufficient_data"
            }

        # Ensure trades is a numpy array
        if not isinstance(trades, np.ndarray):
            trades = np.array(trades)

        # Run all three Monte Carlo methods
        shuffle_results = AdvancedMonteCarlo.trade_shuffle_with_ci(
            trades, iterations, initial_balance
        )
        equity_results = AdvancedMonteCarlo.equity_curve_randomization(
            trades, iterations, initial_balance
        )
        noise_results = AdvancedMonteCarlo.parameter_noise_injection(
            trades, noise_pct=0.10, iterations=iterations, initial_balance=initial_balance
        )

        # Calculate individual component scores (0-100 each)

        # 1. Trade Shuffle Score
        # Based on: low risk of ruin, tight confidence intervals, positive median profit
        shuffle_ror = shuffle_results["risk_of_ruin"]
        shuffle_ci_width = shuffle_results["max_dd_95pct_ci"][1] - shuffle_results["max_dd_95pct_ci"][0]
        shuffle_profit = shuffle_results["median_profit"]

        shuffle_score = 0.0
        if shuffle_ror < 0.05:  # Low risk of ruin
            shuffle_score += 40
        elif shuffle_ror < 0.10:
            shuffle_score += 30
        elif shuffle_ror < 0.20:
            shuffle_score += 20

        if shuffle_ci_width < 0.10:  # Tight CI = consistent behavior
            shuffle_score += 30
        elif shuffle_ci_width < 0.20:
            shuffle_score += 20
        elif shuffle_ci_width < 0.30:
            shuffle_score += 10

        if shuffle_profit > 0:  # Positive median profit
            shuffle_score += 30

        shuffle_score = min(100.0, shuffle_score)

        # 2. Equity Randomization Score
        # Based on: low risk of ruin, low max DD, positive median profit
        equity_ror = equity_results["risk_of_ruin"]
        equity_max_dd = equity_results["max_drawdown_95pct"]
        equity_profit = equity_results["median_profit"]

        equity_score = 0.0
        if equity_ror < 0.05:
            equity_score += 40
        elif equity_ror < 0.10:
            equity_score += 30
        elif equity_ror < 0.20:
            equity_score += 20

        if equity_max_dd < 0.15:  # Low max drawdown
            equity_score += 30
        elif equity_max_dd < 0.25:
            equity_score += 20
        elif equity_max_dd < 0.35:
            equity_score += 10

        if equity_profit > 0:
            equity_score += 30

        equity_score = min(100.0, equity_score)

        # 3. Parameter Noise Score
        # Use the calculated param_sensitivity_score directly
        noise_score = noise_results["param_sensitivity_score"]

        # Calculate overall robustness score (weighted average)
        # Weights: shuffle=0.35, equity=0.35, noise=0.30
        overall_score = (
            shuffle_score * 0.35 +
            equity_score * 0.35 +
            noise_score * 0.30
        )

        # Aggregate risk metrics
        overall_risk_of_ruin = max(
            shuffle_results["risk_of_ruin"],
            equity_results["risk_of_ruin"],
            noise_results["risk_of_ruin"]
        )

        worst_max_drawdown = max(
            shuffle_results["max_dd_95pct_ci"][1],  # Upper bound of 95% CI
            equity_results["max_drawdown_95pct"],
            noise_results["max_drawdown_95pct"]
        )

        # Generate qualitative recommendation
        if overall_score >= 80:
            recommendation = "excellent"
        elif overall_score >= 60:
            recommendation = "good"
        elif overall_score >= 40:
            recommendation = "fair"
        else:
            recommendation = "poor"

        return {
            "robustness_score": float(overall_score),
            "trade_shuffle_score": float(shuffle_score),
            "equity_randomization_score": float(equity_score),
            "parameter_noise_score": float(noise_score),
            "overall_risk_of_ruin": float(overall_risk_of_ruin),
            "worst_max_drawdown": float(worst_max_drawdown),
            "recommendation": recommendation
        }

    @staticmethod
    def worst_case_drawdown(
        trades: np.ndarray,
        iterations: int = 1000,
        initial_balance: float = 10000.0
    ) -> Dict[str, Any]:
        """
        Estimate worst-case drawdown at specified confidence levels.

        This method runs Monte Carlo simulations to estimate the worst-case
        drawdown at 95% and 99% confidence levels, providing conservative
        risk estimates for position sizing and risk management.

        Args:
            trades: Array of profit/loss amounts from a backtest
            iterations: Number of simulations to run
            initial_balance: Starting account balance

        Returns:
            Dictionary with worst-case drawdown estimates:
            - wc_drawdown_95pct: 95th percentile worst-case drawdown
            - wc_drawdown_99pct: 99th percentile worst-case drawdown
            - iterations: Number of simulations run
            - simulated_trades: Number of trades in each simulation
        """
        if len(trades) == 0:
            return {
                "wc_drawdown_95pct": 1.0,
                "wc_drawdown_99pct": 1.0,
                "iterations": iterations,
                "simulated_trades": 0
            }

        # Ensure trades is a numpy array
        if not isinstance(trades, np.ndarray):
            trades = np.array(trades)

        num_trades = len(trades)

        # Matrix of random samples (with replacement)
        # Shape: (iterations, num_trades)
        samples = np.random.choice(trades, size=(iterations, num_trades), replace=True)

        # Calculate equity curves for all iterations
        # Shape: (iterations, num_trades + 1)
        equity_curves = np.zeros((iterations, num_trades + 1))
        equity_curves[:, 0] = initial_balance
        equity_curves[:, 1:] = initial_balance + np.cumsum(samples, axis=1)

        # Calculate Peak Equity for each curve to get Drawdown
        # Shape: (iterations, num_trades + 1)
        peaks = np.maximum.accumulate(equity_curves, axis=1)
        drawdowns = (peaks - equity_curves) / peaks

        # Maximum drawdown for each iteration
        # Shape: (iterations,)
        iter_max_dds = np.max(drawdowns, axis=1)

        # Calculate worst-case drawdown at 95% and 99% confidence levels
        wc_drawdown_95pct = float(np.percentile(iter_max_dds, 95))
        wc_drawdown_99pct = float(np.percentile(iter_max_dds, 99))

        return {
            "wc_drawdown_95pct": wc_drawdown_95pct,
            "wc_drawdown_99pct": wc_drawdown_99pct,
            "iterations": iterations,
            "simulated_trades": num_trades
        }
