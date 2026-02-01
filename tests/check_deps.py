"""Check if pandas and numpy are installed"""
import sys

try:
    import pandas
    print(f"✓ pandas {pandas.__version__}")
except ImportError:
    print("✗ pandas not found")

try:
    import numpy
    print(f"✓ numpy {numpy.__version__}")
except ImportError:
    print("✗ numpy not found")

print("\nPython path:")
for p in sys.path[:5]:
    print(f"  {p}")
