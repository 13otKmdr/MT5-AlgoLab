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
    from .spread_calculator import SpreadCalculator
except ImportError:
    # Use full path if relative import fails (e.g. when running from execution/)
    from StrategyFactory.backtesting.position import Position
    from StrategyFactory.backtesting.metrics import PerformanceMetrics
    from StrategyFactory.backtesting.slippage_models import SlippageModel, create_slippage_model
    from StrategyFactory.backtesting.spread_calculator import SpreadCalculator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BacktestEngine:
    """Backtesting engine for strategy evaluation"""
    
    def __init__(self, strategy, initial_balance: float = 10000, lot_size: float = 0.01,
                 trail_mult: float = 1.0, use_trailing: bool = True,
                 slippage_model: Optional[SlippageModel] = None,
                 spread_config: Optional[str] = None,
                 symbol: str = "EURUSD",
                 risk_pct: float = None):
        """
        Initialize backtesting engine

        Args:
            strategy: Strategy instance (e.g., TrixAroonEmaStrategy)
            initial_balance: Starting account balance
            lot_size: Position size in lots (ignored if risk_pct is set)
            trail_mult: ATR multiplier for trailing stop (default 1.0)
            use_trailing: Use trailing stop instead of exit indicator (default True)
            slippage_model: Optional slippage model for realistic trade execution simulation.
                           Can be used alone or combined with spread_config (default None)
            spread_config: Optional path to spread configuration file for realistic spread simulation
                          Can be used alone or combined with slippage_model (default None)
            symbol: Symbol name for spread lookup (default 'EURUSD')
            risk_pct: Risk percentage per trade (e.g., 0.02 for 2%). If set, lot_size is calculated dynamically.
        """
        self.strategy = strategy
        self.initial_balance = initial_balance
        self.lot_size = lot_size
        self.trail_mult = trail_mult
        self.use_trailing = use_trailing
        self.slippage_model = slippage_model
        self.spread_config = spread_config
        self.symbol = symbol
        self.risk_pct = risk_pct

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
        
        # Log slippage model
        if self.slippage_model is not None:
            logger.info(f"Slippage model enabled: {self.slippage_model}")
        else:
            logger.info("Slippage model disabled (no slippage applied)")
        
        # Log risk-based sizing
        if self.risk_pct is not None:
            logger.info(f"Risk-based position sizing enabled: {self.risk_pct*100:.1f}% per trade")
        else:
            logger.info(f"Fixed lot sizing: {self.lot_size} lots per trade")
    
    def calculate_lot_size(self, entry_price: float, stop_loss: float, direction: int) -> float:
        """
        Calculate position size based on risk percentage.
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            direction: 1 for long, -1 for short
            
        Returns:
            Lot size (minimum 0.01, maximum 10.0)
        """
        if self.risk_pct is None:
            return self.lot_size
        
        # Calculate stop loss distance in pips
        sl_distance = abs(entry_price - stop_loss)
        
        if sl_distance == 0:
            return self.lot_size  # Fallback to default
        
        # Risk amount in account currency
        risk_amount = self.balance * self.risk_pct
        
        # Pip value calculation (approximate for forex)
        # For JPY pairs, pip is 0.01; for others, pip is 0.0001
        symbol_upper = self.symbol.upper()
        if 'JPY' in symbol_upper:
            pip_size = 0.01
            # For JPY pairs, pip value per standard lot is approximately $1000/rate
            pip_value_per_lot = 1000.0 / entry_price if entry_price > 0 else 10.0
        else:
            pip_size = 0.0001
            # For non-JPY pairs, pip value per standard lot is approximately $10
            pip_value_per_lot = 10.0
        
        # SL distance in pips
        sl_pips = sl_distance / pip_size
        
        # Calculate lot size: risk_amount / (sl_pips * pip_value_per_lot)
        if sl_pips * pip_value_per_lot > 0:
            lot_size = risk_amount / (sl_pips * pip_value_per_lot)
        else:
            lot_size = self.lot_size
        
        # Clamp to reasonable bounds
        lot_size = max(0.01, min(10.0, lot_size))
        
        return round(lot_size, 2)
        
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
                    # START INTEGRATED SPREAD + SLIPPAGE ADJUSTMENT
                    
                    # Step 1: Apply spread adjustment to exit price if calculator is available
                    adjusted_exit_price = exit_price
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
                            direction_str = 'long' if self.current_position.direction == 1 else 'short'
                        elif self.current_position.take_profit is not None:
                            # TP > entry means long, TP < entry means short
                            direction_str = 'long' if self.current_position.take_profit > self.current_position.entry_price else 'short'
                        else:
                            # Default to long if we can't determine
                            direction_str = 'long'

                        # Adjust exit price for spread
                        adjusted_exit_price, exit_spread = self.spread_calculator.adjust_exit_price(
                            self.symbol, exit_price, timestamp, direction_str
                        )
                    else:
                        adjusted_exit_price = exit_price
                    
                    # Step 2: Apply slippage to the spread-adjusted exit price if slippage model is enabled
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
                            adjusted_exit_price, atr, timestamp
                        )

                        # Apply slippage against trade direction (worse exit price)
                        # Long: sell lower, Short: buy higher
                        if direction == 1:  # Long - sell lower
                            adjusted_exit_price -= slippage_pips
                        else:  # Short - buy higher
                            adjusted_exit_price += slippage_pips

                    # END INTEGRATED SPREAD + SLIPPAGE ADJUSTMENT
                    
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

                        # Reset state
                        self.balance += self.current_position.profit
                        self.positions.append(self.current_position)
                        self.current_position = None
                        
                        logger.debug(f"Closed position at index {i} ({exit_reason}): "
                                   f"Price={adjusted_exit_price:.5f}, PnL=${self.positions[-1].profit:.2f}, "
                                   f"Balance=${self.balance:.2f}")

            # Entry Logic
            if self.current_position is None:
                entry_triggered = self.strategy.get_entry_signal(i)

                if entry_triggered:
                    # START INTEGRATED SPREAD + SLIPPAGE ADJUSTMENT
                    
                    # Step 1: Get raw entry price from close
                    raw_entry_price = data['close'].iloc[i]
                    
                    # Step 2: Get initial SL/TP levels from strategy based on raw price
                    stop_loss, take_profit = self.strategy.get_exit_levels(raw_entry_price, i)
                    
                    # Step 3: Apply spread adjustment if calculator is available
                    entry_price = raw_entry_price
                    entry_spread = 0.0
                    
                    if self.spread_calculator is not None:
                        # Get timestamp for spread calculation
                        if hasattr(data.index, 'to_pydatetime'):
                            timestamp = data.index[i]
                        else:
                            timestamp = pd.Timestamp(data.index[i])

                        # Determine direction from TP/SL levels
                        # Long: TP > entry_price, Short: TP < entry_price
                        direction_str = 'long' if take_profit > raw_entry_price else 'short'

                        # Adjust entry price for spread
                        entry_price, entry_spread = self.spread_calculator.adjust_entry_price(
                            self.symbol, raw_entry_price, timestamp, direction_str
                        )
                        
                        # Recalculate SL/TP based on adjusted entry price
                        # (SL/TP should be based on the actual execution price, not the mid price)
                        if entry_spread > 0:
                            stop_loss, take_profit = self.strategy.get_exit_levels(entry_price, i)
                    else:
                        entry_price = raw_entry_price
                    
                    # Determine direction from TP/SL levels (needed for slippage and lot sizing)
                    direction = 1 if take_profit > entry_price else -1
                    
                    # Step 4: Apply slippage to entry price if slippage model is enabled
                    if self.slippage_model is not None:
                        # Get timestamp for slippage calculation
                        if hasattr(data.index, 'to_pydatetime'):
                            timestamp = data.index[i]
                        else:
                            timestamp = pd.Timestamp(data.index[i])

                        # Calculate slippage
                        slippage_pips = self.slippage_model.calculate_slippage(
                            entry_price, direction='entry', timestamp=timestamp
                        )

                        # Apply slippage (worsen execution price)
                        if direction == 1:  # Long - buy higher
                            entry_price += slippage_pips
                        else:  # Short - sell lower
                            entry_price -= slippage_pips
                    
                    # END INTEGRATED SPREAD + SLIPPAGE ADJUSTMENT
                    
                    # Calculate lot size (risk-based or fixed)
                    position_lot_size = self.calculate_lot_size(entry_price, stop_loss, direction)
                    
                    self.current_position = Position(
                        entry_index=i,
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        lot_size=position_lot_size,
                        entry_spread=entry_spread
                    )

                    logger.debug(f"Position opened at index {i}: Price={entry_price:.5f}, "
                               f"SL={stop_loss:.5f}, TP={take_profit:.5f}, Lots={position_lot_size}")

        # Close any remaining position at end of window
        if self.current_position is not None:
            final_price = data['close'].iloc[end_index - 1]
            
            # Apply spread and slippage to final exit price if enabled
            adjusted_final_price = final_price
            final_exit_spread = 0.0
            
            if self.spread_calculator is not None:
                # Determine direction
                direction_str = 'long' if self.current_position.direction == 1 else 'short'
                timestamp = data.index[end_index - 1]
                adjusted_final_price, final_exit_spread = self.spread_calculator.adjust_exit_price(
                    self.symbol, final_price, timestamp, direction_str
                )
            
            if self.slippage_model is not None:
                direction = self.current_position.direction if self.current_position.direction is not None else 1
                atr = self.strategy.atr[end_index - 1] if hasattr(self.strategy, 'atr') else None
                timestamp = data.index[end_index - 1]
                slippage_pips = self.slippage_model.calculate_slippage(
                    adjusted_final_price, atr, timestamp
                )
                if direction == 1:
                    adjusted_final_price -= slippage_pips
                else:
                    adjusted_final_price += slippage_pips
            
            self.current_position.close(end_index - 1, adjusted_final_price, "end_of_window", exit_spread=final_exit_spread)
            self.balance += self.current_position.profit
            self.positions.append(self.current_position)
            self.current_position = None

        # Calculate final metrics
        profit = sum(pos.profit for pos in self.positions)
        profit_pct = (profit / self.initial_balance) * 100
        final_balance = self.balance
        
        logger.info(f"Backtest complete: {len(self.positions)} trades, "
                   f"Total Profit: ${profit:.2f} ({profit_pct:.2f}%), "
                   f"Final Balance: ${final_balance:.2f}")
        
        return {
            'initial_balance': self.initial_balance,
            'final_balance': final_balance,
            'profit': profit,
            'profit_pct': profit_pct,
            'num_trades': len(self.positions),
            'positions': self.positions
        }
    
    def calculate_metrics(self) -> dict:
        """
        Calculate performance metrics using PerformanceMetrics class

        Returns:
            Dictionary with performance metrics
        """
        if not self.positions:
            return {}

        return PerformanceMetrics.calculate_metrics(self.positions, self.initial_balance)
    
    def get_trades_df(self) -> pd.DataFrame:
        """
        Convert trades to pandas DataFrame for analysis
        
        Returns:
            DataFrame with trade details
        """
        if not self.positions:
            return pd.DataFrame()
        
        trades_data = []
        for pos in self.positions:
            trades_data.append({
                'entry_index': pos.entry_index,
                'exit_index': pos.exit_index,
                'entry_price': pos.entry_price,
                'exit_price': pos.exit_price,
                'stop_loss': pos.stop_loss,
                'take_profit': pos.take_profit,
                'lot_size': pos.lot_size,
                'profit': pos.profit,
                'profit_pct': pos.profit_pct,
                'exit_reason': pos.exit_reason,
                'bars_held': pos.bars_held,
                'is_partial_closed': pos.is_partial_closed,
                'trailing_active': pos.trailing_active,
                'direction': pos.direction,
                'entry_spread': pos.entry_spread,
                'exit_spread': pos.exit_spread,
                'total_slippage': pos.total_slippage
            })
        
        return pd.DataFrame(trades_data)
