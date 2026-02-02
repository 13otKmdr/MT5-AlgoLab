from .base import BaseIndicator

import numpy as np
import pandas as pd

class IndicatorLibrary:
    # ========== Volatility Indicators ==========
    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Average True Range"""
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period).mean().values

    @staticmethod
    def keltner_width(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 20) -> np.ndarray:
        """Keltner Channel Width - Legacy wrapper"""
        from .volume.keltner_width import KeltnerWidth

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = KeltnerWidth()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def donchian_width(high: np.ndarray, low: np.ndarray, period: int = 20) -> np.ndarray:
        """Donchian Channel Width - Legacy wrapper"""
        from .volume.donchian_width import DonchianWidth

        # Generate synthetic OHLCV data
        close = (high + low) / 2
        open_p = close
        volume = np.ones_like(high)

        indicator = DonchianWidth()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def bb_width(prices: np.ndarray, period: int = 20, std_dev: float = 2.0) -> np.ndarray:
        """Bollinger Bands Width - Legacy wrapper"""
        from .volume.bollinger_width import BollingerWidth

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = BollingerWidth()
        return indicator.calculate(open_p, high, low, close, volume, period=period, std_dev=std_dev)

    @staticmethod
    def chaikin_volatility(high: np.ndarray, low: np.ndarray, period: int = 10) -> np.ndarray:
        """Chaikin Volatility - Legacy wrapper"""
        from .volume.chaikin_volatility import ChaikinVolatility

        # Generate synthetic OHLCV data
        close = (high + low) / 2
        open_p = close
        volume = np.ones_like(high)

        indicator = ChaikinVolatility()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def mass_index(high: np.ndarray, low: np.ndarray, period: int = 25) -> np.ndarray:
        """Mass Index - Legacy wrapper"""
        from .volume.mass_index import MassIndex

        # Generate synthetic OHLCV data
        close = (high + low) / 2
        open_p = close
        volume = np.ones_like(high)

        indicator = MassIndex()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def schaff_trend(prices: np.ndarray, fast: int = 23, slow: int = 50, cycle: int = 10) -> np.ndarray:
        """Schaff Trend Cycle - Legacy wrapper"""
        from .trigger.schaff_trend_cycle import SchaffTrendCycle

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = SchaffTrendCycle()
        return indicator.calculate(open_p, high, low, close, volume, period=cycle, fast=fast, slow=slow)

    @staticmethod
    def schaff_trend_cycle(close: np.ndarray, period: int = 10, fast: int = 23, slow: int = 50) -> np.ndarray:
        """Schaff Trend Cycle (STC) - Legacy wrapper"""
        from .trigger.schaff_trend_cycle import SchaffTrendCycle

        # Generate synthetic OHLCV data
        open_p = close
        high = close
        low = close
        volume = np.ones_like(close)

        indicator = SchaffTrendCycle()
        return indicator.calculate(open_p, high, low, close, volume, period=period, fast=fast, slow=slow)

    @staticmethod
    def ulcer_index(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Ulcer Index - Legacy wrapper"""
        from .volume.ulcer_index import UlcerIndex

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = UlcerIndex()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def historical_volatility(prices: np.ndarray, period: int = 20) -> np.ndarray:
        """Historical Volatility - Legacy wrapper"""
        from .volume.historical_volatility import HistoricalVolatility

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = HistoricalVolatility()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    # ========== Baseline/Trend Indicators ==========
    @staticmethod
    def sma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Simple Moving Average - Legacy wrapper"""
        from .baseline.sma import SMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = SMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def ema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Exponential Moving Average - Legacy wrapper"""
        from .baseline.ema import EMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = EMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def smma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Smoothed Moving Average - Legacy wrapper"""
        from .baseline.smma import SMMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = SMMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def hull_ma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Hull Moving Average - Legacy wrapper"""
        from .baseline.hull_ma import HullMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = HullMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: float = 6) -> np.ndarray:
        """Arithmetic Lagrange Moving Average - Legacy wrapper"""
        from .baseline.alma import ALMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = ALMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period, offset=offset, sigma=sigma)

    @staticmethod
    def jma(prices: np.ndarray, period: int = 14, phase: float = 0) -> np.ndarray:
        """Jurik Moving Average - Legacy wrapper"""
        from .baseline.jma import JMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = JMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period, phase=phase)

    @staticmethod
    def tema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Triple Exponential Moving Average - Legacy wrapper"""
        from .baseline.tema import TEMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = TEMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def dema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Double Exponential Moving Average - Legacy wrapper"""
        from .baseline.dema import DEMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = DEMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def kama(prices: np.ndarray, period: int = 14, fast: int = 2, slow: int = 30) -> np.ndarray:
        """Kaufman Adaptive Moving Average - Legacy wrapper"""
        from .baseline.kama import KAMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = KAMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period, fast=fast, slow=slow)

    @staticmethod
    def zlema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Zero Lag Exponential Moving Average - Legacy wrapper"""
        from .baseline.zlema import ZLEMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = ZLEMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def t3(prices: np.ndarray, period: int = 14, vfactor: float = 0.7) -> np.ndarray:
        """T3 Moving Average - Legacy wrapper"""
        from .baseline.t3 import T3

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = T3()
        return indicator.calculate(open_p, high, low, close, volume, period=period, vfactor=vfactor)

    @staticmethod
    def vwma(prices: np.ndarray, volume: np.ndarray, period: int = 14) -> np.ndarray:
        """Volume Weighted Moving Average - Legacy wrapper"""
        from .baseline.vwma import VWMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices

        indicator = VWMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    # ========== Momentum Indicators ==========
    @staticmethod
    def rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Relative Strength Index - Legacy wrapper"""
        from .trigger.rsi import RSI

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = RSI()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def impulse_macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> np.ndarray:
        """Impulse MACD - Legacy wrapper"""
        from .trigger.impulse_macd import ImpulseMACD

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = ImpulseMACD()
        return indicator.calculate(open_p, high, low, close, volume, fast=fast, slow=slow, signal=signal)

    @staticmethod
    def trix(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """TRIX - Legacy wrapper"""
        from .trigger.trix import TRIX

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = TRIX()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def stochastic(high: np.ndarray, low: np.ndarray, close: np.ndarray, k_period: int = 14) -> np.ndarray:
        """Stochastic Oscillator - Legacy wrapper"""
        from .trigger.stochastic import Stochastic

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = Stochastic()
        return indicator.calculate(open_p, high, low, close, volume, k_period=k_period)

    @staticmethod
    def williams_r(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Williams %R - Legacy wrapper"""
        from .trigger.williams_r import WilliamsR

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = WilliamsR()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def cci(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 20) -> np.ndarray:
        """Commodity Channel Index - Legacy wrapper"""
        from .trigger.cci import CCI

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = CCI()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def mfi(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, period: int = 14) -> np.ndarray:
        """Money Flow Index - Legacy wrapper"""
        from .volume.mfi import MFI

        # Generate synthetic OHLCV data
        open_p = close

        indicator = MFI()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def roc(prices: np.ndarray, period: int = 12) -> np.ndarray:
        """Rate of Change - Legacy wrapper"""
        from .trigger.roc import ROC

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = ROC()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def momentum(prices: np.ndarray, period: int = 10) -> np.ndarray:
        """Momentum - Legacy wrapper"""
        from .trigger.momentum import Momentum

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = Momentum()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def qqe(prices: np.ndarray, period: int = 5) -> np.ndarray:
        """Quantitative Qualitative Estimation - Legacy wrapper"""
        from .trigger.qqe import QQE

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = QQE()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def ppo(prices: np.ndarray, fast: int = 12, slow: int = 26) -> np.ndarray:
        """Percentage Price Oscillator - Legacy wrapper"""
        from .trigger.ppo import PPO

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = PPO()
        return indicator.calculate(open_p, high, low, close, volume, fast=fast, slow=slow)

    @staticmethod
    def ultimate_oscillator(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Ultimate Oscillator - Legacy wrapper"""
        from .trigger.ultimate_oscillator import UltimateOscillator

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = UltimateOscillator()
        return indicator.calculate(open_p, high, low, close, volume)

    @staticmethod
    def fisher_transform(high: np.ndarray, low: np.ndarray, period: int = 10) -> np.ndarray:
        """Fisher Transform - Legacy wrapper"""
        from .trigger.fisher_transform import FisherTransform

        # Generate synthetic OHLCV data from high and low
        close = (high + low) / 2
        open_p = close
        volume = np.ones_like(high)

        indicator = FisherTransform()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    # ========== Volume Indicators ==========
    @staticmethod
    def obv(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
        """On Balance Volume - Legacy wrapper"""
        from .volume.obv import OBV

        # Generate synthetic OHLCV data
        open_p = close
        high = close
        low = close

        indicator = OBV()
        return indicator.calculate(open_p, high, low, close, volume)

    @staticmethod
    def cmf(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, period: int = 20) -> np.ndarray:
        """Chaikin Money Flow - Legacy wrapper"""
        from .volume.cmf import CMF

        # Generate synthetic OHLCV data
        open_p = close

        indicator = CMF()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def volume_oscillator(volume: np.ndarray, fast: int = 5, slow: int = 10) -> np.ndarray:
        """Volume Oscillator - Legacy wrapper"""
        from .volume.volume_oscillator import VolumeOscillator

        # Generate synthetic OHLCV data
        close = volume
        open_p = close
        high = close
        low = close

        indicator = VolumeOscillator()
        return indicator.calculate(open_p, high, low, close, volume, fast=fast, slow=slow)

    @staticmethod
    def vortex(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Vortex Indicator - Legacy wrapper"""
        from .trigger.vortex import Vortex

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = Vortex()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def klinger_oscillator(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray) -> np.ndarray:
        """Klinger Oscillator - Legacy wrapper"""
        from .volume.klinger_oscillator import KlingerOscillator

        # Generate synthetic OHLCV data
        open_p = close

        indicator = KlingerOscillator()
        return indicator.calculate(open_p, high, low, close, volume)

    @staticmethod
    def wae(high: np.ndarray, low: np.ndarray, close: np.ndarray,
            sensitivity: int = 150, fast: int = 20, slow: int = 40, channel: int = 20, mult: float = 2.0) -> np.ndarray:
        """Waddah Attar Explosion (WAE) - Legacy wrapper"""
        from .volume.wae import WAE

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = WAE()
        return indicator.calculate(open_p, high, low, close, volume, sensitivity=sensitivity, fast=fast, slow=slow, channel=channel, mult=mult)

    @staticmethod
    def waddah_attar_explosion(close: np.ndarray, sensitivity: int = 150) -> np.ndarray:
        """Waddah Attar Explosion (simplified) - Legacy wrapper"""
        from .volume.wae import WAE

        # Generate synthetic OHLCV data from close array
        open_p = close
        high = close
        low = close
        volume = np.ones_like(close)

        indicator = WAE()
        # Use default parameters for simplified version
        return indicator.calculate(open_p, high, low, close, volume, sensitivity=sensitivity)

    # ========== Additional Trigger Indicators ==========
    @staticmethod
    def aroon(high: np.ndarray, low: np.ndarray, period: int = 14) -> np.ndarray:
        """Aroon Indicator - Legacy wrapper"""
        from .trigger.aroon import Aroon

        # Generate synthetic OHLCV data
        close = (high + low) / 2
        open_p = close
        volume = np.ones_like(high)

        indicator = Aroon()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Average Directional Index - Legacy wrapper"""
        from .trigger.adx import ADX

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = ADX()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def dmi(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Directional Movement Index - Legacy wrapper"""
        from .trigger.dmi import DMI

        # Generate synthetic OHLCV data
        open_p = close
        volume = np.ones_like(close)

        indicator = DMI()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def elder_ray_bull(high: np.ndarray, close: np.ndarray, period: int = 13) -> np.ndarray:
        """Elder Ray Bull Power - Legacy wrapper"""
        from .trigger.elder_ray_bull import ElderRayBull

        # Generate synthetic OHLCV data
        open_p = close
        low = close
        volume = np.ones_like(close)

        indicator = ElderRayBull()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def elder_ray_bear(low: np.ndarray, close: np.ndarray, period: int = 13) -> np.ndarray:
        """Elder Ray Bear Power - Legacy wrapper"""
        from .trigger.elder_ray_bear import ElderRayBear

        # Generate synthetic OHLCV data
        open_p = close
        high = close
        volume = np.ones_like(close)

        indicator = ElderRayBear()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def awesome_oscillator(high: np.ndarray, low: np.ndarray) -> np.ndarray:
        """Awesome Oscillator - Legacy wrapper"""
        from .trigger.awesome_oscillator import AwesomeOscillator

        # Generate synthetic OHLCV data
        close = (high + low) / 2
        open_p = close
        volume = np.ones_like(high)

        indicator = AwesomeOscillator()
        return indicator.calculate(open_p, high, low, close, volume)
