"""
Statistics and Performance Metrics
Calculates Edge Score and filters strategy candidates
"""
import numpy as np
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class PerformanceCalculator:
    """Calculates performance metrics for strategy evaluation"""
    
    def __init__(self, min_win_rate: float = 0.50, min_edge_score: float = 1.0):
        self.min_win_rate = min_win_rate
        self.min_edge_score = min_edge_score
    
    def calculate_edge_score(self, stats: Dict) -> float:
        """
        Calculate Edge Score for a strategy
        Edge Score = (Win Rate * Avg Win) / (Loss Rate * Avg Loss)
        Higher is better. > 1.0 means positive expectancy
        """
        if stats["total_trades"] == 0 or stats["losses"] == 0:
            return 0.0
        
        win_rate = stats["win_rate"]
        loss_rate = 1.0 - win_rate
        
        if loss_rate == 0 or stats["avg_loss_pips"] == 0:
            return 0.0
        
        avg_win = abs(stats["avg_win_pips"])
        avg_loss = abs(stats["avg_loss_pips"])
        
        edge_score = (win_rate * avg_win) / (loss_rate * avg_loss)
        return edge_score
    
    def calculate_profit_factor(self, stats: Dict) -> float:
        """Calculate Profit Factor = Gross Profit / Gross Loss"""
        if "pips_array" not in stats:
            return 0.0
        
        pips = stats["pips_array"]
        gross_profit = np.sum(pips[pips > 0])
        gross_loss = abs(np.sum(pips[pips < 0]))
        
        if gross_loss == 0:
            return 0.0
        
        return gross_profit / gross_loss
    
    def calculate_sharpe_ratio(self, stats: Dict, risk_free_rate: float = 0.0) -> float:
        """Calculate Sharpe Ratio = (Mean Return - Risk Free Rate) / Std Dev"""
        if "pips_array" not in stats or len(stats["pips_array"]) < 2:
            return 0.0
        
        pips = stats["pips_array"]
        mean_return = np.mean(pips)
        std_dev = np.std(pips)
        
        if std_dev == 0:
            return 0.0
        
        return (mean_return - risk_free_rate) / std_dev
    
    def calculate_max_drawdown(self, stats: Dict) -> float:
        """Calculate maximum drawdown in pips"""
        if "pips_array" not in stats:
            return 0.0
        
        pips = stats["pips_array"]
        cumulative = np.cumsum(pips)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = running_max - cumulative
        
        return np.max(drawdown) if len(drawdown) > 0 else 0.0
    
    def calculate_expectancy(self, stats: Dict) -> float:
        """Calculate expectancy = (Win Rate * Avg Win) - (Loss Rate * Avg Loss)"""
        win_rate = stats["win_rate"]
        loss_rate = 1.0 - win_rate
        avg_win = stats["avg_win_pips"]
        avg_loss = abs(stats["avg_loss_pips"])
        
        return (win_rate * avg_win) - (loss_rate * avg_loss)
    
    def calculate_all_metrics(self, stats: Dict) -> Dict:
        """Calculate all performance metrics"""
        return {
            **stats,
            "edge_score": self.calculate_edge_score(stats),
            "profit_factor": self.calculate_profit_factor(stats),
            "sharpe_ratio": self.calculate_sharpe_ratio(stats),
            "max_drawdown_pips": self.calculate_max_drawdown(stats),
            "expectancy_pips": self.calculate_expectancy(stats)
        }
    
    def passes_filter(self, metrics: Dict) -> bool:
        """Check if strategy passes minimum thresholds"""
        return (metrics["win_rate"] >= self.min_win_rate and 
                metrics["edge_score"] >= self.min_edge_score)
    
    def rank_strategies(self, strategies: List[Dict], sort_by: str = "edge_score") -> List[Dict]:
        """
        Rank strategies by performance metric
        
        Args:
            strategies: List of strategy metrics
            sort_by: Metric to sort by (edge_score, win_rate, profit_factor, etc.)
        
        Returns:
            Sorted list of strategies (best first)
        """
        return sorted(strategies, key=lambda x: x.get(sort_by, 0), reverse=True)
