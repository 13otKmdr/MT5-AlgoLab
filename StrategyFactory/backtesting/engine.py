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
    from .slippage_models import SlippageModel, create_slippage_model
except ImportError:
    # Use full path if relative import fails (e.g. when running from execution/)
    from StrategyFactory.backtesting.position import Position
    from StrategyFactory.backtesting.metrics import PerformanceMetrics
    from StrategyFactory.backtesting.slippage_models import SlippageModel, create_slippage_model

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BacktestEngine:
    """Backtesting engine for strategy evaluation"""
    
    def __init__(self, strategy, initial_balance: float = 10000, lot_size: float = 0.01,
                 trail_mult: float = 1.0, use_trailing: bool = True,
                 slippage_model: Optional[SlippageModel] = None):
        """
        Initialize backtesting engine

        Args:
            strategy: Strategy instance (e.g., TrixAroonEmaStrategy)
            initial_balance: Starting account balance
            lot_size: Position size in lots
            trail_mult: ATR multiplier for trailing stop (default 1.0)
            use_trailing: Use trailing stop instead of exit indicator (default True)
            slippage_model: Optional slippage model for realistic trade execution simulation
                           (default None for no slippage)
        """
        self.strategy = strategy
        self.initial_balance = initial_balance
        self.lot_size = lot_size
        self.trail_mult = trail_mult
        self.use_trailing = use_trailing
        self.slippage_model = slippage_model

        self.positions = []
        self.current_position = None
        self.balance = initial_balance

        # Log if news filter is enabled in strategy
        if hasattr(strategy, 'news_filter_enabled') and strategy.news_filter_enabled:
            logger.info(f"News filter enabled: {strategy.news_hours_before}h before, "
                       f"{strategy.news_hours_after}h after, "
                       f"impacts: {strategy.news_impact_filter}")

        # Log slippage model
        if self.slippage_model is not None:
            logger.info(f"Slippage model enabled: {self.slippage_model}")
        else:
            logger.info("Slippage model disabled (no slippage applied)")
        
    def run(self, price_data: pd.DataFrame, 
            start_index: int = 0,
            end_index: Optional[int] = None) -> dict:
        """
        Run backtest on historical data within a specific window.
        
        Args:
            price_data: DataFrame with OHLCV data (Full history recommended)
            start_index: Index to start trading (inclusive)
            end_index: Index to stop trading (exclusive)
            
        Returns:
            Dictionary with backtest results and metrics
        """
        # Create a working copy to avoid modifying original
        data = price_data.copy()
        
        # Set window defaults
        if end_index is None:
            end_index = len(data)
            
        # Validate window
        start_index = max(0, start_index)
        end_index = min(len(data), end_index)
        
        logger.info(f"Running test window: {start_index} to {end_index} ({end_index - start_index} bars)")
            
        logger.info(f"Strategy: {self.strategy.get_strategy_info()['name']}")
        
        # Calculate indicators
        self.strategy.calculate_indicators(data)
        
        # Reset state
        self.positions = []
        self.current_position = None
        self.balance = self.initial_balance
        
        # Iterate through bars in the specified window
        # Note: indicators are calculated on FULL data above, but we only trade in the window
        for i in range(start_index, end_index):
            # Check if we have an open position
            if self.current_position is not None:
                # Dynamic Management
                current_sl = self.current_position.stop_loss
                current_tp = self.current_position.take_profit
                runner_mode = False

                # If partial taken, TP is removed (Runner Mode)
                if self.current_position.is_partial_closed:
                    current_tp = None
                    runner_mode = self.use_trailing

                    # Update trailing stop if active
                    if self.current_position.trailing_active:
                        current_atr = self.strategy.atr[i]
                        current_sl = self.current_position.update_trailing_stop(
                            data['high'].iloc[i],
                            data['low'].iloc[i],
                            current_atr,
                            self.trail_mult
                        )

                exit_triggered, exit_price, exit_reason = self.strategy.check_exit(
                    self.current_position.entry_index,
                    i,
                    self.current_position.entry_price,
                    current_sl,
                    current_tp,
                    runner_mode=runner_mode
                )
                
                if exit_triggered:
                    # Apply slippage to exit price if slippage model is enabled
                    if self.slippage_model is not None:
                        # Determine position direction if not already set
                        if self.current_position.direction is None:
                            # Determine from SL/TP levels
                            if (self.current_position.stop_loss < self.current_position.entry_price and
                                self.current_position.entry_price < self.current_position.take_profit):
                                direction = 1  # Long
                            elif (self.current_position.take_profit < self.current_position.entry_price and
                                  self.current_position.entry_price < self.current_position.stop_loss):
                                direction = -1  # Short
                            else:
                                direction = 1  # Default to long
                        else:
                            direction = self.current_position.direction

                        # Get parameters for slippage calculation
                        atr = self.strategy.atr[i] if hasattr(self.strategy, 'atr') else None
                        timestamp = data.index[i] if hasattr(data.index, '__getitem__') else None

                        # Calculate slippage amount
                        slippage_pips = self.slippage_model.calculate_slippage(
                            exit_price, atr, timestamp
                        )

                        # Apply slippage against trade direction (worse exit price)
                        # Long: sell lower, Short: buy higher
                        if direction == 1:  # Long - sell lower
                            exit_price -= slippage_pips
                        else:  # Short - buy higher
                            exit_price += slippage_pips

                    # Handle Exits
                    if exit_reason == "take_profit":
                        # TP1 HIT -> Partial Close + Activate Trailing
                        self.current_position.close_partial(i, exit_price, percent=0.5)

                        # Set direction for trailing
                        self.current_position.direction = 1 if exit_price > self.current_position.entry_price else -1

                        if self.use_trailing:
                            # Activate trailing stop mode
                            self.current_position.trailing_active = True
                            # Initialize trailing high/low from current bar
                            self.current_position.trailing_high = data['high'].iloc[i]
                            self.current_position.trailing_low = data['low'].iloc[i]
                            # Initialize trailing SL at breakeven
                            self.current_position.trailing_sl = self.current_position.entry_price
                            self.current_position.stop_loss = self.current_position.entry_price
                        else:
                            # Fallback to breakeven (original behavior)
                            self.current_position.stop_loss = self.current_position.entry_price

                        # Remove TP (Runner runs free)
                        self.current_position.take_profit = None

                    elif exit_reason in ["stop_loss", "max_hold", "exit_indicator", "trailing_stop"]:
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

                    # Apply slippage to entry price if slippage model is enabled
                    if self.slippage_model is not None:
                        # Determine trade direction from SL/TP levels
                        # Long: SL < entry < TP, Short: TP < entry < SL
                        if stop_loss < entry_price < take_profit:
                            direction = 1  # Long position
                        elif take_profit < entry_price < stop_loss:
                            direction = -1  # Short position
                        else:
                            direction = 1  # Default to long if unclear

                        # Get parameters for slippage calculation
                        atr = self.strategy.atr[i] if hasattr(self.strategy, 'atr') else None
                        timestamp = data.index[i] if hasattr(data.index, '__getitem__') else None

                        # Calculate slippage amount
                        slippage_pips = self.slippage_model.calculate_slippage(
                            entry_price, atr, timestamp
                        )

                        # Apply slippage against trade direction (worse execution price)
                        if direction == 1:  # Long - buy higher
                            entry_price += slippage_pips
                        else:  # Short - sell lower
                            entry_price -= slippage_pips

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

            # Apply slippage to final exit price if slippage model is enabled
            if self.slippage_model is not None:
                # Determine position direction
                if self.current_position.direction is None:
                    # Determine from SL/TP levels
                    if (self.current_position.stop_loss < self.current_position.entry_price and
                        self.current_position.entry_price < self.current_position.take_profit):
                        direction = 1  # Long
                    elif (self.current_position.take_profit < self.current_position.entry_price and
                          self.current_position.entry_price < self.current_position.stop_loss):
                        direction = -1  # Short
                    else:
                        direction = 1  # Default to long
                else:
                    direction = self.current_position.direction

                # Get parameters for slippage calculation
                atr = self.strategy.atr[final_index] if hasattr(self.strategy, 'atr') else None
                timestamp = data.index[final_index] if hasattr(data.index, '__getitem__') else None

                # Calculate slippage amount
                slippage_pips = self.slippage_model.calculate_slippage(
                    final_price, atr, timestamp
                )

                # Apply slippage against trade direction (worse exit price)
                # Long: sell lower, Short: buy higher
                if direction == 1:  # Long - sell lower
                    final_price -= slippage_pips
                else:  # Short - buy higher
                    final_price += slippage_pips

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
                "bars_total": len(data),
                "window": f"{start_index}:{end_index}"
            }
        }
