"""
Data Models for Strategy Monitoring Dashboard.

This module provides data classes for account metrics and positions
used throughout the dashboard application.
"""
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


@dataclass
class Position:
    """
    Represents a single trading position.

    Attributes:
        ticket: Unique position identifier
        symbol: Trading symbol (e.g., EURUSD, BTCUSD)
        type: Position type (BUY or SELL)
        volume: Position size in lots
        price_open: Entry price
        price_current: Current market price
        sl: Stop loss price
        tp: Take profit price
        profit: Current unrealized profit/loss
        comment: Position comment/strategy identifier
        open_time: Position open timestamp
    """
    ticket: int
    symbol: str
    type: str  # 'BUY' or 'SELL'
    volume: float
    price_open: float
    price_current: float
    sl: Optional[float]
    tp: Optional[float]
    profit: float
    comment: Optional[str]
    open_time: str

    @classmethod
    def from_mt5(cls, mt5_position) -> 'Position':
        """
        Create Position from MetaTrader5 position object.

        Args:
            mt5_position: MT5 position object from mt5.positions_get()

        Returns:
            Position: New Position instance
        """
        try:
            return cls(
                ticket=mt5_position.ticket,
                symbol=mt5_position.symbol,
                type='BUY' if mt5_position.type == 0 else 'SELL',
                volume=mt5_position.volume,
                price_open=mt5_position.price_open,
                price_current=mt5_position.price_current,
                sl=mt5_position.sl,
                tp=mt5_position.tp,
                profit=mt5_position.profit,
                comment=mt5_position.comment,
                open_time=datetime.fromtimestamp(mt5_position.time).isoformat()
            )
        except Exception as e:
            logger.error(f"Failed to create Position from MT5 data: {e}")
            raise

    def to_dict(self) -> Dict[str, Any]:
        """Convert position to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class AccountMetrics:
    """
    Represents account-level metrics and performance data.

    Attributes:
        balance: Account balance
        equity: Current account equity
        margin: Used margin
        margin_free: Free margin available
        margin_level: Margin level percentage
        profit: Total profit/loss of open positions
        daily_pnl: Profit/loss for current day
        daily_drawdown_pct: Current daily drawdown percentage
        total_drawdown_pct: Total account drawdown percentage
        open_positions_count: Number of open positions
        last_update: ISO timestamp of last update
    """
    balance: float
    equity: float
    margin: float
    margin_free: float
    margin_level: float
    profit: float
    daily_pnl: float
    daily_drawdown_pct: float
    total_drawdown_pct: float
    open_positions_count: int
    last_update: str

    @classmethod
    def from_mt5(cls, mt5_account, daily_pnl: float = 0.0,
                 daily_drawdown_pct: float = 0.0,
                 total_drawdown_pct: float = 0.0,
                 open_positions_count: int = 0) -> 'AccountMetrics':
        """
        Create AccountMetrics from MetaTrader5 account info.

        Args:
            mt5_account: MT5 account info object from mt5.account_info()
            daily_pnl: Calculated daily P&L
            daily_drawdown_pct: Calculated daily drawdown percentage
            total_drawdown_pct: Calculated total drawdown percentage
            open_positions_count: Number of open positions

        Returns:
            AccountMetrics: New AccountMetrics instance
        """
        try:
            margin_level = 0.0
            if mt5_account.margin > 0:
                margin_level = (mt5_account.equity / mt5_account.margin) * 100

            return cls(
                balance=mt5_account.balance,
                equity=mt5_account.equity,
                margin=mt5_account.margin,
                margin_free=mt5_account.margin_free,
                margin_level=margin_level,
                profit=mt5_account.profit,
                daily_pnl=daily_pnl,
                daily_drawdown_pct=daily_drawdown_pct,
                total_drawdown_pct=total_drawdown_pct,
                open_positions_count=open_positions_count,
                last_update=datetime.now().isoformat()
            )
        except Exception as e:
            logger.error(f"Failed to create AccountMetrics from MT5 data: {e}")
            raise

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class ComplianceMetrics:
    """
    Represents compliance and risk metrics for prop firm trading.

    Attributes:
        daily_loss_used_pct: Current daily loss as percentage of limit
        daily_loss_remaining_pct: Remaining daily loss allowance
        max_drawdown_used_pct: Current total drawdown as percentage of limit
        max_drawdown_remaining_pct: Remaining drawdown allowance
        is_compliant: Whether account is within compliance limits
        last_check: ISO timestamp of last compliance check
    """
    daily_loss_used_pct: float
    daily_loss_remaining_pct: float
    max_drawdown_used_pct: float
    max_drawdown_remaining_pct: float
    is_compliant: bool
    last_check: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert compliance metrics to dictionary for JSON serialization."""
        return asdict(self)

    @classmethod
    def create(cls, daily_loss_pct: float, max_drawdown_pct: float,
               daily_limit: float = 5.0, max_drawdown_limit: float = 10.0) -> 'ComplianceMetrics':
        """
        Create ComplianceMetrics from calculated values.

        Args:
            daily_loss_pct: Current daily loss percentage
            max_drawdown_pct: Current total drawdown percentage
            daily_limit: Maximum allowed daily loss percentage (default 5%)
            max_drawdown_limit: Maximum allowed total drawdown percentage (default 10%)

        Returns:
            ComplianceMetrics: New ComplianceMetrics instance
        """
        daily_loss_used_pct = (daily_loss_pct / daily_limit) * 100 if daily_limit > 0 else 0
        daily_loss_remaining_pct = max(0, 100 - daily_loss_used_pct)

        max_drawdown_used_pct = (max_drawdown_pct / max_drawdown_limit) * 100 if max_drawdown_limit > 0 else 0
        max_drawdown_remaining_pct = max(0, 100 - max_drawdown_used_pct)

        is_compliant = (daily_loss_pct < daily_limit and
                       max_drawdown_pct < max_drawdown_limit)

        return cls(
            daily_loss_used_pct=daily_loss_used_pct,
            daily_loss_remaining_pct=daily_loss_remaining_pct,
            max_drawdown_used_pct=max_drawdown_used_pct,
            max_drawdown_remaining_pct=max_drawdown_remaining_pct,
            is_compliant=is_compliant,
            last_check=datetime.now().isoformat()
        )
