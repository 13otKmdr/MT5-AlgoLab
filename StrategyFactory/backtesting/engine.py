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
    from .spread_calculator import SpreadCalculator
except ImportError:
    # Use full path if relative import fails (e.g. when running from execution/)
    from StrategyFactory.backtesting.position import Position
    from StrategyFactory.backtesting.metrics import PerformanceMetrics
    from StrategyFactory.backtesting.spread_calculator import SpreadCalculator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BacktestEngine:
    """Backtesting engine for strategy evaluation"""
    
    def __init__(self, strategy, initial_balance: float = 10000, lot_size: float = 0.01,
                 trail_mult: float = 1.0, use_trailing: bool = True, spread_config: Optional[dict] = None,
                 symbol: str = "EURUSD"):
        """
        Initialize backtesting engine

        Args:
            strategy: Strategy instance (e.g., TrixAroonEmaStrategy)
            initial_balance: Starting account balance
            lot_size: Position size in lots
            trail_mult: ATR multiplier for trailing stop (default 1.0)
            use_trailing: Use trailing stop instead of exit indicator (default True)
            spread_config: Configuration for spread simulation (default None)
            symbol: Symbol name for spread lookup (default 'EURUSD')
        """
        self.strategy = strategy
        self.initial_balance = initial_balance
        self.lot_size = lot_size
        self.trail_mult = trail_mult
        self.use_trailing = use_trailing
        self.spread_config = spread_config
        self.symbol = symbol

        self.positions = []
        self.current_position = None
        self.balance = initial_balance

        # Initialize spread calculator if config provided
        self.spread_calculator = None
        if spread_config is not None:
            self.spread_calculator = SpreadCalculator(config_path=spread_config)
            logger.info(f"Spread calculator initialized for {symbol}")

        # Log if news filter is enabled in strategy
        if hasattr(strategy, 'news_filter_enabled') and strategy.news_filter_enabled:
            logger.info(f"News filter enabled: {strategy.news_hours_before}h before, "
                       f"{strategy.news_hours_after}h after, "
                       f"impacts: {strategy.news_impact_filter}")
        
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
                    # Apply spread adjustment to exit price if calculator is available
                    exit_spread = 0.0
                    if self.spread_calculator is not None:
                        # Get timestamp for spread calculation
                        if hasattr(data.index, 'to_pydatetime'):
                            timestamp = data.index[i]
                        else:
                            timestamp = pd.Timestamp(data.index[i])

                        # Determine direction from position
                        # If direction is already set (after TP1), use it
                        # Otherwise, determine from entry_price vs TP/SL
                        if self.current_position.direction is not None:
                            direction = 'long' if self.current_position.direction == 1 else 'short'
                        elif self.current_position.take_profit is not None:
                            # TP > entry means long, TP < entry means short
                            direction = 'long' if self.current_position.take_profit > self.current_position.entry_price else 'short'
                        else:
                            # Default to long if we can't determine
                            direction = 'long'

                        # Adjust exit price for spread
                        adjusted_exit_price, exit_spread = self.spread_calculator.adjust_exit_price(
                            self.symbol, exit_price, timestamp, direction
                        )
                    else:
                        adjusted_exit_price = exit_price

                    # Handle Exits
                    if exit_reason == "take_profit":
                        # TP1 HIT -> Partial Close + Activate Trailing
                        self.current_position.close_partial(i, adjusted_exit_price, percent=0.5, exit_spread=exit_spread)

                        # Set direction for trailing
                        self.current_position.direction = 1 if adjusted_exit_price > self.current_position.entry_price else -1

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
                        self.current_position.close(i, adjusted_exit_price, exit_reason, exit_spread=exit_spread)
                        self.balance += self.current_position.profit
                        self.positions.append(self.current_position)
                        self.current_position = None

                    elif exit_reason == "end_of_data": # Fallback
                        self.current_position.close(i, adjusted_exit_price, exit_reason, exit_spread=exit_spread)
                        self.balance += self.current_position.profit
                        self.positions.append(self.current_position)
                        self.current_position = None
            
            # Check for new entry (only if no open position)
            if self.current_position is None:
                if self.strategy.get_entry_signal(i):
                    # Open new position
                    raw_entry_price = data['close'].iloc[i]
                    stop_loss, take_profit = self.strategy.get_exit_levels(raw_entry_price, i)

                    # Apply spread adjustment if calculator is available
                    entry_spread = 0.0
                    if self.spread_calculator is not None:
                        # Get timestamp for spread calculation
                        if hasattr(data.index, 'to_pydatetime'):
                            timestamp = data.index[i]
                        else:
                            timestamp = pd.Timestamp(data.index[i])

                        # Determine direction from TP/SL levels
                        # Long: TP > entry_price, Short: TP < entry_price
                        direction = 'long' if take_profit > raw_entry_price else 'short'

                        # Adjust entry price for spread
                        adjusted_entry_price, entry_spread = self.spread_calculator.adjust_entry_price(
                            self.symbol, raw_entry_price, timestamp, direction
                        )
                    else:
                        adjusted_entry_price = raw_entry_price

                    # Recalculate SL/TP based on adjusted entry price
                    # (SL/TP should be based on the actual execution price, not the mid price)
                    if self.spread_calculator is not None and entry_spread > 0:
                        stop_loss, take_profit = self.strategy.get_exit_levels(adjusted_entry_price, i)

                    self.current_position = Position(
                        entry_index=i,
                        entry_price=adjusted_entry_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        lot_size=self.lot_size,
                        entry_spread=entry_spread
                    )
        
        # Close any remaining open position at end of data
        if self.current_position is not None:
            final_index = len(data) - 1
            final_price = data['close'].iloc[final_index]

            # Apply spread adjustment to final exit if calculator is available
            final_exit_spread = 0.0
            if self.spread_calculator is not None:
                # Get timestamp for spread calculation
                if hasattr(data.index, 'to_pydatetime'):
                    timestamp = data.index[final_index]
                else:
                    timestamp = pd.Timestamp(data.index[final_index])

                # Determine direction from position
                if self.current_position.direction is not None:
                    direction = 'long' if self.current_position.direction == 1 else 'short'
                elif self.current_position.take_profit is not None:
                    direction = 'long' if self.current_position.take_profit > self.current_position.entry_price else 'short'
                else:
                    direction = 'long'

                # Adjust exit price for spread
                adjusted_final_price, final_exit_spread = self.spread_calculator.adjust_exit_price(
                    self.symbol, final_price, timestamp, direction
                )
            else:
                adjusted_final_price = final_price

            self.current_position.close(final_index, adjusted_final_price, "end_of_data", exit_spread=final_exit_spread)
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
