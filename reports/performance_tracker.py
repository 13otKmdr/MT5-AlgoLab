"""
Performance Tracker
Monitors live account equity and generates compliance reports.
"""
import MetaTrader5 as mt5
import pandas as pd
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class PerformanceTracker:
    def __init__(self, log_file="live/equity_log.csv"):
        self.log_file = log_file
        self._init_log()

    def _init_log(self):
        try:
            pd.read_csv(self.log_file)
        except FileNotFoundError:
            df = pd.DataFrame(columns=["timestamp", "balance", "equity", "margin_free"])
            df.to_csv(self.log_file, index=False)

    def log_snapshot(self):
        """Records current account state"""
        account = mt5.account_info()
        if not account: return

        data = {
            "timestamp": [datetime.now()],
            "balance": [account.balance],
            "equity": [account.equity],
            "margin_free": [account.margin_free]
        }
        
        df = pd.DataFrame(data)
        df.to_csv(self.log_file, mode='a', header=False, index=False)
        # logger.info(f"Equity Snapshot: ${account.equity:.2f}")

    def get_drawdown_stats(self):
        """Calculates current drawdown metrics"""
        df = pd.read_csv(self.log_file)
        if len(df) < 1: return {}
        
        peak = df['equity'].cummax()
        dd = (df['equity'] - peak) / peak
        return {
            "max_dd_pct": dd.min(),
            "current_dd_pct": dd.iloc[-1]
        }
