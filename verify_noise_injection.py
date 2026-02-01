"""Verification script for parameter noise injection method"""
import numpy as np
from StrategyFactory.backtesting.monte_carlo_advanced import AdvancedMonteCarlo

trades = np.array([100, -50, 75, -25, 50])
result = AdvancedMonteCarlo.parameter_noise_injection(trades, noise_pct=0.10, iterations=1000)

print('Noise injection:', 'param_sensitivity_score' in result)
print('Parameter sensitivity score:', result.get('param_sensitivity_score'))
print('All keys:', list(result.keys()))
