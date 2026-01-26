"""
Robustness testing module for Strategy Factory
Provides Monte Carlo simulations and other validation tools
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Any

class MonteCarloSimulator:
    """Simulates various trade outcome scenarios to assess risk"""
    
    @staticmethod
    def run(trades: List[float], iterations: int = 1000, initial_balance: float = 10000.0) -> Dict[str, Any]:
        """
        Run Monte Carlo simulation on a list of trade profits/losses
        
        Args:
            trades: List of profit/loss amounts from a backtest
            iterations: Number of simulations to run
            initial_balance: Starting account balance
            
        Returns:
            Dictionary with robustness metrics
        """
        if not trades:
            return {
                "risk_of_ruin": 1.0,
                "max_drawdown_95pct": 1.0,
                "median_profit": 0.0
            }
            
        trade_array = np.array(trades)
        num_trades = len(trade_array)
        
        # Matrix of random samples (with replacement)
        # Shape: (iterations, num_trades)
        samples = np.random.choice(trade_array, size=(iterations, num_trades), replace=True)
        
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
