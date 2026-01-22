"""
Backtesting Engine
Simulates strategy execution on historical data with split support
"""
import sys
from pathlib import Path
import pandas as pd
import logging
from typing import List, Optional, Tuple

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "DiscoveryEngine"))

from bridge.mt5_client import MT5Client

try:
    from .position import Position
    from .metrics import PerformanceMetrics
except ImportError:
    # Use full path if relative import fails (e.g. when running from execution/)
    from StrategyFactory.backtesting.position import Position
    from StrategyFactory.backtesting.metrics import PerformanceMetrics

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BacktestEngine:
    """Backtesting engine for strategy evaluation"""
    
    def __init__(self, strategy, initial_balance: float = 10000, lot_size: float = 0.01):
        """
        Initialize backtesting engine
        
        Args:
            strategy: Strategy instance (e.g., TrixAroonEmaStrategy)
            initial_balance: Starting account balance
            lot_size: Position size in lots
        """
        self.strategy = strategy
        self.initial_balance = initial_balance
        self.lot_size = lot_size
        
        self.positions = []
        self.current_position = None
        self.balance = initial_balance
        
    def run(self, price_data: pd.DataFrame, 
            split_ratio: Optional[float] = None, 
            split_type: str = 'in_sample') -> dict:
        """
        Run backtest on historical data with optional splitting
        
        Args:
            price_data: DataFrame with OHLCV data
            split_ratio: Ratio to split data (e.g., 0.7 for 70% in-sample)
            split_type: 'in_sample' or 'out_of_sample'
            
        Returns:
            Dictionary with backtest results and metrics
        """
        # Handle data splitting
        if split_ratio is not None:
            split_idx = int(len(price_data) * split_ratio)
            if split_type == 'in_sample':
                data = price_data.iloc[:split_idx].copy()
                logger.info(f"Running IN-SAMPLE test ({split_ratio:.0%}): {len(data)} bars")
            else:
                data = price_data.iloc[split_idx:].copy()
                data.reset_index(drop=True, inplace=True)
                logger.info(f"Running OUT-OF-SAMPLE test ({1-split_ratio:.0%}): {len(data)} bars")
        else:
            data = price_data.copy()
            logger.info(f"Running FULL DATA test: {len(data)} bars")
            
        logger.info(f"Strategy: {self.strategy.get_strategy_info()['name']}")
        
        # Calculate indicators
        self.strategy.calculate_indicators(data)
        
        # Reset state
        self.positions = []
        self.current_position = None
        self.balance = self.initial_balance
        
        # Iterate through bars
        for i in range(len(data)):
            # Check if we have an open position
            if self.current_position is not None:
                # Check for exit
                # Need to update strat check_exit signature? No, we inferred direction.
                
                # Dynamic Management
                current_sl = self.current_position.stop_loss
                current_tp = self.current_position.take_profit
                
                # If partial taken, TP is removed (Runner Mode)
                if self.current_position.is_partial_closed:
                    current_tp = None
                
                exit_triggered, exit_price, exit_reason = self.strategy.check_exit(
                    self.current_position.entry_index,
                    i,
                    self.current_position.entry_price,
                    current_sl,
                    current_tp
                )
                
                if exit_triggered:
                    # Handle Exits
                    if exit_reason == "take_profit":
                        # TP1 HIT -> Partial Close + Move SL to BE
                        self.current_position.close_partial(i, exit_price, percent=0.5)
                        
                        # Move SL to Breakeven
                        # Adjust slightly for spread if possible, but pure BE for now
                        self.current_position.stop_loss = self.current_position.entry_price
                        
                        # Remove TP (Runner runs free)
                        self.current_position.take_profit = None
                        
                        # Log/Track?
                        # Continue holding...
                        pass
                        
                    elif exit_reason in ["stop_loss", "max_hold", "exit_indicator"]:
                        # Full Close (Remainder)
                        self.current_position.close(i, exit_price, exit_reason)
                        self.balance += self.current_position.profit
                        self.positions.append(self.current_position)
                        self.current_position = None
                        
                    elif exit_reason == "end_of_data": # Fallback
                        self.current_position.close(i, exit_price, exit_reason)
                        self.balance += self.current_position.profit
                        self.positions.append(self.current_position)
                        self.current_position = None
            
            # Check for new entry (only if no open position)
            if self.current_position is None:
                if self.strategy.get_entry_signal(i):
                    # Open new position
                    entry_price = data['close'].iloc[i]
                    stop_loss, take_profit = self.strategy.get_exit_levels(entry_price, i)
                    
                    self.current_position = Position(
                        entry_index=i,
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        lot_size=self.lot_size
                    )
        
        # Close any remaining open position at end of data
        if self.current_position is not None:
            final_index = len(data) - 1
            final_price = data['close'].iloc[final_index]
            self.current_position.close(final_index, final_price, "end_of_data")
            self.balance += self.current_position.profit
            self.positions.append(self.current_position)
        
        # Calculate metrics
        metrics = PerformanceMetrics.calculate_metrics(self.positions, self.initial_balance)
        
        return {
            "strategy_info": self.strategy.get_strategy_info(),
            "metrics": metrics,
            "positions": [p.to_dict() for p in self.positions],
            "initial_balance": self.initial_balance,
            "final_balance": self.balance,
            "data_info": {
                "bars": len(data),
                "split_type": split_type if split_ratio else "full"
            }
        }
