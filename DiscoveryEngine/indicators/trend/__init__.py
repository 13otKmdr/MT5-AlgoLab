"""
Trend Indicators
Ported from MT5 .mq5 indicators using transpiler tool.
"""

from .ALMA import ALMA
from .Camarilla_Channel import CAMARILLA_CHANNELS
from .Cronex_TDeMarker_Z_Cross import CRONEX_TDEMARKER_Z_CROSS
from .CustomATR import CUSTOMATR
from .DeMark_Channel import DEMARK_CHANNEL
from .EDSMA import EDSMA
from .HMA import HMA
from .Hull_average_2 import HULL
from .JMA import JMA
from .LSMA import LSMA
from .MarketProfile import MARKETPROFILE
from .McGinley import MCGINLEY
from .McGinley_Dynamic import MCGINLEY_DYNAMIC
# Skipped: filename has invalid characters
from .MurreyMath_Channel import MURREY_MATH_CHANNELS
from .Super_smoother import SUPER_SMOOTHER
from .T3_MA import T3_MA
from .TMA import TMA
from .TrendMagic import TRENDMAGIC
from .TriMAgen import TRIMAGEN
from .VAMA import VAMA
from .Vidya import VIDYA
from .WaveTrend import WAVETREND
from .alma_1_1 import ALMA
from .supertrend import SUPERTREND
from .twopolesupersmootherfilter import TWOPOLESUPERSMOOTHERFILTER

__all__ = [
    'ALMA',
    'CAMARILLA_CHANNELS',
    'CRONEX_TDEMARKER_Z_CROSS',
    'CUSTOMATR',
    'DEMARK_CHANNEL',
    'EDSMA',
    'HMA',
    'HULL',
    'JMA',
    'LSMA',
    'MARKETPROFILE',
    'MCGINLEY',
    'MCGINLEY_DYNAMIC',
    'MURREY_MATH_CHANNELS',
    'SUPERTREND',
    'SUPER_SMOOTHER',
    'T3_MA',
    'TMA',
    'TRENDMAGIC',
    'TRIMAGEN',
    'TWOPOLESUPERSMOOTHERFILTER',
    'VAMA',
    'VIDYA',
    'WAVETREND',
]
