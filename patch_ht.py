with open("DiscoveryEngine/indicators/baseline/half_trend.py", "r") as f:
    code = f.read()

import re

# We need to replace the inside of the loop and add precalc before it.
search = """        # Initialize from the beginning
        max_low_price = np.max(low[:amplitude])
        min_high_price = np.min(high[:amplitude])

        for i in range(amplitude, n):
            # Calculate lowest low and highest high over amplitude period
            low_price_i = np.min(low[i - amplitude + 1:i + 1])
            high_price_i = np.max(high[i - amplitude + 1:i + 1])

            # Calculate SMA of high and low
            low_ma = pd.Series(low[i - amplitude + 1:i + 1]).mean()
            high_ma = pd.Series(high[i - amplitude + 1:i + 1]).mean()"""

replace = """        # Initialize from the beginning
        max_low_price = np.max(low[:amplitude])
        min_high_price = np.min(high[:amplitude])

        # Optimization: Pre-calculate rolling statistics outside the loop
        # to avoid massive pandas.Series instantiation overhead in each iteration.
        low_series = pd.Series(low)
        high_series = pd.Series(high)

        low_price_arr = low_series.rolling(window=amplitude, min_periods=1).min().values
        high_price_arr = high_series.rolling(window=amplitude, min_periods=1).max().values
        low_ma_arr = low_series.rolling(window=amplitude, min_periods=1).mean().values
        high_ma_arr = high_series.rolling(window=amplitude, min_periods=1).mean().values

        for i in range(amplitude, n):
            # Use pre-calculated values (O(1) array lookup instead of O(K) slicing/Series creation)
            low_price_i = low_price_arr[i]
            high_price_i = high_price_arr[i]

            # Use pre-calculated SMA
            low_ma = low_ma_arr[i]
            high_ma = high_ma_arr[i]"""

new_code = code.replace(search, replace)
if new_code == code:
    print("Failed to replace!")
else:
    with open("DiscoveryEngine/indicators/baseline/half_trend.py", "w") as f:
        f.write(new_code)
    print("Replaced successfully!")
