"""
Compliance Manager
Monitors equity, balance, and drawdowns to enforce Prop Firm rules.
"""
import MetaTrader5 as mt5
import logging
import json
import os
import tempfile
from datetime import datetime

logger = logging.getLogger(__name__)

STATE_FILE = "live/compliance_state.json"

class ComplianceManager:
    def __init__(self, 
                 max_daily_loss_pct: float = 0.045, 
                 max_account_drawdown_pct: float = 0.09,
                 max_risk_per_trade_pct: float = 0.01):
        """
        Initialize Compliance Manager
        Args:
            max_daily_loss_pct: Maximum allowed loss from day start balance (default 4.5% for safety margin)
            max_account_drawdown_pct: Maximum allowed drawdown from starting balance/equity (default 9%)
            max_risk_per_trade_pct: Maximum risk allowed per individual trade
        """
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_account_drawdown_pct = max_account_drawdown_pct
        self.max_risk_per_trade_pct = max_risk_per_trade_pct
        
        # Day tracking
        self.day_start_balance = None
        self.current_day = None

        # Account tracking
        self.initial_balance = None
        self._load_state()

    def _load_state(self):
        """Loads the initial account balance from state file if it exists."""
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    self.initial_balance = data.get("initial_balance")
                    logger.info(f"Compliance state loaded. Initial Balance: ${self.initial_balance:.2f}")
            except Exception as e:
                logger.error(f"Failed to load compliance state: {e}")

    def _save_state(self):
        """Saves the initial account balance to state file atomically."""
        try:
            # Atomic write pattern: write to temp file, then rename
            dir_name = os.path.dirname(STATE_FILE) or "."
            # Only create directory if it doesn't exist
            if dir_name and not os.path.exists(dir_name):
                os.makedirs(dir_name)

            # Create temp file in same directory to ensure atomic rename
            with tempfile.NamedTemporaryFile('w', dir=dir_name, delete=False, suffix='.tmp') as f:
                json.dump({"initial_balance": self.initial_balance}, f)
                f.flush()
                os.fsync(f.fileno()) # Ensure write to disk
                temp_name = f.name

            # Atomic replacement
            os.replace(temp_name, STATE_FILE)

        except Exception as e:
            logger.error(f"Failed to save compliance state: {e}")
            # Attempt cleanup if temp file exists
            if 'temp_name' in locals() and os.path.exists(temp_name):
                try:
                    os.remove(temp_name)
                except Exception:
        """Saves the initial account balance to state file using atomic write."""
        tmp_file = f"{STATE_FILE}.tmp"
        try:
            # Write to temporary file first
            with open(tmp_file, 'w') as f:
                json.dump({"initial_balance": self.initial_balance}, f)
                f.flush()
                os.fsync(f.fileno())

            # Atomic rename ensures data integrity
            os.replace(tmp_file, STATE_FILE)
        except Exception as e:
            logger.error(f"Failed to save compliance state: {e}")
            # Clean up temp file if it exists
            if os.path.exists(tmp_file):
                try:
                    os.remove(tmp_file)
                except OSError:
                    pass

    def check_safety(self) -> bool:
        """
        Performs a full safety check. Returns True if trading is allowed.
        """
        account = mt5.account_info()
        if not account:
            logger.error("Could not retrieve account info for compliance check.")
            return False

        # 0. Initialize State if needed
        if self.initial_balance is None:
            self.initial_balance = account.balance
            self._save_state()
            logger.info(f"Compliance initialized. Initial Account Balance set to: ${self.initial_balance:.2f}")

        # 1. Update Daily Reference
        now = datetime.now()
        if self.current_day != now.date():
            self.day_start_balance = account.balance
            self.current_day = now.date()
            logger.info(f"Compliance: New day started. Reference balance: ${self.day_start_balance:.2f}")

        # 2. Daily Loss Check
        current_daily_loss = self.day_start_balance - account.equity
        max_daily_loss_allowed = self.day_start_balance * self.max_daily_loss_pct
        
        if current_daily_loss > max_daily_loss_allowed:
            logger.critical(f"🛑 COMPLIANCE BREACH: Daily Loss limit reached! Loss: ${current_daily_loss:.2f} (Max: ${max_daily_loss_allowed:.2f})")
            self._emergency_shutdown()
            return False

        # 3. Account Drawdown Check (Hard floor)
        total_drawdown = self.initial_balance - account.equity
        max_total_drawdown_allowed = self.initial_balance * self.max_account_drawdown_pct

        if total_drawdown > max_total_drawdown_allowed:
            logger.critical(f"🛑 COMPLIANCE BREACH: Max Account Drawdown reached! Drawdown: ${total_drawdown:.2f} (Max: ${max_total_drawdown_allowed:.2f})")
            self._emergency_shutdown()
            return False
        
        return True

    def validate_trade_risk(self, sl_pips: float, lot_size: float, symbol: str) -> bool:
        """
        Verifies if a new trade fits within the risk-per-trade limit.
        """
        account = mt5.account_info()
        if not account:
            return False

        # Mock calculation: Pips * Lot * PointValue
        # This needs symbol-specific point value logic for production
        # Simplified for prototype:
        risk_amount = sl_pips * lot_size * 10 # Rough estimate for USD pairs
        max_allowed = account.balance * self.max_risk_per_trade_pct
        
        if risk_amount > max_allowed:
            logger.warning(f"Trade risk too high: ${risk_amount:.2f} (Max: ${max_allowed:.2f})")
            return False
        return True

    def _emergency_shutdown(self):
        """
        Closes all open positions and signals a hard stop.
        """
        positions = mt5.positions_get()
        if positions:
            logger.critical(f"Closing {len(positions)} positions due to compliance breach.")
            # Implementation for mass closing would call ExecutionBridge here
            # For now, logging the intent.
        else:
            logger.info("No open positions to close.")
