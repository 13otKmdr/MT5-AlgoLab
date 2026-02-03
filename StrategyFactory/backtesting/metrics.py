"""
Performance Metrics Calculator
Calculates comprehensive trading performance metrics
"""
import numpy as np
from typing import List


class PerformanceMetrics:
    """Calculate trading performance metrics"""
    
    @staticmethod
    def calculate_metrics(positions: List, initial_balance: float = 10000, news_filter_data: dict = None) -> dict:
        """
        Calculate comprehensive performance metrics

        Args:
            positions: List of Position objects
            initial_balance: Starting account balance
            news_filter_data: Optional dict with news filter metrics:
                - entries_blocked_by_news: int
                - news_events_encountered: int
                - news_filter_effectiveness: float

        Returns:
            Dictionary of performance metrics including:
                - total_entry_spread_cost: Total spread costs on entry
                - total_exit_spread_cost: Total spread costs on exit
                - total_spread_cost: Total spread costs across all trades (entry + exit)
                - avg_entry_spread_cost: Average entry spread cost per trade
                - avg_exit_spread_cost: Average exit spread cost per trade
                - avg_spread_cost: Average spread cost per trade
        """
        # Extract news filter metrics with defaults
        if news_filter_data:
            entries_blocked_by_news = news_filter_data.get('entries_blocked_by_news', 0)
            news_events_encountered = news_filter_data.get('news_events_encountered', 0)
            news_filter_effectiveness = news_filter_data.get('news_filter_effectiveness', 0.0)
        else:
            entries_blocked_by_news = 0
            news_events_encountered = 0
            news_filter_effectiveness = 0.0

        if not positions:
            return {
                "total_trades": 0,
                "wins": 0,
                "losses": 0,
                "win_rate": 0.0,
                "total_pips": 0.0,
                "avg_pips": 0.0,
                "edge_score": 0.0,
                "total_profit": 0.0,
                "max_drawdown": 0.0,
                "max_drawdown_pct": 0.0,
                "sharpe_ratio": 0.0,
                "profit_factor": 0.0,
<<<<<<< HEAD
                "total_slippage": 0.0,
                "avg_slippage_per_trade": 0.0,
                "slippage_impact_pct": 0.0,
=======
                "total_entry_spread_cost": 0.0,
                "total_exit_spread_cost": 0.0,
                "total_spread_cost": 0.0,
                "avg_entry_spread_cost": 0.0,
                "avg_exit_spread_cost": 0.0,
                "avg_spread_cost": 0.0,
>>>>>>> auto-claude/008-spread-widening-simulation
                "entries_blocked_by_news": int(entries_blocked_by_news),
                "news_events_encountered": int(news_events_encountered),
                "news_filter_effectiveness": float(news_filter_effectiveness)
            }
        
        # Basic metrics
        total_trades = len(positions)
        wins = sum(1 for p in positions if p.is_winner())
        losses = total_trades - wins
        win_rate = wins / total_trades if total_trades > 0 else 0
        
        # Pips metrics
        total_pips = sum(p.pips for p in positions)
        avg_pips = total_pips / total_trades if total_trades > 0 else 0
        edge_score = win_rate * 2 - 1

        # Spread cost metrics
        total_entry_spread_cost = sum(
            getattr(p, 'entry_spread_cost', 0.0) for p in positions
        )
        total_exit_spread_cost = sum(
            getattr(p, 'exit_spread_cost', 0.0) for p in positions
        )
        total_spread_cost = sum(
            getattr(p, 'total_spread_cost', 0.0) for p in positions
        )
        avg_entry_spread_cost = total_entry_spread_cost / total_trades if total_trades > 0 else 0
        avg_exit_spread_cost = total_exit_spread_cost / total_trades if total_trades > 0 else 0
        avg_spread_cost = total_spread_cost / total_trades if total_trades > 0 else 0

        # Profit metrics
        total_profit = sum(p.profit for p in positions)
        gross_profit = sum(p.profit for p in positions if p.profit > 0)
        gross_loss = abs(sum(p.profit for p in positions if p.profit < 0))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        
        # Equity curve and drawdown
        equity_curve = [initial_balance]
        for p in positions:
            equity_curve.append(equity_curve[-1] + p.profit)
        
        equity_array = np.array(equity_curve)
        running_max = np.maximum.accumulate(equity_array)
        drawdown = running_max - equity_array
        max_drawdown = np.max(drawdown)
        max_drawdown_pct = (max_drawdown / initial_balance) * 100 if initial_balance > 0 else 0
        
        # Sharpe ratio (simplified - assumes daily returns)
        returns = [p.profit for p in positions]
        avg_return = np.mean(returns) if returns else 0
        std_return = np.std(returns) if returns else 0
        sharpe_ratio = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0
        
        # Recovery factor
        recovery_factor = total_profit / max_drawdown if max_drawdown > 0 else 0
        
        # Hold time metrics
        hold_times = [p.get_hold_time() for p in positions]
        avg_hold_time = np.mean(hold_times) if hold_times else 0
        max_hold_time = np.max(hold_times) if hold_times else 0
        
        # Consecutive wins/losses
        consecutive_wins = PerformanceMetrics._max_consecutive(positions, True)
        consecutive_losses = PerformanceMetrics._max_consecutive(positions, False)

        # Slippage metrics
        total_slippage = sum(getattr(p, 'total_slippage', 0.0) for p in positions)
        avg_slippage_per_trade = total_slippage / total_trades if total_trades > 0 else 0
        slippage_impact_pct = (total_slippage / abs(total_profit) * 100) if total_profit != 0 else 0

        return {
            "total_trades": int(total_trades),
            "wins": int(wins),
            "losses": int(losses),
            "win_rate": float(win_rate),
            "total_pips": float(total_pips),
            "avg_pips": float(avg_pips),
            "edge_score": float(edge_score),
            "total_profit": float(total_profit),
            "gross_profit": float(gross_profit),
            "gross_loss": float(gross_loss),
            "profit_factor": float(profit_factor),
            "max_drawdown": float(max_drawdown),
            "max_drawdown_pct": float(max_drawdown_pct),
            "sharpe_ratio": float(sharpe_ratio),
            "recovery_factor": float(recovery_factor),
            "avg_hold_time": float(avg_hold_time),
            "max_hold_time": float(max_hold_time),
            "consecutive_wins": int(consecutive_wins),
            "consecutive_losses": int(consecutive_losses),
            "final_balance": float(equity_curve[-1]),
            "return_pct": float(((equity_curve[-1] - initial_balance) / initial_balance) * 100),
<<<<<<< HEAD
            "total_slippage": float(total_slippage),
            "avg_slippage_per_trade": float(avg_slippage_per_trade),
            "slippage_impact_pct": float(slippage_impact_pct),
=======
            "total_entry_spread_cost": float(total_entry_spread_cost),
            "total_exit_spread_cost": float(total_exit_spread_cost),
            "total_spread_cost": float(total_spread_cost),
            "avg_entry_spread_cost": float(avg_entry_spread_cost),
            "avg_exit_spread_cost": float(avg_exit_spread_cost),
            "avg_spread_cost": float(avg_spread_cost),
>>>>>>> auto-claude/008-spread-widening-simulation
            "entries_blocked_by_news": int(entries_blocked_by_news),
            "news_events_encountered": int(news_events_encountered),
            "news_filter_effectiveness": float(news_filter_effectiveness)
        }
    
    @staticmethod
    def _max_consecutive(positions: List, is_win: bool) -> int:
        """Calculate maximum consecutive wins or losses"""
        max_consecutive = 0
        current_consecutive = 0
        
        for p in positions:
            if p.is_winner() == is_win:
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 0
        
        return max_consecutive
