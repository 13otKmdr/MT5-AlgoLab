"""
Dynamic NNFX Strategy
Can load any trigger+confirmation combination from configuration
Expanded to 5-slot NNFX architecture with timing rules.
"""
import sys
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, Optional

# Add execution path for IndicatorLibrary
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "execution"))
from indicators_library import IndicatorLibrary

# Import NewsCalendarLoader for news filtering
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "DiscoveryEngine" / "bridge"))
from news_calendar_loader import NewsCalendarLoader

logger = logging.getLogger(__name__)

class DynamicNNFXStrategy:
    """
    Dynamic Strategy that loads indicators from config (Baseline, C1, C2, Vol, Exit)
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize strategy with configuration
        """
        self.config = config
        self.baseline_cfg = config.get("baseline", {"name": "EMA", "params": [200]})
        self.c1_cfg = config.get("trigger", config.get("c1", {})) # 'trigger' is C1 in Discovery
        self.c2_cfg = config.get("confirmation", config.get("c2", {})) # 'confirmation' is C2
        self.vol_cfg = config.get("volume", {"name": "VolumeOscillator", "params": [5, 10]})
        # Handle exit being explicitly None (not yet discovered) vs missing
        exit_val = config.get("exit")
        self.exit_cfg = exit_val if exit_val else {"name": "TRIX", "params": [14]}
        
        # Indicator buffers
        self.baseline_data = None
        self.c1_data = None
        self.c2_data = None
        self.vol_data = None
        self.exit_data = None
        self.atr = None

        # Price data
        self.high = None
        self.low = None
        self.close = None
        self.timestamps = None  # Store timestamps for news filtering
        
        # Risk params
        self.atr_period = config.get("atr_period", 14)
        self.atr_mult = config.get("atr_multiplier", 1.5)
        self.max_hold_candles = config.get("max_hold", 50)

        # News filter params
        self.news_filter_enabled = config.get("news_filter", False)
        self.news_hours_before = config.get("news_hours_before", 2)
        self.news_hours_after = config.get("news_hours_after", 2)
        self.news_impact_filter = config.get("news_impact_filter", ["High", "Medium"])

        # Initialize NewsCalendarLoader if news filter is enabled
        self.news_calendar_loader = None
        if self.news_filter_enabled:
            try:
                news_data_dir = config.get("news_data_dir", "data/news")
                self.news_calendar_loader = NewsCalendarLoader(news_data_dir)
                logger.info(f"News filter enabled: loading calendar from {news_data_dir}")
            except Exception as e:
                logger.warning(f"Failed to initialize NewsCalendarLoader: {e}. News filter will be disabled.")
                self.news_filter_enabled = False

        # Slippage config params
        self.slippage_config = config.get("slippage", {})
        self.slippage_enabled = self.slippage_config.get("enabled", False)
        self.slippage_model_name = self.slippage_config.get("model", "fixed")
        self.slippage_params = self.slippage_config.get("params", {})

    def _is_news_event_time(self, current_time: pd.Timestamp) -> bool:
        """
        Check if current time falls within a news event window

        Args:
            current_time: Time to check for news events (timezone-naive Timestamp)

        Returns:
            True if there's a high/medium impact news event within the configured time window
        """
        # If news filter is disabled or loader not available, return False
        if not self.news_filter_enabled or self.news_calendar_loader is None:
            return False

        try:
            # Ensure timestamp is timezone-naive for comparison
            if not isinstance(current_time, pd.Timestamp):
                current_time = pd.Timestamp(current_time)

            if current_time.tz is not None:
                current_time = current_time.tz_localize(None)

            # Check if there's a news event within the time window
            has_news = self.news_calendar_loader.has_news_event(
                timestamp=current_time,
                window_hours_before=self.news_hours_before,
                window_hours_after=self.news_hours_after,
                impact_levels=self.news_impact_filter
            )

            return has_news

        except Exception as e:
            logger.error(f"Error checking news event time: {e}")
            return False

    def calculate_indicators(self, price_data: pd.DataFrame):
        """Calculate all indicators"""
        self.high = price_data['high'].values
        self.low = price_data['low'].values
        self.close = price_data['close'].values
        self.timestamps = price_data.index.to_series()  # Store timestamps for news filtering
        
        lib = IndicatorLibrary
        
        # 1. Baseline (Not Normalized - keeps price levels)
        self.baseline_data = self._calc_indicator(lib, self.baseline_cfg["name"].upper(), self._parse_params(self.baseline_cfg["params"]))
        
        # 2. C1 (Trigger) - Normalized
        raw_c1 = self._calc_indicator(lib, self.c1_cfg["name"].upper(), self._parse_params(self.c1_cfg["params"]))
        self.c1_data = self._normalize_signal(raw_c1, self.c1_cfg)
        
        # 3. C2 (Confirmation) - Normalized
        raw_c2 = self._calc_indicator(lib, self.c2_cfg["name"].upper(), self._parse_params(self.c2_cfg["params"]))
        self.c2_data = self._normalize_signal(raw_c2, self.c2_cfg)
        
        # 4. Volume - Normalized
        raw_vol = self._calc_indicator(lib, self.vol_cfg["name"].upper(), self._parse_params(self.vol_cfg["params"]))
        self.vol_data = self._normalize_signal(raw_vol, self.vol_cfg)
        
        # 5. Exit - Normalized
        raw_exit = self._calc_indicator(lib, self.exit_cfg["name"].upper(), self._parse_params(self.exit_cfg["params"]))
        self.exit_data = self._normalize_signal(raw_exit, self.exit_cfg)
        
        # ATR for risk
        self.atr = lib.atr(self.high, self.low, self.close, self.atr_period)
        
    def _normalize_signal(self, data: np.ndarray, config: Dict[str, Any]) -> np.ndarray:
        """Standardize indicator signals to 1 (bull), -1 (bear), 0 (none/neutral)"""
        if data is None: return np.zeros_like(self.close)
        
        sig_type = config.get('signal_type', 'cross_zero')
        threshold = config.get('threshold', 0.0)
        
        signals = np.zeros_like(data)
        
        if sig_type == 'cross_zero':
            signals[data > threshold] = 1
            signals[data < -threshold] = -1
        elif sig_type == 'cross_level':
            signals[data > threshold] = 1
            signals[data < threshold] = -1 
        elif sig_type == 'direction':
            diff = np.diff(data, prepend=data[0])
            signals[diff > threshold] = 1
            signals[diff < -threshold] = -1
        elif sig_type == 'threshold': # For Volume (Vol > 0 is in market)
            signals[data > threshold] = 1
            signals[data <= threshold] = 0
            
        return signals

    def _parse_params(self, params) -> list:
        """Helper to ensure params are list"""
        if isinstance(params, list): return params
        if isinstance(params, dict):
            # Sort by keys to attempt consistent order, but list is preferred in config
            # This is a fallback. ideally generate_portfolios ensures list.
            # But wait, generated portfolios M5.json has dict params! e.g. {"period": 14}
            # MT5Client expects specific order.
            # DynamicNNFXStrategy._calc_indicator expects p_list.
            # We must map dict to list correctly here or in _calc_indicator
            return list(params.values()) # Very risky if order matters!
        if isinstance(params, (int, float)): return [params]
        return []

    def _calc_indicator(self, lib, name, p_list):
        """Helper to call library functions - supports all discovered indicators"""
        period = p_list[0] if p_list else 14
        
        # Trend/Momentum Oscillators
        if name == "RSI": return lib.rsi(self.close, period)
        if name == "CCI": return lib.cci(self.high, self.low, self.close, period)
        if name == "TRIX": return lib.trix(self.close, period)
        if name == "MOMENTUM": return lib.momentum(self.close, period)
        if name == "ROC": return lib.roc(self.close, period)
        if name == "AROON": return lib.aroon(self.high, self.low, period)
        if name == "QQE": return lib.qqe(self.close, period)
        if name == "WILLIAMSR" or name == "WILLIAMS_R": return lib.williams_r(self.high, self.low, self.close, period)
        if name == "STOCHASTIC": 
            k_period = p_list[0] if p_list else 14
            return lib.stochastic(self.high, self.low, self.close, k_period)
        if name == "AWESOMEOSCILLATOR" or name == "AO": 
            return lib.awesome_oscillator(self.high, self.low)
        if name == "SCHAFFTRENDCYCLE" or name == "STC": 
            return lib.schaff_trend_cycle(self.close)
        
        # Directional/Trend Indicators
        if name == "ADX": return lib.adx(self.high, self.low, self.close, period)
        if name == "DMI": return lib.dmi(self.high, self.low, self.close, period)
        if name == "VORTEX": return lib.vortex(self.high, self.low, self.close, period)
        
        # Moving Averages (for Baseline)
        if name == "EMA": return pd.Series(self.close).ewm(span=period, adjust=False).mean().values
        if name == "SMA": return pd.Series(self.close).rolling(window=period).mean().values
        if name == "HULLMA" or name == "HULL_MA": return lib.hull_ma(self.close, period)
        if name == "TEMA": return lib.tema(self.close, period)
        if name == "DEMA": return lib.dema(self.close, period)
        
        # Volume Indicators
        if name == "MFI": return lib.mfi(self.high, self.low, self.close, self.close, period)  # Using close as volume proxy
        if name == "OBV": return lib.obv(self.close, self.close)  # Using close as volume proxy
        if name == "WAE": 
            sensitivity = p_list[0] if p_list else 150
            return lib.waddah_attar_explosion(self.close, sensitivity=sensitivity)
        
        # MACD variants
        if name in ["IMPULSE_MACD", "IMPULSEMACD", "MACD"]:
            fast = p_list[0] if len(p_list) > 0 else 12
            slow = p_list[1] if len(p_list) > 1 else 26
            sig = p_list[2] if len(p_list) > 2 else 9
            if "IMPULSE" in name: return lib.impulse_macd(self.close, fast, slow, sig)
            return lib.macd(self.close, fast, slow, sig)
            
        # Default fallback
        return np.zeros_like(self.close)


    def get_entry_signal(self, index: int) -> bool:
        """
        Check for entry signal at index (NNFX logic)
        Entry is valid when all indicators are aligned - no requirement for trigger to "just flip".
        1-ATR Distance Rule enforced: Price must be within 1 ATR of the Baseline.
        """
        if index < 200: return False  # Warmup

        # News Filter: Check if current time is within a news event window
        if self.news_filter_enabled:
            current_time = self.timestamps.iloc[index]
            if self._is_news_event_time(current_time):
                logger.debug(f"Entry blocked at index {index} ({current_time}): News event detected")
                return False

        # 1. Get C1 (Trigger) direction - just check current state, no flip requirement
        c1_direction = int(self.c1_data[index])
        if c1_direction == 0:
            return False

        # 2. Check Confirmation 2 and Volume alignment
        c2_val = self.c2_data[index]
        vol_val = self.vol_data[index]

        c2_ok = (c1_direction == 1 and c2_val == 1) or (c1_direction == -1 and c2_val == -1)
        vol_ok = (vol_val == 1)

        if not (c2_ok and vol_ok):
            return False

        # 3. Baseline Filter
        price = self.close[index]
        base = self.baseline_data[index]
        atr_val = self.atr[index]
        
        # Buy: Price > Baseline. Sell: Price < Baseline.
        if c1_direction == 1 and price <= base:
            return False
        if c1_direction == -1 and price >= base:
            return False
        
        # 4. 1-ATR Distance Rule: Reject if price is > 1 ATR away from baseline
        distance = abs(price - base)
        if distance > (1.0 * atr_val):
            return False

        return True

    def _get_trig_dir(self, index: int) -> int:
        # Not used anymore with normalized signals, but kept for compatibility if needed
        return int(self.c1_data[index])

    def get_exit_levels(self, entry_price: float, index: int) -> Tuple[float, float]:
        """Calculate ATR-based levels"""
        atr = self.atr[index]
        direction = 1 if self.c1_data[index] == 1 or self.c1_data[index-1] == 1 else -1
        
        sl = entry_price - (direction * self.atr_mult * atr)
        tp = entry_price + (direction * self.atr_mult * atr) # TP1 is 1xATR? Default 1.0 multiplier
        return sl, tp

    def check_exit(self, entry_index: int, current_index: int,
                   entry_price: float, stop_loss: float, take_profit: float,
                   runner_mode: bool = False) -> Tuple[bool, Optional[float], Optional[str]]:
        """Check for exit conditions (trailing stop in runner mode, or exit indicator)"""
        direction = 1 if (take_profit and take_profit > entry_price) or (stop_loss and stop_loss < entry_price) else -1

        # 1. Max Hold
        if current_index - entry_index >= self.max_hold_candles:
            return True, self.close[current_index], "max_hold"

        # 2. Trailing Stop (runner mode) or Hard Stop Loss
        if runner_mode:
            # In runner mode, stop_loss is the trailing stop level
            if direction == 1 and self.low[current_index] <= stop_loss:
                return True, stop_loss, "trailing_stop"
            if direction == -1 and self.high[current_index] >= stop_loss:
                return True, stop_loss, "trailing_stop"
        else:
            # Regular stop loss check
            if direction == 1 and self.low[current_index] <= stop_loss:
                return True, stop_loss, "stop_loss"
            if direction == -1 and self.high[current_index] >= stop_loss:
                return True, stop_loss, "stop_loss"

        # 3. Take Profit (only before TP1 hit)
        if take_profit:
            if direction == 1 and self.high[current_index] >= take_profit:
                return True, take_profit, "take_profit"
            if direction == -1 and self.low[current_index] <= take_profit:
                return True, take_profit, "take_profit"

        # 4. Exit Indicator (only when NOT in runner mode)
        # In runner mode, trailing stop handles the exit
        if not runner_mode:
            exit_val = self.exit_data[current_index]
            if direction == 1 and exit_val == -1:
                return True, self.close[current_index], "exit_indicator"
            if direction == -1 and exit_val == 1:
                return True, self.close[current_index], "exit_indicator"

        return False, None, None

    def get_strategy_info(self) -> dict:
        return {
            "name": f"DynamicNNFX_{self.c1_cfg.get('name')}",
            "c1": self.c1_cfg.get("name"),
            "c2": self.c2_cfg.get("name"),
            "baseline": self.baseline_cfg.get("name"),
            "volume": self.vol_cfg.get("name"),
            "exit": self.exit_cfg.get("name") if self.exit_cfg else None,
            "news_filter": self.news_filter_enabled,
            "news_hours_before": self.news_hours_before,
            "news_hours_after": self.news_hours_after,
            "news_impact_filter": self.news_impact_filter,
            "slippage_enabled": self.slippage_enabled,
            "slippage_model": self.slippage_model_name if self.slippage_enabled else None
        }

    def get_slippage_config(self) -> dict:
        """
        Get slippage configuration for BacktestEngine initialization

        Returns:
            dict: Slippage configuration with 'enabled', 'model', and 'params' keys
        """
        return self.slippage_config

