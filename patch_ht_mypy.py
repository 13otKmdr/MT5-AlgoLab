with open("DiscoveryEngine/indicators/baseline/half_trend.py", "r") as f:
    code = f.read()

# Replace the specific mypy error return line
search = "        return pd.Series(tr).rolling(window=period, min_periods=1).mean().values"
replace = "        return np.asarray(pd.Series(tr).rolling(window=period, min_periods=1).mean().values)"

new_code = code.replace(search, replace)
if new_code == code:
    print("Failed to replace!")
else:
    with open("DiscoveryEngine/indicators/baseline/half_trend.py", "w") as f:
        f.write(new_code)
    print("Replaced successfully!")
