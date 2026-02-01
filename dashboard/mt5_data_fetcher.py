"""
MT5 Data Fetcher for Strategy Monitoring Dashboard

Fetches real-time account and position data from MetaTrader 5 terminal.
Handles connection management, data retrieval, and metric calculations
for dashboard display.
"""
import MetaTrader5 as mt5
import logging
import json
import os
import tempfile
from typing import Optional, List, Dict, Any
from datetime import datetime, date

from dashboard.models import AccountMetrics, Position, ComplianceMetrics

logger = logging.getLogger(__name__)

# State file for tracking daily P&L and initial balance
STATE_FILE = "dashboard/mt5_fetcher_state.json"


class MT5DataFetcher:
    """
    Fetches and processes MT5 data for the dashboard.

    Manages MT5 connection, retrieves account information and positions,
    calculates daily P&L and drawdown metrics with state persistence.
    """

    def __init__(self, mt5_path: str = None, state_file: str = None):
        """
        Initialize MT5 Data Fetcher

        Args:
            mt5_path: Optional path to MT5 terminal executable
            state_file: Optional path to state file for P&L tracking
        """
        self.mt5_path = mt5_path
        self.state_file = state_file or STATE_FILE
        self._connected = False

        # Daily tracking for P&L calculation
        self.day_start_balance = None
        self.current_day = None
        self.initial_balance = None

        # Load persisted state
        self._load_state()

    def connect(self) -> bool:
        """
        Initialize connection to MT5 terminal

        Returns:
            True if connection successful, False otherwise
        """
        try:
            if self.mt5_path:
                initialized = mt5.initialize(path=self.mt5_path)
            else:
                initialized = mt5.initialize()

            if not initialized:
                error = mt5.last_error()
                logger.error(f"MT5 initialization failed: {error}")
                return False

            self._connected = True
            terminal_info = mt5.terminal_info()
            if terminal_info:
                logger.info(f"Connected to MT5: {terminal_info.name} (Build {terminal_info.build})")
            else:
                logger.warning("Connected to MT5 but could not retrieve terminal info")
            return True

        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False

    def disconnect(self):
        """Shutdown MT5 connection"""
        if self._connected:
            mt5.shutdown()
            self._connected = False
            logger.info("Disconnected from MT5")

    @property
    def is_connected(self) -> bool:
        """Check if connected to MT5"""
        return self._connected and mt5.terminal_info() is not None

    def heartbeat(self) -> bool:
        """
        Check MT5 terminal health

        Returns:
            True if terminal is responsive
        """
        try:
            if not self._connected:
                return False
            info = mt5.terminal_info()
            return info is not None
        except Exception:
            return False

    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """
        Get raw account information from MT5

        Returns:
            Dictionary with account data or None if failed
        """
        if not self._connected:
            logger.error("Not connected to MT5")
            return None

        try:
            account = mt5.account_info()
            if account is None:
                logger.error("Failed to retrieve account info")
                return None

            return account._asdict()

        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return None

    def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get all open positions from MT5

        Returns:
            List of position dictionaries
        """
        if not self._connected:
            logger.error("Not connected to MT5")
            return []

        try:
            positions = mt5.positions_get()
            if positions is None:
                return []

            return [pos._asdict() for pos in positions]

        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []

    def _load_state(self):
        """Load state from file for P&L tracking"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                    self.initial_balance = data.get("initial_balance")
                    self.day_start_balance = data.get("day_start_balance")
                    day_str = data.get("current_day")
                    if day_str:
                        self.current_day = datetime.fromisoformat(day_str).date()
                    logger.info(f"State loaded. Initial balance: ${self.initial_balance}")
            except Exception as e:
                logger.error(f"Failed to load state: {e}")

    def _save_state(self):
        """Save state to file atomically"""
        try:
            dir_name = os.path.dirname(self.state_file) or "."
            if dir_name and not os.path.exists(dir_name):
                os.makedirs(dir_name)

            day_str = self.current_day.isoformat() if self.current_day else None

            # Atomic write pattern
            with tempfile.NamedTemporaryFile('w', dir=dir_name, delete=False, suffix='.tmp') as f:
                json.dump({
                    "initial_balance": self.initial_balance,
                    "day_start_balance": self.day_start_balance,
                    "current_day": day_str
                }, f)
                f.flush()
                os.fsync(f.fileno())
                temp_name = f.name

            os.replace(temp_name, self.state_file)

        except Exception as e:
            logger.error(f"Failed to save state: {e}")
            if 'temp_name' in locals() and os.path.exists(temp_name):
                try:
                    os.remove(temp_name)
                except Exception:
                    pass

    def _update_daily_tracking(self, current_balance: float):
        """
        Update daily tracking state based on current balance

        Args:
            current_balance: Current account balance
        """
        today = date.today()

        # Initialize if first run
        if self.initial_balance is None:
            self.initial_balance = current_balance
            logger.info(f"Initialized account balance: ${self.initial_balance:.2f}")

        # Check for new day
        if self.current_day != today:
            self.day_start_balance = current_balance
            self.current_day = today
            logger.info(f"New day started. Day start balance: ${self.day_start_balance:.2f}")

        # Save state
        self._save_state()

    def fetch_metrics(self) -> Optional[AccountMetrics]:
        """
        Fetch complete account metrics with calculated P&L and drawdown

        Returns:
            AccountMetrics instance or None if failed
        """
        if not self._connected:
            logger.error("Not connected to MT5")
            return None

        try:
            account = mt5.account_info()
            if account is None:
                logger.error("Failed to retrieve account info")
                return None

            # Get positions
            positions = mt5.positions_get()
            position_count = len(positions) if positions else 0

            # Update daily tracking
            self._update_daily_tracking(account.balance)

            # Calculate daily P&L
            if self.day_start_balance is not None:
                daily_pnl = account.equity - self.day_start_balance
            else:
                daily_pnl = 0.0

            # Calculate daily drawdown percentage
            if self.day_start_balance and self.day_start_balance > 0:
                daily_drawdown = max(0, self.day_start_balance - account.equity)
                daily_drawdown_pct = (daily_drawdown / self.day_start_balance) * 100
            else:
                daily_drawdown_pct = 0.0

            # Calculate total drawdown percentage
            if self.initial_balance and self.initial_balance > 0:
                total_drawdown = max(0, self.initial_balance - account.equity)
                total_drawdown_pct = (total_drawdown / self.initial_balance) * 100
            else:
                total_drawdown_pct = 0.0

            return AccountMetrics.from_mt5(
                account,
                daily_pnl=daily_pnl,
                daily_drawdown_pct=daily_drawdown_pct,
                total_drawdown_pct=total_drawdown_pct,
                open_positions_count=position_count
            )

        except Exception as e:
            logger.error(f"Error fetching metrics: {e}")
            return None

    def fetch_positions(self) -> List[Position]:
        """
        Fetch all open positions as Position objects

        Returns:
            List of Position instances
        """
        if not self._connected:
            logger.error("Not connected to MT5")
            return []

        try:
            mt5_positions = mt5.positions_get()
            if mt5_positions is None:
                return []

            positions = []
            for pos in mt5_positions:
                try:
                    position = Position.from_mt5(pos)
                    positions.append(position)
                except Exception as e:
                    logger.error(f"Failed to convert position {pos.ticket}: {e}")

            return positions

        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            return []

    def fetch_compliance_metrics(
        self,
        daily_limit_pct: float = 5.0,
        max_drawdown_limit_pct: float = 10.0
    ) -> Optional[ComplianceMetrics]:
        """
        Calculate compliance metrics based on current account state

        Args:
            daily_limit_pct: Maximum allowed daily loss percentage
            max_drawdown_limit_pct: Maximum allowed total drawdown percentage

        Returns:
            ComplianceMetrics instance or None if failed
        """
        if not self._connected:
            logger.error("Not connected to MT5")
            return None

        try:
            account = mt5.account_info()
            if account is None:
                return None

            # Update tracking
            self._update_daily_tracking(account.balance)

            # Calculate current daily loss percentage
            if self.day_start_balance and self.day_start_balance > 0:
                daily_loss_pct = max(0, (self.day_start_balance - account.equity) / self.day_start_balance * 100)
            else:
                daily_loss_pct = 0.0

            # Calculate current total drawdown percentage
            if self.initial_balance and self.initial_balance > 0:
                max_drawdown_pct = max(0, (self.initial_balance - account.equity) / self.initial_balance * 100)
            else:
                max_drawdown_pct = 0.0

            return ComplianceMetrics.create(
                daily_loss_pct=daily_loss_pct,
                max_drawdown_pct=max_drawdown_pct,
                daily_limit=daily_limit_pct,
                max_drawdown_limit=max_drawdown_limit_pct
            )

        except Exception as e:
            logger.error(f"Error calculating compliance metrics: {e}")
            return None

    def reset_state(self):
        """Reset stored state (use for testing or account reset)"""
        self.initial_balance = None
        self.day_start_balance = None
        self.current_day = None

        if os.path.exists(self.state_file):
            try:
                os.remove(self.state_file)
                logger.info("State file removed")
            except Exception as e:
                logger.error(f"Failed to remove state file: {e}")

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
