"""
NNFX Strategy Validation Logic
Vectorized buffer analysis for high-speed strategy testing
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class StrategyValidator:
    """Validates NNFX strategy combinations using vectorized operations"""

    def __init__(self, lookforward_candles: int = 10, min_samples: int = 30):
        self.lookforward_candles = lookforward_candles
        self.min_samples = min_samples

    def align_buffers(self, *buffers: List[float], fill_method: str = "ffill") -> Tuple[np.ndarray, ...]:
        df = pd.DataFrame({f"buffer_{i}": buf for i, buf in enumerate(buffers)})
        if fill_method == "ffill":
            df = df.fillna(method="ffill")
        elif fill_method == "bfill":
            df = df.fillna(method="bfill")
        elif fill_method == "zero":
            df = df.fillna(0)
        df = df.dropna()
        return tuple(df[col].values for col in df.columns)

    def detect_trigger_signals(self, trigger_buffer: np.ndarray, signal_type: str = "cross_zero", threshold: float = 0.0) -> np.ndarray:
        signals = np.zeros_like(trigger_buffer)
        if signal_type == "cross_zero":
            buy_cross = (trigger_buffer[:-1] <= 0) & (trigger_buffer[1:] > 0)
            sell_cross = (trigger_buffer[:-1] >= 0) & (trigger_buffer[1:] < 0)
            signals[1:][buy_cross] = 1
            signals[1:][sell_cross] = -1
        elif signal_type == "cross_threshold":
            buy_cross = (trigger_buffer[:-1] <= threshold) & (trigger_buffer[1:] > threshold)
            sell_cross = (trigger_buffer[:-1] >= threshold) & (trigger_buffer[1:] < threshold)
            signals[1:][buy_cross] = 1
            signals[1:][sell_cross] = -1
        elif signal_type == "direction":
            signals[trigger_buffer > threshold] = 1
            signals[trigger_buffer < -threshold] = -1
        return signals

    def validate_with_confirmation(self, trigger_signals: np.ndarray, confirmation_buffer: np.ndarray, confirmation_type: str = "same_direction", confirmation_threshold: float = 0.0) -> np.ndarray:
        valid_entries = np.zeros(len(trigger_signals), dtype=bool)
        if confirmation_type == "same_direction":
            buy_confirmed = (trigger_signals == 1) & (confirmation_buffer > confirmation_threshold)
            sell_confirmed = (trigger_signals == -1) & (confirmation_buffer < -confirmation_threshold)
            valid_entries = buy_confirmed | sell_confirmed
        elif confirmation_type == "threshold":
            buy_confirmed = (trigger_signals == 1) & (confirmation_buffer > confirmation_threshold)
            sell_confirmed = (trigger_signals == -1) & (confirmation_buffer < confirmation_threshold)
            valid_entries = buy_confirmed | sell_confirmed
        return valid_entries

    def calculate_forward_returns(self, price_buffer: np.ndarray, entry_signals: np.ndarray, lookforward: int = None) -> Tuple[np.ndarray, np.ndarray]:
        if lookforward is None:
            lookforward = self.lookforward_candles
        entry_indices = np.where(entry_signals != 0)[0]
        valid_entry_indices = entry_indices[entry_indices < len(price_buffer) - lookforward]
        if len(valid_entry_indices) == 0:
            return np.array([]), np.array([])
        entry_prices = price_buffer[valid_entry_indices]
        exit_indices = valid_entry_indices + lookforward
        exit_prices = price_buffer[exit_indices]
        signals_at_entry = entry_signals[valid_entry_indices]
        exit_prices = np.where(signals_at_entry == -1, 2 * entry_prices - exit_prices, exit_prices)
        return entry_prices, exit_prices

    def calculate_wins_losses(self, entry_prices: np.ndarray, exit_prices: np.ndarray, commission_pips: float = 2.0) -> Dict[str, any]:
        if len(entry_prices) == 0:
            return {"total_trades": 0, "wins": 0, "losses": 0, "win_rate": 0.0, "total_pips": 0.0, "avg_win_pips": 0.0, "avg_loss_pips": 0.0}
        pips = (exit_prices - entry_prices) * 10000 - commission_pips
        wins = pips > 0
        losses = pips < 0
        num_wins = np.sum(wins)
        num_losses = np.sum(losses)
        total_trades = len(pips)
        win_rate = num_wins / total_trades if total_trades > 0 else 0.0
        return {"total_trades": total_trades, "wins": num_wins, "losses": num_losses, "win_rate": win_rate, "total_pips": np.sum(pips), "avg_win_pips": np.mean(pips[wins]) if num_wins > 0 else 0.0, "avg_loss_pips": np.mean(pips[losses]) if num_losses > 0 else 0.0, "pips_array": pips}

    def test_strategy_combination(self, trigger_buffer: List[float], confirmation_buffer: List[float], price_buffer: List[float], trigger_config: Dict, confirmation_config: Dict) -> Optional[Dict]:
        trigger_arr, confirm_arr, price_arr = self.align_buffers(trigger_buffer, confirmation_buffer, price_buffer)
        if len(trigger_arr) < self.min_samples:
            logger.warning(f"Insufficient data: {len(trigger_arr)} < {self.min_samples}")
            return None
        trigger_signals = self.detect_trigger_signals(trigger_arr, signal_type=trigger_config.get("signal_type", "cross_zero"), threshold=trigger_config.get("threshold", 0.0))
        valid_entries = self.validate_with_confirmation(trigger_signals, confirm_arr, confirmation_type=confirmation_config.get("confirmation_type", "same_direction"), confirmation_threshold=confirmation_config.get("threshold", 0.0))
        entry_signals = np.where(valid_entries, trigger_signals, 0)
        entry_prices, exit_prices = self.calculate_forward_returns(price_arr, entry_signals)
        stats = self.calculate_wins_losses(entry_prices, exit_prices)
        if stats["total_trades"] < self.min_samples:
            logger.warning(f"Insufficient trades: {stats['total_trades']} < {self.min_samples}")
            return None
        return stats
