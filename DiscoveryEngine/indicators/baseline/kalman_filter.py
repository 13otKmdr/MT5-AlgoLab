from ..base import BaseIndicator
import numpy as np


class KalmanFilter(BaseIndicator):
    """
    Kalman Filter

    The Kalman Filter is an advanced adaptive filter that tracks price changes
    using velocity and distance calculations. It reduces lag compared to traditional
    moving averages by estimating the true price from noisy observations.

    Algorithm:
    - Distance = Price[i] - Value[i-1]
    - Error = Value[i-1] + Distance * sqrt(Sharpness * K / 100)
    - Velocity[i] = Velocity[i-1] + Distance * K / 100
    - Value[i] = Error + Velocity[i]

    Parameters:
    - K: Kalman gain parameter (default: 1.0)
    - sharpness: Controls responsiveness (default: 1.0)
    - mode: Price type (0=close, 1=open, 2=high, 3=low, 4=median, 5=typical, 6=weighted)
    - draw_begin: Number of bars to skip at the beginning (default: 500)

    Reference: Kalman Filter adaptation for trading
    """

    @property
    def name(self):
        return "KALMAN_FILTER"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, K=1.0, sharpness=1.0, mode=6, draw_begin=500, **kwargs):
        """
        Calculate Kalman Filter indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            K: Kalman gain parameter (default: 1.0)
            sharpness: Responsiveness control (default: 1.0)
            mode: Price type (0=close, 1=open, 2=high, 3=low, 4=median, 5=typical, 6=weighted)
            draw_begin: Bars to skip at beginning (default: 500)
            **kwargs: Additional parameters

        Returns:
            numpy array: Kalman Filter values
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        # Select price based on mode
        if mode == 0:
            price = close
        elif mode == 1:
            price = open_p
        elif mode == 2:
            price = high
        elif mode == 3:
            price = low
        elif mode == 4:
            price = (high + low) / 2
        elif mode == 5:
            price = (high + low + close) / 3
        elif mode == 6:
            price = (high + low + 2 * close) / 4
        else:
            price = close

        # Edge case: insufficient data
        if len(price) <= draw_begin:
            return np.full_like(price, np.nan, dtype=np.float64)

        # Initialize result array
        result = np.full_like(price, np.nan, dtype=np.float64)

        # Initialize with first price
        value = price[draw_begin]
        velocity = 0.0

        # Calculate Kalman Filter for each bar (from draw_begin down to 0)
        # MT5 goes from newest to oldest (draw_begin down to 0)
        # Python goes from oldest to newest, so we need to reverse
        for i in range(draw_begin, len(price)):
            # Calculate distance from current price to filtered value
            distance = price[i] - value

            # Calculate error and update velocity
            error = value + distance * np.sqrt(sharpness * K / 100.0)
            velocity = velocity + distance * K / 100.0

            # Update filtered value
            value = error + velocity

            # Store result
            result[i] = value

        return result
