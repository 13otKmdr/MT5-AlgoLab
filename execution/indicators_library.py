"""
Comprehensive Custom Indicators Library - 42 Indicators
Python implementations for Discovery Engine
"""
import numpy as np
import pandas as pd
from typing import Tuple
from numpy.lib.stride_tricks import sliding_window_view


class IndicatorLibrary:
    """Library of 42 custom trading indicators"""
    
    # ========== TREND INDICATORS (10) ==========
    
    @staticmethod
    def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: int = 6) -> np.ndarray:
        """Arnaud Legoux Moving Average"""
        m = offset * (period - 1)
        s = period / sigma
        
        # Vectorized weights calculation
        i_indices = np.arange(period)
        weights = np.exp(-((i_indices - m) ** 2) / (2 * s * s))
        weights /= weights.sum()
        
        # Vectorized convolution
        # Convolve with reversed weights to equivalent dot product behavior
        conv_res = np.convolve(prices, weights[::-1], mode='valid')

        result = np.zeros_like(prices)
        if len(result) >= period:
            result[period-1:] = conv_res

        return result
    
    @staticmethod
    def jma(prices: np.ndarray, period: int = 14, phase: int = 0) -> np.ndarray:
        """Jurik Moving Average (Simplified)"""
        # Optimized using pandas ewm which implements the same EMA formula
        return pd.Series(prices).ewm(span=period, adjust=False).mean().values
    
    @staticmethod
    def tema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Triple Exponential Moving Average"""
        ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
        return 3 * ema1 - 3 * ema2 + ema3
    
    @staticmethod
    def dema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Double Exponential Moving Average"""
        ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        return 2 * ema1 - ema2
    
    @staticmethod
    def kama(prices: np.ndarray, period: int = 10, fast: int = 2, slow: int = 30) -> np.ndarray:
        """Kaufman Adaptive Moving Average"""
        change = np.abs(prices - np.roll(prices, period))
        volatility = pd.Series(np.abs(np.diff(prices, prepend=prices[0]))).rolling(period).sum().values
        
        # Vectorized ER calculation
        er = np.zeros_like(prices)
        mask = (volatility != 0) & (~np.isnan(volatility))
        # Ensure we don't calculate for the first 'period' elements (where logic was skipped)
        mask[:period] = False

        er[mask] = change[mask] / volatility[mask]
        
        fastest = 2 / (fast + 1)
        slowest = 2 / (slow + 1)
        sc = (er * (fastest - slowest) + slowest) ** 2
        
        kama = np.zeros_like(prices)
        kama[0] = prices[0]
        for i in range(1, len(prices)):
            kama[i] = kama[i-1] + sc[i] * (prices[i] - kama[i-1])
        return kama
    
    @staticmethod
    def _wma(prices: np.ndarray, period: int) -> np.ndarray:
        """Weighted Moving Average (Vectorized Helper)"""
        # Vectorized implementation using convolution
        weights = np.arange(1, period + 1)
        w_sum = weights.sum()

        # Convolve with reversed weights to match sliding window dot product
        # mode='valid' returns N - K + 1 results
        res = np.convolve(prices, weights[::-1], mode='valid') / w_sum

        # Pad with NaNs at start to match rolling behavior
        out = np.full_like(prices, np.nan, dtype=np.float64)
        if len(out) >= period:
            out[period-1:] = res

        return out

    @staticmethod
    def hull_ma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Hull Moving Average"""
        half_period = int(period / 2)
        sqrt_period = int(np.sqrt(period))
        
        wma_half = IndicatorLibrary._wma(prices, half_period)
        wma_full = IndicatorLibrary._wma(prices, period)
        
        raw_hma = 2 * wma_half - wma_full
        hma = IndicatorLibrary._wma(raw_hma, sqrt_period)

        return hma
    
    @staticmethod
    def zlema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Zero Lag Exponential Moving Average"""
        lag = int((period - 1) / 2)
        data = 2 * prices - np.roll(prices, lag)
        return pd.Series(data).ewm(span=period, adjust=False).mean().values
    
    @staticmethod
    def t3(prices: np.ndarray, period: int = 5, vfactor: float = 0.7) -> np.ndarray:
        """T3 Moving Average"""
        c1 = -vfactor ** 3
        c2 = 3 * vfactor ** 2 + 3 * vfactor ** 3
        c3 = -6 * vfactor ** 2 - 3 * vfactor - 3 * vfactor ** 3
        c4 = 1 + 3 * vfactor + vfactor ** 3 + 3 * vfactor ** 2
        
        ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
        ema4 = pd.Series(ema3).ewm(span=period, adjust=False).mean().values
        ema5 = pd.Series(ema4).ewm(span=period, adjust=False).mean().values
        ema6 = pd.Series(ema5).ewm(span=period, adjust=False).mean().values
        
        return c1 * ema6 + c2 * ema5 + c3 * ema4 + c4 * ema3
    
    @staticmethod
    def vwma(prices: np.ndarray, volume: np.ndarray, period: int = 14) -> np.ndarray:
        """Volume Weighted Moving Average"""
        pv = prices * volume
        vwma = pd.Series(pv).rolling(period).sum().values / pd.Series(volume).rolling(period).sum().values
        return vwma
    
    @staticmethod
    def smma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Smoothed Moving Average"""
        smma = np.zeros_like(prices)
        smma[period-1] = np.mean(prices[:period])
        for i in range(period, len(prices)):
            smma[i] = (smma[i-1] * (period - 1) + prices[i]) / period
        return smma

    @staticmethod
    def ema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Exponential Moving Average"""
        return pd.Series(prices).ewm(span=period, adjust=False).mean().values

    @staticmethod
    def sma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Simple Moving Average"""
        return pd.Series(prices).rolling(window=period).mean().values
    
    # ========== MOMENTUM INDICATORS (12) ==========
    
    @staticmethod
    def impulse_macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> np.ndarray:
        """Impulse MACD (Histogram)"""
        ema_fast = pd.Series(prices).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(prices).ewm(span=slow, adjust=False).mean().values
        macd_line = ema_fast - ema_slow
        signal_line = pd.Series(macd_line).ewm(span=signal, adjust=False).mean().values
        return macd_line - signal_line
    
    @staticmethod
    def trix(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """TRIX - Triple Exponential Average"""
        ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
        
        trix = np.zeros_like(prices, dtype=np.float64)
        prev = np.roll(ema3, 1)

        # Vectorized calculation
        mask = (prev != 0) & (~np.isnan(prev))
        mask[0] = False # Skip first element

        trix[mask] = ((ema3[mask] - prev[mask]) / prev[mask]) * 10000
        return trix
    
    @staticmethod
    def rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Relative Strength Index"""
        delta = np.diff(prices, prepend=prices[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        avg_gain = pd.Series(gain).rolling(window=period).mean().values
        avg_loss = pd.Series(loss).rolling(window=period).mean().values
        
        rs = avg_gain / (avg_loss + 1e-10)
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def stochastic(high: np.ndarray, low: np.ndarray, close: np.ndarray, k_period: int = 14) -> np.ndarray:
        """Stochastic %K"""
        highest_high = pd.Series(high).rolling(window=k_period).max().values
        lowest_low = pd.Series(low).rolling(window=k_period).min().values

        # Calculate numerator and denominator
        numerator = (close - lowest_low) * 100
        denominator = highest_high - lowest_low

        # Initialize with default value (50) for cases where denominator is 0
        stoch_k = np.full_like(close, 50.0, dtype=np.float64)

        # Perform division where safe
        mask = (denominator != 0) & (~np.isnan(denominator))
        stoch_k[mask] = numerator[mask] / denominator[mask]

        # Match original behavior: values before period are 0
        stoch_k[:k_period-1] = 0.0

        return stoch_k
    
    @staticmethod
    def williams_r(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Williams %R"""
        highest_high = pd.Series(high).rolling(window=period).max().values
        lowest_low = pd.Series(low).rolling(window=period).min().values

        numerator = (highest_high - close) * -100
        denominator = highest_high - lowest_low

        # Initialize with default value (-50) for cases where denominator is 0
        williams = np.full_like(close, -50.0, dtype=np.float64)

        # Perform division where safe
        mask = (denominator != 0) & (~np.isnan(denominator))
        williams[mask] = numerator[mask] / denominator[mask]

        # Match original behavior: values before period are 0
        williams[:period-1] = 0.0

        return williams
    
    @staticmethod
    def cci(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 20) -> np.ndarray:
        """Commodity Channel Index"""
        typical_price = (high + low + close) / 3
        sma = pd.Series(typical_price).rolling(window=period).mean().values
        
        cci = np.zeros(len(close))
        for i in range(period - 1, len(close)):
            mean_dev = np.mean(np.abs(typical_price[i - period + 1:i + 1] - sma[i]))
            if mean_dev != 0:
                cci[i] = (typical_price[i] - sma[i]) / (0.015 * mean_dev)
        return cci
    
    @staticmethod
    def mfi(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, period: int = 14) -> np.ndarray:
        """Money Flow Index"""
        typical_price = (high + low + close) / 3
        money_flow = typical_price * volume
        
        delta = np.diff(typical_price, prepend=typical_price[0])
        positive_flow = np.where(delta > 0, money_flow, 0)
        negative_flow = np.where(delta < 0, money_flow, 0)
        
        positive_mf = pd.Series(positive_flow).rolling(period).sum().values
        negative_mf = pd.Series(negative_flow).rolling(period).sum().values
        
        mfi = 100 - (100 / (1 + positive_mf / (negative_mf + 1e-10)))
        return mfi
    
    @staticmethod
    def roc(prices: np.ndarray, period: int = 12) -> np.ndarray:
        """Rate of Change"""
        prev_prices = np.roll(prices, period)
        roc = np.zeros_like(prices, dtype=np.float64)

        # Safe division mask, excluding the first 'period' indices
        mask = (prev_prices != 0) & (~np.isnan(prev_prices))
        mask[:period] = False

        roc[mask] = ((prices[mask] - prev_prices[mask]) / prev_prices[mask]) * 100
        return roc
    
    @staticmethod
    def momentum(prices: np.ndarray, period: int = 10) -> np.ndarray:
        """Momentum"""
        mom = np.zeros_like(prices, dtype=np.float64)
        if len(prices) > period:
            mom[period:] = prices[period:] - prices[:-period]
        return mom
    
    @staticmethod
    def qqe(prices: np.ndarray, period: int = 5) -> np.ndarray:
        """QQE (Quantitative Qualitative Estimation)"""
        delta = np.diff(prices, prepend=prices[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        avg_gain = pd.Series(gain).rolling(window=period).mean().values
        avg_loss = pd.Series(loss).rolling(window=period).mean().values
        
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        return pd.Series(rsi).ewm(span=period, adjust=False).mean().values
    
    @staticmethod
    def ppo(prices: np.ndarray, fast: int = 12, slow: int = 26) -> np.ndarray:
        """Percentage Price Oscillator"""
        ema_fast = pd.Series(prices).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(prices).ewm(span=slow, adjust=False).mean().values
        return ((ema_fast - ema_slow) / ema_slow) * 100
    
    @staticmethod
    def ultimate_oscillator(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Ultimate Oscillator"""
        bp = close - np.minimum(low, np.roll(close, 1))
        tr = np.maximum(high, np.roll(close, 1)) - np.minimum(low, np.roll(close, 1))
        
        avg7 = pd.Series(bp).rolling(7).sum().values / pd.Series(tr).rolling(7).sum().values
        avg14 = pd.Series(bp).rolling(14).sum().values / pd.Series(tr).rolling(14).sum().values
        avg28 = pd.Series(bp).rolling(28).sum().values / pd.Series(tr).rolling(28).sum().values
        
        return 100 * ((4 * avg7 + 2 * avg14 + avg28) / 7)
    
    # ========== VOLATILITY INDICATORS (8) ==========
    
    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Average True Range"""
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period).mean().values
    
    @staticmethod
    def bb_width(prices: np.ndarray, period: int = 20, std_dev: float = 2.0) -> np.ndarray:
        """Bollinger Bands Width"""
        sma = pd.Series(prices).rolling(period).mean().values
        std = pd.Series(prices).rolling(period).std().values
        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)
        return (upper - lower) / sma * 100
    
    @staticmethod
    def keltner_width(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 20) -> np.ndarray:
        """Keltner Channel Width"""
        ema = pd.Series(close).ewm(span=period, adjust=False).mean().values
        atr = IndicatorLibrary.atr(high, low, close, period)
        upper = ema + (2 * atr)
        lower = ema - (2 * atr)
        return (upper - lower) / ema * 100
    
    @staticmethod
    def chaikin_volatility(high: np.ndarray, low: np.ndarray, period: int = 10) -> np.ndarray:
        """Chaikin Volatility"""
        hl_diff = high - low
        ema = pd.Series(hl_diff).ewm(span=period, adjust=False).mean().values

        prev_ema = np.roll(ema, period)
        cv = np.zeros_like(ema, dtype=np.float64)

        # Safe division mask, excluding the first 'period' indices (where roll wraps around)
        mask = (prev_ema != 0) & (~np.isnan(prev_ema))
        mask[:period] = False

        cv[mask] = ((ema[mask] - prev_ema[mask]) / prev_ema[mask]) * 100
        return cv
    
    @staticmethod
    def historical_volatility(prices: np.ndarray, period: int = 20) -> np.ndarray:
        """Historical Volatility"""
        log_returns = np.log(prices / np.roll(prices, 1))
        return pd.Series(log_returns).rolling(period).std().values * np.sqrt(252) * 100
    
    @staticmethod
    def ulcer_index(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Ulcer Index"""
        max_price = pd.Series(prices).rolling(period).max().values
        drawdown = ((prices - max_price) / max_price) * 100
        return np.sqrt(pd.Series(drawdown ** 2).rolling(period).mean().values)
    
    @staticmethod
    def mass_index(high: np.ndarray, low: np.ndarray, period: int = 25) -> np.ndarray:
        """Mass Index"""
        hl_range = high - low
        ema9 = pd.Series(hl_range).ewm(span=9, adjust=False).mean().values
        ema9_ema9 = pd.Series(ema9).ewm(span=9, adjust=False).mean().values
        ratio = ema9 / ema9_ema9
        return pd.Series(ratio).rolling(period).sum().values
    
    @staticmethod
    def donchian_width(high: np.ndarray, low: np.ndarray, period: int = 20) -> np.ndarray:
        """Donchian Channel Width"""
        upper = pd.Series(high).rolling(period).max().values
        lower = pd.Series(low).rolling(period).min().values
        middle = (upper + lower) / 2
        return (upper - lower) / middle * 100
    
    # ========== OSCILLATORS & OTHERS (12) ==========
    
    @staticmethod
    def aroon(high: np.ndarray, low: np.ndarray, period: int = 14) -> np.ndarray:
        """Aroon Oscillator"""
        # Vectorized implementation using sliding_window_view
        if len(high) <= period:
            return np.zeros(len(high))

        # Create sliding windows of shape (N - period + 1, period)
        high_windows = sliding_window_view(high, window_shape=period)
        low_windows = sliding_window_view(low, window_shape=period)

        # Argmax/Argmin along the window axis
        high_argmax = np.argmax(high_windows, axis=1)
        low_argmin = np.argmin(low_windows, axis=1)

        # Calculate Aroon Up/Down
        # The index returned by argmax is relative to the start of the window.
        # periods_since_high = period - 1 - high_argmax
        # Aroon Up = ((period - periods_since_high) / period) * 100
        #          = ((high_argmax + 1) / period) * 100
        aroon_up_vals = ((high_argmax + 1) / period) * 100
        aroon_down_vals = ((low_argmin + 1) / period) * 100
        
        # To match the original implementation, which started its loop at `period`,
        # we calculate the oscillator values starting from the second window (`[1:]`)
        # and then pad the result with `period` zeros at the beginning.
        oscillator = aroon_up_vals[1:] - aroon_down_vals[1:]
        return np.pad(oscillator, (period, 0))
    
    @staticmethod
    def adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Average Directional Index"""
        tr = np.maximum(high - low, np.maximum(np.abs(high - np.roll(close, 1)), np.abs(low - np.roll(close, 1))))
        
        plus_dm = np.where((high - np.roll(high, 1)) > (np.roll(low, 1) - low), 
                           np.maximum(high - np.roll(high, 1), 0), 0)
        minus_dm = np.where((np.roll(low, 1) - low) > (high - np.roll(high, 1)), 
                            np.maximum(np.roll(low, 1) - low, 0), 0)
        
        atr = pd.Series(tr).rolling(period).mean().values
        plus_di = 100 * pd.Series(plus_dm).rolling(period).mean().values / atr
        minus_di = 100 * pd.Series(minus_dm).rolling(period).mean().values / atr
        
        dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)
        return pd.Series(dx).rolling(period).mean().values
    
    @staticmethod
    def dmi(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Directional Movement Index"""
        plus_dm = np.where((high - np.roll(high, 1)) > (np.roll(low, 1) - low), 
                           np.maximum(high - np.roll(high, 1), 0), 0)
        minus_dm = np.where((np.roll(low, 1) - low) > (high - np.roll(high, 1)), 
                            np.maximum(np.roll(low, 1) - low, 0), 0)
        
        plus_di = pd.Series(plus_dm).rolling(period).mean().values
        minus_di = pd.Series(minus_dm).rolling(period).mean().values
        
        return plus_di - minus_di
    
    @staticmethod
    def vortex(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Vortex Indicator"""
        vm_plus = np.abs(high - np.roll(low, 1))
        vm_minus = np.abs(low - np.roll(high, 1))
        tr = np.maximum(high - low, np.maximum(np.abs(high - np.roll(close, 1)), np.abs(low - np.roll(close, 1))))
        
        vi_plus = pd.Series(vm_plus).rolling(period).sum().values / pd.Series(tr).rolling(period).sum().values
        vi_minus = pd.Series(vm_minus).rolling(period).sum().values / pd.Series(tr).rolling(period).sum().values
        
        return vi_plus - vi_minus
    
    @staticmethod
    def cmf(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, period: int = 20) -> np.ndarray:
        """Chaikin Money Flow"""
        mf_multiplier = ((close - low) - (high - close)) / (high - low + 1e-10)
        mf_volume = mf_multiplier * volume
        return pd.Series(mf_volume).rolling(period).sum().values / pd.Series(volume).rolling(period).sum().values * 100
    
    @staticmethod
    def obv(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
        """On Balance Volume"""
        direction = np.sign(np.diff(close, prepend=close[0]))
        return np.cumsum(direction * volume)
    
    @staticmethod
    def fisher_transform(high: np.ndarray, low: np.ndarray, period: int = 10) -> np.ndarray:
        """Fisher Transform"""
        median = (high + low) / 2
        max_high = pd.Series(high).rolling(period).max().values
        min_low = pd.Series(low).rolling(period).min().values
        
        value = 2 * ((median - min_low) / (max_high - min_low + 1e-10) - 0.5)
        value = np.clip(value, -0.999, 0.999)
        
        # Vectorized calculation using EWM (replacing Python loop)
        # term = ln((1+v)/(1-v))
        term = np.full_like(value, np.nan, dtype=np.float64)
        mask = ~np.isnan(value)
        term[mask] = np.log((1 + value[mask]) / (1 - value[mask]))

        fisher = pd.Series(term).ewm(alpha=0.5, adjust=False).mean().values
        
        return fisher
    
    @staticmethod
    def schaff_trend(prices: np.ndarray, fast: int = 23, slow: int = 50, cycle: int = 10) -> np.ndarray:
        """Schaff Trend Cycle"""
        macd = pd.Series(prices).ewm(span=fast).mean().values - pd.Series(prices).ewm(span=slow).mean().values
        
        # Vectorized implementation
        s = pd.Series(macd)
        # Shift by 1 because original loop used past 'cycle' values (excluding current)
        min_macd = s.rolling(window=cycle).min().shift(1).values
        max_macd = s.rolling(window=cycle).max().shift(1).values

        numerator = (macd - min_macd) * 100
        denominator = max_macd - min_macd

        # Initialize with 0.0 to match original behavior (and handle start period)
        stoch_k = np.full_like(macd, 0.0, dtype=np.float64)

        mask = (denominator != 0) & (~np.isnan(denominator))
        stoch_k[mask] = numerator[mask] / denominator[mask]
        
        return pd.Series(stoch_k).ewm(span=3).mean().values
    
    @staticmethod
    def elder_ray_bull(high: np.ndarray, close: np.ndarray, period: int = 13) -> np.ndarray:
        """Elder Ray Bull Power"""
        ema = pd.Series(close).ewm(span=period, adjust=False).mean().values
        return high - ema
    
    @staticmethod
    def elder_ray_bear(low: np.ndarray, close: np.ndarray, period: int = 13) -> np.ndarray:
        """Elder Ray Bear Power"""
        ema = pd.Series(close).ewm(span=period, adjust=False).mean().values
        return low - ema
    
    @staticmethod
    def awesome_oscillator(high: np.ndarray, low: np.ndarray) -> np.ndarray:
        """Awesome Oscillator"""
        median = (high + low) / 2
        sma5 = pd.Series(median).rolling(5).mean().values
        sma34 = pd.Series(median).rolling(34).mean().values
        return sma5 - sma34
    
    @staticmethod
    def klinger_oscillator(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray) -> np.ndarray:
        """Klinger Oscillator"""
        hlc = (high + low + close) / 3
        dm = high - low
        trend = np.where(hlc > np.roll(hlc, 1), 1, -1)
        vf = volume * trend * dm
        
        ema34 = pd.Series(vf).ewm(span=34, adjust=False).mean().values
        ema55 = pd.Series(vf).ewm(span=55, adjust=False).mean().values
        
        return ema34 - ema55

    @staticmethod
    def volume_oscillator(volume: np.ndarray, fast: int = 5, slow: int = 10) -> np.ndarray:
        """Volume Oscillator"""
        ema_fast = pd.Series(volume).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(volume).ewm(span=slow, adjust=False).mean().values
        return ((ema_fast - ema_slow) / ema_slow) * 100

    @staticmethod
    def wae(high: np.ndarray, low: np.ndarray, close: np.ndarray, 
            sensitivity: int = 150, fast: int = 20, slow: int = 40, channel: int = 20, mult: float = 2.0) -> np.ndarray:
        """
        Waddah Attar Explosion (Simplified)
        Returns: Positive value for bullish explosion, negative for bearish.
        """
        # Explosion calc (MACD based)
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd = ema_fast - ema_slow
        
        # Dead zone (Bollinger Band based)
        std = pd.Series(close).rolling(channel).std().values
        dead_zone = mult * std
        
        # Trend
        trend = macd - np.roll(macd, 1)
        trend[np.isnan(trend)] = 0
        
        # Simplified Explosion Signal (Vectorized)
        explosion_val = trend * sensitivity

        # Use np.where for vectorization
        # Condition: abs(trend * sensitivity) > dead_zone
        mask = np.abs(explosion_val) > dead_zone
        explosion = np.where(mask, explosion_val, 0.0)

        # Match original behavior: index 0 is always 0 (loop started at 1)
        if len(explosion) > 0:
            explosion[0] = 0.0

        return explosion

    @staticmethod
    def waddah_attar_explosion(close: np.ndarray, sensitivity: int = 150) -> np.ndarray:
        """Alias for WAE using close only (simplified)"""
        # Simple MACD-based explosion detection
        fast = 20
        slow = 40
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd = ema_fast - ema_slow
        trend = macd - np.roll(macd, 1)
        trend[np.isnan(trend)] = 0
        return trend * sensitivity

    @staticmethod
    def schaff_trend_cycle(close: np.ndarray, period: int = 10, fast: int = 23, slow: int = 50) -> np.ndarray:
        """
        Schaff Trend Cycle (STC) - Combines MACD with stochastic
        Returns: Value between 0-100, above 50 bullish, below 50 bearish
        """
        # Calculate MACD
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd = ema_fast - ema_slow
        
        # Stochastic of MACD (Vectorized)
        def stoch_rsi(data, period):
            s = pd.Series(data)
            min_val = s.rolling(window=period).min().values
            max_val = s.rolling(window=period).max().values

            numerator = (data - min_val) * 100
            denominator = max_val - min_val

            # Initialize with default value (50) for cases where denominator is 0
            # Explicitly use float64 to prevent int type inference from input data
            result = np.full_like(data, 50.0, dtype=np.float64)

            # Perform division where safe
            mask = (denominator != 0) & (~np.isnan(denominator))
            result[mask] = numerator[mask] / denominator[mask]

            # Match original behavior: values before period are 0
            if len(result) > period:
                result[:period] = 0.0
            result = np.zeros_like(data, dtype=np.float64)

            if len(data) > period:
                # Default to 50.0 where calculation can't happen or denominator is 0
                calc_slice = np.full(len(data) - period, 50.0, dtype=np.float64)

                num_slice = numerator[period:]
                denom_slice = denominator[period:]

                valid = (denom_slice != 0) & (~np.isnan(denom_slice))

                np.divide(num_slice, denom_slice, out=calc_slice, where=valid)

                result[period:] = calc_slice

            return result
        
        stc1 = stoch_rsi(macd, period)
        
        # Smooth with EMA
        stc = pd.Series(stc1).ewm(span=3, adjust=False).mean().values
        
        # Second pass stochastic
        stc2 = stoch_rsi(stc, period)
        
        # Final smoothing
        result = pd.Series(stc2).ewm(span=3, adjust=False).mean().values
        
        # Convert to signal: above 50 = bullish (+1 equivalent), below 50 = bearish (-1 equivalent)
        # For cross_zero normalization, shift to -50 to +50 range
        return result - 50
