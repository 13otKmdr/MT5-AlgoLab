"""
Strategy Builder Service

Run custom backtests with user-selected indicators using yfinance data.
No MT5 dependency - pure Python/yfinance backtesting.
"""
import logging
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path

logger = logging.getLogger("StrategyBuilder")


class SimpleBacktestEngine:
    """
    Lightweight backtest engine that works without MT5.
    Uses yfinance data and simple indicator calculations.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.positions = []
        self.current_position = None
        self.balance = config.get("initial_balance", 10000)
        self.symbol = config.get("symbol", "EURUSD")
        
        # Risk params
        self.atr_period = 14
        self.atr_mult = config.get("atr_multiplier", 1.5)
        self.max_hold = config.get("max_hold", 50)
        self.lot_size = config.get("lot_size", 0.01)
        self.risk_pct = config.get("risk_pct")
        self.distance_mult = config.get("distance_mult", 2.0)  # Relax distance rule
        
        # Indicator config
        self.trigger_cfg = config.get("trigger", {})
        self.confirmation_cfg = config.get("confirmation", {})
        self.baseline_cfg = config.get("baseline", {})
        self.volume_cfg = config.get("volume", {})
        self.exit_cfg = config.get("exit", {})
        
        # Data buffers
        self.close = None
        self.high = None
        self.low = None
        self.volume = None
        self.has_real_volume = True  # Track if we have real volume data
        
        # Indicator buffers
        self.trigger_data = None
        self.confirmation_data = None
        self.baseline_data = None
        self.volume_data = None
        self.exit_data = None
        self.atr = None
    
    # ===== Indicator Calculations =====
    
    def _ema(self, data, period):
        return pd.Series(data).ewm(span=period, adjust=False).mean().values
    
    def _sma(self, data, period):
        return pd.Series(data).rolling(window=period).mean().values
    
    def _rsi(self, data, period=14):
        delta = pd.Series(data).diff()
        gain = delta.where(delta > 0, 0).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss.replace(0, np.inf)
        return (100 - (100 / (1 + rs))).values
    
    def _cci(self, high, low, close, period=14):
        tp = (high + low + close) / 3
        sma = pd.Series(tp).rolling(window=period).mean()
        mad = pd.Series(tp).rolling(window=period).apply(lambda x: np.abs(x - x.mean()).mean())
        return ((tp - sma) / (0.015 * mad)).values
    
    def _trix(self, data, period=14):
        ema1 = pd.Series(data).ewm(span=period, adjust=False).mean()
        ema2 = ema1.ewm(span=period, adjust=False).mean()
        ema3 = ema2.ewm(span=period, adjust=False).mean()
        return ema3.pct_change().values * 10000
    
    def _momentum(self, data, period=14):
        return (pd.Series(data) - pd.Series(data).shift(period)).values
    
    def _roc(self, data, period=14):
        return ((pd.Series(data) - pd.Series(data).shift(period)) / pd.Series(data).shift(period) * 100).values
    
    def _stochastic(self, high, low, close, k_period=14):
        lowest_low = pd.Series(low).rolling(window=k_period).min()
        highest_high = pd.Series(high).rolling(window=k_period).max()
        return ((close - lowest_low) / (highest_high - lowest_low) * 100).values
    
    def _atr(self, high, low, close, period=14):
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(window=period).mean().values
    
    def _adx(self, high, low, close, period=14):
        high_s = pd.Series(high)
        low_s = pd.Series(low)
        close_s = pd.Series(close)
        plus_dm = high_s.diff()
        minus_dm = -low_s.diff()
        plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0)
        minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0)
        tr = pd.Series(np.maximum(high - low, np.maximum(np.abs(high - np.roll(close, 1)), np.abs(low - np.roll(close, 1)))))
        plus_di = 100 * (plus_dm.rolling(window=period).mean() / tr.rolling(window=period).mean())
        minus_di = 100 * (minus_dm.rolling(window=period).mean() / tr.rolling(window=period).mean())
        dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di).replace(0, np.inf)
        return dx.rolling(window=period).mean().values
    
    def _williams_r(self, high, low, close, period=14):
        highest_high = pd.Series(high).rolling(window=period).max()
        lowest_low = pd.Series(low).rolling(window=period).min()
        return ((highest_high - close) / (highest_high - lowest_low) * -100).values
    
    def _volume_oscillator(self, volume, fast=5, slow=10):
        vol_s = pd.Series(volume)
        fast_ma = vol_s.rolling(window=fast).mean()
        slow_ma = vol_s.rolling(window=slow).mean()
        # Avoid division by zero
        result = np.zeros(len(volume))
        valid = slow_ma > 0
        result[valid] = ((fast_ma[valid] - slow_ma[valid]) / slow_ma[valid] * 100)
        return result
    
    def _mfi(self, high, low, close, volume, period=14):
        tp = pd.Series((high + low + close) / 3)
        volume_s = pd.Series(volume)
        raw_money = tp * volume_s
        tp_diff = tp.diff()
        positive_flow = raw_money.where(tp_diff > 0, 0).rolling(window=period).sum()
        negative_flow = raw_money.where(tp_diff < 0, 0).rolling(window=period).sum()
        mf_ratio = positive_flow / negative_flow.replace(0, np.inf)
        return (100 - (100 / (1 + mf_ratio))).values
    
    def _macd(self, data, fast=12, slow=26, signal=9):
        ema_fast = pd.Series(data).ewm(span=fast, adjust=False).mean()
        ema_slow = pd.Series(data).ewm(span=slow, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        return macd_line.values
    
    # ===== Signal Normalization =====
    
    def _normalize_signal(self, data, signal_type='cross_zero', threshold=0.0):
        """Convert indicator to 1 (bull), -1 (bear), 0 (neutral)"""
        if data is None:
            return np.zeros(len(self.close))
        
        signals = np.zeros(len(data))
        
        if signal_type == 'cross_zero':
            signals[data > threshold] = 1
            signals[data < -threshold] = -1
        elif signal_type == 'cross_level':
            signals[data > threshold] = 1
            signals[data < threshold] = -1
        elif signal_type == 'direction':
            diff = np.diff(data, prepend=data[0])
            signals[diff > threshold] = 1
            signals[diff < -threshold] = -1
        elif signal_type == 'threshold':
            signals[data > threshold] = 1
        
        return signals
    
    def _calc_indicator(self, name, params, category):
        """Calculate indicator by name"""
        name = name.upper()
        period = params[0] if params else 14
        
        if name == "RSI":
            raw = self._rsi(self.close, period)
            return self._normalize_signal(raw - 50, 'cross_zero')
        if name == "CCI":
            raw = self._cci(self.high, self.low, self.close, period)
            return self._normalize_signal(raw, 'cross_zero')
        if name == "TRIX":
            raw = self._trix(self.close, period)
            return self._normalize_signal(raw, 'cross_zero')
        if name == "MOMENTUM":
            raw = self._momentum(self.close, period)
            return self._normalize_signal(raw, 'cross_zero')
        if name == "ROC":
            raw = self._roc(self.close, period)
            return self._normalize_signal(raw, 'cross_zero')
        if name == "STOCHASTIC":
            raw = self._stochastic(self.high, self.low, self.close, period)
            return self._normalize_signal(raw - 50, 'cross_zero')
        if name == "WILLIAMSR" or name == "WILLIAMS_R":
            raw = self._williams_r(self.high, self.low, self.close, period)
            return self._normalize_signal(raw + 50, 'cross_zero')
        if name == "ADX":
            raw = self._adx(self.high, self.low, self.close, period)
            return self._normalize_signal(raw - 25, 'cross_level', 0)
        if name == "IMPULSEMACD" or name == "MACD":
            fast = params[0] if len(params) > 0 else 12
            slow = params[1] if len(params) > 1 else 26
            sig = params[2] if len(params) > 2 else 9
            raw = self._macd(self.close, fast, slow, sig)
            return self._normalize_signal(raw, 'cross_zero')
        if name == "EMA":
            return self._ema(self.close, period)
        if name == "SMA":
            return self._sma(self.close, period)
        if name == "HULLMA":
            wma1 = pd.Series(self.close).rolling(window=int(period/2)).mean() * 2
            wma2 = pd.Series(self.close).rolling(window=period).mean()
            raw = (wma1 - wma2).rolling(window=int(np.sqrt(period))).mean()
            return raw.values
        if name == "VOLUMEOSCILLATOR":
            fast = params[0] if len(params) > 0 else 5
            slow = params[1] if len(params) > 1 else 10
            raw = self._volume_oscillator(self.volume, fast, slow)
            # If no real volume, always return 1 (pass)
            if not self.has_real_volume:
                return np.ones(len(self.close))
            return self._normalize_signal(raw, 'threshold', 0)
        if name == "MFI":
            raw = self._mfi(self.high, self.low, self.close, self.volume, period)
            if not self.has_real_volume:
                return np.ones(len(self.close))
            return self._normalize_signal(raw - 50, 'cross_zero')
        
        return np.zeros(len(self.close))
    
    def calculate_indicators(self):
        """Calculate all indicators"""
        # Check if we have real volume data
        if self.volume is not None:
            vol_std = np.std(self.volume)
            vol_mean = np.mean(self.volume)
            self.has_real_volume = vol_std > 0 and vol_mean > 0
            if not self.has_real_volume:
                logger.info("No real volume data detected - volume filter will pass all signals")
        
        # Trigger (C1)
        self.trigger_data = self._calc_indicator(
            self.trigger_cfg.get("name", "RSI"),
            self.trigger_cfg.get("params", [14]),
            "trigger"
        )
        
        # Confirmation (C2)
        self.confirmation_data = self._calc_indicator(
            self.confirmation_cfg.get("name", "CCI"),
            self.confirmation_cfg.get("params", [14]),
            "confirmation"
        )
        
        # Baseline
        self.baseline_data = self._calc_indicator(
            self.baseline_cfg.get("name", "EMA"),
            self.baseline_cfg.get("params", [200]),
            "baseline"
        )
        
        # Volume
        self.volume_data = self._calc_indicator(
            self.volume_cfg.get("name", "VolumeOscillator"),
            self.volume_cfg.get("params", [5, 10]),
            "volume"
        )
        
        # Exit
        if self.exit_cfg and self.exit_cfg.get("name"):
            self.exit_data = self._calc_indicator(
                self.exit_cfg.get("name", "TRIX"),
                self.exit_cfg.get("params", [14]),
                "exit"
            )
        else:
            self.exit_data = self._calc_indicator("TRIX", [14], "exit")
        
        # ATR
        self.atr = self._atr(self.high, self.low, self.close, self.atr_period)
    
    def get_entry_signal(self, i):
        """Check for entry at index i"""
        if i < 200:  # Warmup
            return False
        
        # Get trigger direction
        c1 = int(self.trigger_data[i])
        if c1 == 0:
            return False
        
        # Check confirmation alignment
        c2 = int(self.confirmation_data[i])
        if not ((c1 == 1 and c2 == 1) or (c1 == -1 and c2 == -1)):
            return False
        
        # Check volume filter
        vol = int(self.volume_data[i])
        if vol != 1:
            return False
        
        # Baseline filter
        price = self.close[i]
        baseline = self.baseline_data[i]
        atr = self.atr[i]
        
        if np.isnan(baseline) or np.isnan(atr):
            return False
        
        if c1 == 1 and price <= baseline:
            return False
        if c1 == -1 and price >= baseline:
            return False
        
        # Distance rule: price within distance_mult * ATR of baseline
        # Relaxed from 1.0 to 2.0 default
        if abs(price - baseline) > (self.distance_mult * atr):
            return False
        
        return True
    
    def get_exit_levels(self, entry_price, direction, i):
        """Calculate SL/TP"""
        atr = self.atr[i]
        if direction == 1:  # Long
            sl = entry_price - (self.atr_mult * atr)
            tp = entry_price + (self.atr_mult * atr)
        else:  # Short
            sl = entry_price + (self.atr_mult * atr)
            tp = entry_price - (self.atr_mult * atr)
        return sl, tp
    
    def run(self, price_data: pd.DataFrame) -> Dict:
        """Run backtest"""
        self.close = price_data['close'].values
        self.high = price_data['high'].values
        self.low = price_data['low'].values
        self.volume = price_data['volume'].values if 'volume' in price_data.columns else np.ones(len(self.close))
        
        # Calculate indicators
        self.calculate_indicators()
        
        # Reset state
        self.positions = []
        self.current_position = None
        
        initial_balance = self.balance
        trades = []
        
        # Main loop
        for i in range(200, len(self.close)):
            # Check exit if in position
            if self.current_position is not None:
                pos = self.current_position
                direction = pos['direction']
                exit_price = None
                exit_reason = None
                
                # Max hold
                if i - pos['entry_index'] >= self.max_hold:
                    exit_price = self.close[i]
                    exit_reason = "max_hold"
                
                # Stop loss
                elif direction == 1 and self.low[i] <= pos['sl']:
                    exit_price = pos['sl']
                    exit_reason = "stop_loss"
                elif direction == -1 and self.high[i] >= pos['sl']:
                    exit_price = pos['sl']
                    exit_reason = "stop_loss"
                
                # Take profit (first TP)
                elif not pos.get('tp_hit') and direction == 1 and self.high[i] >= pos['tp']:
                    exit_price = pos['tp']
                    exit_reason = "take_profit"
                    self.current_position['tp_hit'] = True
                    self.current_position['sl'] = pos['entry_price']
                    continue
                
                elif not pos.get('tp_hit') and direction == -1 and self.low[i] <= pos['tp']:
                    exit_price = pos['tp']
                    exit_reason = "take_profit"
                    self.current_position['tp_hit'] = True
                    self.current_position['sl'] = pos['entry_price']
                    continue
                
                # Exit indicator (after TP hit)
                elif pos.get('tp_hit'):
                    exit_val = int(self.exit_data[i])
                    if (direction == 1 and exit_val == -1) or (direction == -1 and exit_val == 1):
                        exit_price = self.close[i]
                        exit_reason = "exit_indicator"
                
                if exit_price:
                    # Calculate profit (handle different pip sizes)
                    if 'JPY' in self.symbol.upper():
                        pip_mult = 100  # JPY pairs: 2 decimals
                    elif self.symbol.upper() in ['BTCUSD', 'ETHUSD']:
                        pip_mult = 100  # Crypto: 2 decimals ($0.01 = 1 pip)
                    else:
                        pip_mult = 10000  # Standard forex: 4 decimals
                    
                    if direction == 1:
                        profit_pips = (exit_price - pos['entry_price']) * pip_mult
                    else:
                        profit_pips = (pos['entry_price'] - exit_price) * pip_mult
                    
                    # Profit: pips * lot_size * pip_value (approx $10/pip for 1 lot forex)
                    pip_value = 10 if self.symbol.upper() not in ['BTCUSD', 'ETHUSD'] else 1
                    profit = profit_pips * pos['lot_size'] * pip_value
                    self.balance += profit
                    
                    trades.append({
                        'entry_index': pos['entry_index'],
                        'exit_index': i,
                        'entry_price': pos['entry_price'],
                        'exit_price': exit_price,
                        'profit': profit,
                        'exit_reason': exit_reason,
                        'bars_held': i - pos['entry_index'],
                        'direction': direction
                    })
                    
                    self.current_position = None
            
            # Check entry if not in position
            if self.current_position is None and self.get_entry_signal(i):
                direction = int(self.trigger_data[i])
                entry_price = self.close[i]
                sl, tp = self.get_exit_levels(entry_price, direction, i)
                
                # Calculate lot size
                if self.risk_pct:
                    risk_amount = self.balance * self.risk_pct
                    sl_distance = abs(entry_price - sl)
                    lot_size = risk_amount / (sl_distance * 10000 * 10) if sl_distance > 0 else self.lot_size
                    lot_size = max(0.01, min(10.0, lot_size))
                else:
                    lot_size = self.lot_size
                
                self.current_position = {
                    'entry_index': i,
                    'entry_price': entry_price,
                    'sl': sl,
                    'tp': tp,
                    'lot_size': lot_size,
                    'direction': direction,
                    'tp_hit': False
                }
        
        # Close remaining position
        if self.current_position:
            pos = self.current_position
            exit_price = self.close[-1]
            direction = pos['direction']
            
            if 'JPY' in self.symbol.upper():
                pip_mult = 100
            elif self.symbol.upper() in ['BTCUSD', 'ETHUSD']:
                pip_mult = 100
            else:
                pip_mult = 10000
            
            if direction == 1:
                profit_pips = (exit_price - pos['entry_price']) * pip_mult
            else:
                profit_pips = (pos['entry_price'] - exit_price) * pip_mult
            
            pip_value = 10 if self.symbol.upper() not in ['BTCUSD', 'ETHUSD'] else 1
            profit = profit_pips * pos['lot_size'] * pip_value
            self.balance += profit
            
            trades.append({
                'entry_index': pos['entry_index'],
                'exit_index': len(self.close) - 1,
                'entry_price': pos['entry_price'],
                'exit_price': exit_price,
                'profit': profit,
                'exit_reason': 'end_of_data',
                'bars_held': len(self.close) - 1 - pos['entry_index'],
                'direction': direction
            })
        
        return {
            'initial_balance': initial_balance,
            'final_balance': self.balance,
            'profit': self.balance - initial_balance,
            'profit_pct': (self.balance - initial_balance) / initial_balance * 100,
            'num_trades': len(trades),
            'trades': trades
        }


class StrategyBuilderService:
    """Service for building and running custom strategy backtests"""
    
    SYMBOL_MAP = {
        "EURUSD": "EURUSD=X", "GBPUSD": "GBPUSD=X", "USDJPY": "USDJPY=X",
        "AUDUSD": "AUDUSD=X", "USDCAD": "USDCAD=X", "USDCHF": "USDCHF=X",
        "NZDUSD": "NZDUSD=X", "BTCUSD": "BTC-USD", "ETHUSD": "ETH-USD",
        "SPX500": "^GSPC", "NAS100": "^NDX", "DJI30": "^DJI",
        "XAUUSD": "GC=F", "XAGUSD": "SI=F",
    }
    
    TIMEFRAME_MAP = {
        "M1": "1m", "M5": "5m", "M15": "15m", "M30": "30m",
        "H1": "1h", "H4": "1h", "D1": "1d", "W1": "1wk",
    }
    
    INDICATORS = {
        "trigger": [
            {"name": "RSI", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "CCI", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "TRIX", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "Momentum", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "Stochastic", "params": [{"name": "k_period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "WilliamsR", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "ADX", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_level", "threshold": 25},
            {"name": "MACD", "params": [
                {"name": "fast", "default": 12, "type": "int"},
                {"name": "slow", "default": 26, "type": "int"},
                {"name": "signal", "default": 9, "type": "int"}
            ], "signal_type": "cross_zero"},
        ],
        "confirmation": [
            {"name": "RSI", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "CCI", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "TRIX", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "Momentum", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "Stochastic", "params": [{"name": "k_period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
        ],
        "baseline": [
            {"name": "EMA", "params": [{"name": "period", "default": 200, "type": "int"}]},
            {"name": "SMA", "params": [{"name": "period", "default": 200, "type": "int"}]},
            {"name": "HullMA", "params": [{"name": "period", "default": 200, "type": "int"}]},
        ],
        "volume": [
            {"name": "VolumeOscillator", "params": [
                {"name": "fast", "default": 5, "type": "int"},
                {"name": "slow", "default": 10, "type": "int"}
            ], "signal_type": "threshold", "threshold": 0},
            {"name": "MFI", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
        ],
        "exit": [
            {"name": "TRIX", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "RSI", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
            {"name": "Momentum", "params": [{"name": "period", "default": 14, "type": "int"}], "signal_type": "cross_zero"},
        ],
    }
    
    @classmethod
    def get_indicators(cls) -> Dict[str, List[Dict]]:
        return cls.INDICATORS
    
    @classmethod
    def get_symbols(cls) -> List[Dict]:
        symbols = []
        for symbol, yf_symbol in cls.SYMBOL_MAP.items():
            if "USD=X" in yf_symbol:
                category = "forex"
            elif "-USD" in yf_symbol:
                category = "crypto"
            elif yf_symbol.startswith("^"):
                category = "indices"
            else:
                category = "commodities"
            symbols.append({"symbol": symbol, "yfinance": yf_symbol, "category": category})
        return symbols
    
    @classmethod
    def fetch_price_data(cls, symbol: str, timeframe: str, bars: int = 500) -> pd.DataFrame:
        yf_symbol = cls.SYMBOL_MAP.get(symbol, symbol)
        yf_interval = cls.TIMEFRAME_MAP.get(timeframe, "1h")
        
        end_date = datetime.now()
        if yf_interval in ["1m", "5m", "15m", "30m", "1h"]:
            start_date = end_date - timedelta(days=min(730, bars * 2))
        else:
            start_date = end_date - timedelta(days=bars * 3)
        
        logger.info(f"Fetching {yf_symbol} {yf_interval} from {start_date} to {end_date}")
        
        ticker = yf.Ticker(yf_symbol)
        df = ticker.history(interval=yf_interval, start=start_date, end=end_date, auto_adjust=True)
        
        if df.empty:
            raise ValueError(f"No data returned for {yf_symbol}")
        
        df.columns = df.columns.str.lower()
        required = ['open', 'high', 'low', 'close', 'volume']
        for col in required:
            if col not in df.columns:
                if col == 'volume':
                    df[col] = 0
                else:
                    raise ValueError(f"Missing column: {col}")
        
        return df[required].tail(bars)
    
    @classmethod
    def run_backtest(cls, config: Dict[str, Any]) -> Dict[str, Any]:
        try:
            symbol = config.get("symbol", "EURUSD")
            timeframe = config.get("timeframe", "H1")
            bars = config.get("bars", 500)
            
            engine_config = {
                "symbol": symbol,
                "trigger": config.get("trigger", {"name": "RSI", "params": [14]}),
                "confirmation": config.get("confirmation", {"name": "CCI", "params": [14]}),
                "baseline": config.get("baseline", {"name": "EMA", "params": [200]}),
                "volume": config.get("volume", {"name": "VolumeOscillator", "params": [5, 10]}),
                "exit": config.get("exit", {"name": "TRIX", "params": [14]}),
                "initial_balance": config.get("risk", {}).get("initial_balance", 10000),
                "lot_size": config.get("risk", {}).get("lot_size", 0.01),
                "risk_pct": config.get("risk", {}).get("risk_pct"),
                "atr_multiplier": config.get("risk", {}).get("atr_multiplier", 1.5),
                "max_hold": config.get("risk", {}).get("max_hold", 50),
                "distance_mult": config.get("risk", {}).get("distance_mult", 2.0),
            }
            
            price_data = cls.fetch_price_data(symbol, timeframe, bars)
            engine = SimpleBacktestEngine(engine_config)
            results = engine.run(price_data)
            metrics = cls._calculate_metrics(results['trades'], engine_config['initial_balance'])
            
            return {
                "success": True,
                "symbol": symbol,
                "timeframe": timeframe,
                "bars": len(price_data),
                "strategy": {
                    "c1": config.get("trigger", {}).get("name", "RSI"),
                    "c2": config.get("confirmation", {}).get("name", "CCI"),
                    "baseline": config.get("baseline", {}).get("name", "EMA"),
                    "volume": config.get("volume", {}).get("name", "VolumeOscillator"),
                    "exit": config.get("exit", {}).get("name", "TRIX"),
                },
                "results": {
                    "initial_balance": results['initial_balance'],
                    "final_balance": results['final_balance'],
                    "profit": results['profit'],
                    "profit_pct": results['profit_pct'],
                    "num_trades": results['num_trades'],
                },
                "metrics": metrics,
                "trades": results['trades'][-50:],
            }
            
        except Exception as e:
            logger.error(f"Backtest error: {e}")
            import traceback
            return {
                "success": False,
                "error": str(e),
                "traceback": traceback.format_exc(),
            }
    
    @classmethod
    def _calculate_metrics(cls, trades, initial_balance):
        if not trades:
            return {"win_rate": 0, "profit_factor": 0, "sharpe_ratio": 0, "max_drawdown_pct": 0, "avg_win": 0, "avg_loss": 0, "expectancy": 0}
        
        wins = [t for t in trades if t['profit'] > 0]
        losses = [t for t in trades if t['profit'] <= 0]
        
        total_wins = sum(t['profit'] for t in wins)
        total_losses = abs(sum(t['profit'] for t in losses))
        
        win_rate = len(wins) / len(trades) if trades else 0
        profit_factor = total_wins / total_losses if total_losses > 0 else float('inf')
        
        avg_win = total_wins / len(wins) if wins else 0
        avg_loss = total_losses / len(losses) if losses else 0
        expectancy = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)
        
        balance = initial_balance
        peak = balance
        max_dd = 0
        for t in trades:
            balance += t['profit']
            if balance > peak:
                peak = balance
            dd = (peak - balance) / peak * 100 if peak > 0 else 0
            if dd > max_dd:
                max_dd = dd
        
        returns = [t['profit'] / initial_balance for t in trades]
        avg_return = np.mean(returns) if returns else 0
        std_return = np.std(returns) if len(returns) > 1 else 0
        sharpe = (avg_return / std_return * np.sqrt(252)) if std_return > 0 else 0
        
        return {
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "sharpe_ratio": sharpe,
            "max_drawdown_pct": max_dd,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "expectancy": expectancy,
        }
