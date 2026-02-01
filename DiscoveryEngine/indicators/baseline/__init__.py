"""
Baseline Indicators Module

This module exports all baseline trend indicators for the NNFX discovery engine.
Baseline indicators are moving averages and trend filters that define the overall
market direction.

All indicators inherit from BaseIndicator and are auto-discovered by the
IndicatorRegistry when the discovery engine initializes.
"""

from .alma import ALMA
from .dema import DEMA
from .ema import EMA
from .frama import FRAMA
from .hull_ma import HullMA
from .jma import JMA
from .kama import KAMA
from .kalman_filter import KalmanFilter
from .mcginley_dynamic import McGinleyDynamic
from .sma import SMA
from .smma import SMMA
from .supertrend import SuperTrend
from .t3 import T3
from .tema import TEMA
from .turtle_trading_channel import TurtleTradingChannel
from .vidya import VIDYA
from .vwma import VWMA
from .zlema import ZLEMA

__all__ = [
    'ALMA',
    'DEMA',
    'EMA',
    'FRAMA',
    'HullMA',
    'JMA',
    'KAMA',
    'KalmanFilter',
    'McGinleyDynamic',
    'SMA',
    'SMMA',
    'SuperTrend',
    'T3',
    'TEMA',
    'TurtleTradingChannel',
    'VIDYA',
    'VWMA',
    'ZLEMA',
]
