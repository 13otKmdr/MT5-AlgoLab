"""
Trend Indicators Module

This module contains trend indicators ported from MT5 to Python during Wave 1.
Trend indicators are used for trend identification, baseline filtering, and
market direction analysis.

Indicators:
    - ALMA: Arnaud Legoux Moving Average
    - HMA: Hull Moving Average (fully implemented)
    - JMA: Jurik Moving Average
    - Supertrend: Trend-following indicator with ATR bands
    - T3_MA: Tillson T3 Moving Average
    - McGinley: McGinley Dynamic Average
    - EDSMA: End Point Moving Average
    - LSMA: Least Squares Moving Average
    - VAMA: Volatility Adaptive Moving Average
    - Vidya: Variable Index Dynamic Average
    - TMA: Triangular Moving Average
    - And 15 more specialized trend indicators
"""

from .ALMA import ALMA
from .alma_1_1 import alma_1_1
from .Camarilla_Channel import Camarilla_Channel
from .Cronex_TDeMarker_Z_Cross import Cronex_TDeMarker_Z_Cross
from .CustomATR import CustomATR
from .DeMark_Channel import DeMark_Channel
from .EDSMA import EDSMA
from .HMA import HMA
from .Hull_average_2 import Hull_average_2
from .JMA import JMA
from .LSMA import LSMA
from .MarketProfile import MarketProfile
from .McGinley import McGinley
from .McGinley_Dynamic import McGinley_Dynamic
from .McGinley_dynamic_average__official_ import McGinley_dynamic_average__official_
from .MurreyMath_Channel import MurreyMath_Channel
from .Super_smoother import Super_smoother
from .supertrend import SUPERTREND
from .T3_MA import T3_MA
from .TMA import TMA
from .TrendMagic import TrendMagic
from .TriMAgen import TriMAgen
from .twopolesupersmootherfilter import twopolesupersmootherfilter
from .VAMA import VAMA
from .Vidya import Vidya
from .WaveTrend import WaveTrend

__all__ = [
    'ALMA',
    'alma_1_1',
    'Camarilla_Channel',
    'Cronex_TDeMarker_Z_Cross',
    'CustomATR',
    'DeMark_Channel',
    'EDSMA',
    'HMA',
    'Hull_average_2',
    'JMA',
    'LSMA',
    'MarketProfile',
    'McGinley',
    'McGinley_Dynamic',
    'McGinley_dynamic_average__official_',
    'MurreyMath_Channel',
    'Super_smoother',
    'SUPERTREND',
    'T3_MA',
    'TMA',
    'TrendMagic',
    'TriMAgen',
    'twopolesupersmootherfilter',
    'VAMA',
    'Vidya',
    'WaveTrend',
]
