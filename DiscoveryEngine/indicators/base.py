"""
Base Indicator Class
All indicators must inherit from this class to be auto-discovered.
"""
from abc import ABC, abstractmethod
import numpy as np

class BaseIndicator(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Unique name of the indicator"""
        pass

    @property
    @abstractmethod
    def type(self) -> str:
        """Type: trend, momentum, volatility, or oscillator"""
        pass
    
    @abstractmethod
    def calculate(self, open_p: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, **kwargs) -> np.ndarray:
        """
        Calculate the indicator.
        Returns numpy array of the same length as inputs.
        """
        pass
