#!/usr/bin/env python
"""Copy remaining nested file with long path issue."""
import shutil
from pathlib import Path
import os

source_file = Path(r"C:\Users\Administrator\Documents\MT5-Indicator-Lib\Indicators\Indicators\StonehillFOREX\UntestedMT5\Volume_Volatility\Trend-Direction-DSEMA-Smoothed\Trend Direction and Force DSEMA Smoothed MT5 Indicator.mq5")
dest_dir = Path("MT5/Indicators/Indicators/StonehillFOREX/UntestedMT5/Volume_Volatility/Trend-Direction-DSEMA-Smoothed").resolve()
dest_file = dest_dir / "Trend_Direction_and_Force_DSEMA_Smoothed_MT5_Indicator.mq5"

dest_dir.mkdir(parents=True, exist_ok=True)

if len(str(dest_file)) > 260:
    dest_file_ext = "\\\\?\\" + str(dest_file.absolute())
    with open(source_file, 'rb') as src, open(dest_file_ext, 'wb') as dst:
        dst.write(src.read())
    print(f"Copied using extended path: {dest_file.name}")
else:
    shutil.copy2(source_file, dest_file)
    print(f"Copied: {dest_file}")

check_path = dest_dir / "Trend_Direction_and_Force_DSEMA_Smoothed_MT5_Indicator.mq5"
print(f"File exists: {check_path.exists()}")
