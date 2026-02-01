import sys
sys.path.insert(0, 'examples/custom_indicators')
from MyCustomIndicator import MyCustomIndicator

# Test the indicator
indicator = MyCustomIndicator()
print(f"Indicator name: {indicator.name}")
print(f"Indicator type: {indicator.type}")
print("SUCCESS: MyCustomIndicator verified!")
