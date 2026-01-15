"""
Unit tests for PerformanceCalculator
"""
import pytest
import numpy as np
from logic.statistics import PerformanceCalculator

@pytest.fixture
def calculator():
    return PerformanceCalculator(min_win_rate=0.4, min_edge_score=1.0)

def test_calculate_all_metrics(calculator):
    stats = {
        "total_trades": 10,
        "wins": 6,
        "losses": 4,
        "win_rate": 0.6,
        "total_pips": 100.0,
        "avg_win_pips": 30.0,
        "avg_loss_pips": -20.0,
        "pips_array": np.array([30, 30, 30, 30, 30, 30, -20, -20, -20, -20])
    }
    
    metrics = calculator.calculate_all_metrics(stats)
    
    assert metrics["win_rate"] == 0.6
    assert metrics["profit_factor"] > 1.0
    assert metrics["edge_score"] > 1.0
    assert "sharpe_ratio" in metrics

def test_passes_filter(calculator):
    metrics = {
        "win_rate": 0.5,
        "edge_score": 1.2
    }
    assert calculator.passes_filter(metrics) == True
    
    fail_metrics = {
        "win_rate": 0.3,
        "edge_score": 0.8
    }
    assert calculator.passes_filter(fail_metrics) == False
