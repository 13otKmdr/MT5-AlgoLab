#!/usr/bin/env python
"""Copy remaining file with long path issue using workaround."""
import shutil
from pathlib import Path
import os

# Enable long path support on Windows
if os.name == 'nt':
    import ctypes
    ctypes.windll.kernel32.SetErrorMode(0x0001)  # SEM_FAILCRITICALERRORS

source_file = Path(r"C:\Users\Administrator\Documents\MT5-Indicator-Lib\Indicators\StonehillFOREX\UntestedMT5\Volume_Volatility\Trend-Direction-DSEMA-Smoothed\Trend Direction and Force DSEMA Smoothed MT5 Indicator.mq5")

# Use absolute path with \\?\ prefix for long path support
dest_dir = Path("MT5/Indicators/StonehillFOREX/UntestedMT5/Volume_Volatility/Trend-Direction-DSEMA-Smoothed").resolve()
dest_file = dest_dir / "Trend_Direction_and_Force_DSEMA_Smoothed_MT5_Indicator.mq5"

# Create directory if it doesn't exist
dest_dir.mkdir(parents=True, exist_ok=True)

print(f"Source file exists: {source_file.exists()}")
print(f"Dest dir exists: {dest_dir.exists()}")
print(f"Dest parent exists: {dest_file.parent.exists()}")
print(f"Dest path length: {len(str(dest_file))}")

# Try using raw Windows path
if len(str(dest_file)) > 260:
    # Use extended-length path syntax
    dest_file_ext = "\\\\?\\" + str(dest_file.absolute())
    print(f"Using extended path syntax")
    print(f"Extended path: {dest_file_ext}")
    with open(source_file, 'rb') as src, open(dest_file_ext, 'wb') as dst:
        dst.write(src.read())
    print(f"Copied using extended path syntax")
else:
    # Copy with shortened filename
    shutil.copy2(source_file, dest_file)
    print(f"Copied: {dest_file}")

# Verify
check_path = dest_dir / "Trend_Direction_and_Force_DSEMA_Smoothed_MT5_Indicator.mq5"
print(f"File exists: {check_path.exists()}")
