"""
Example usage of Discovery Engine
"""
from main import DiscoveryEngine
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def main():
    # Initialize engine with config
    engine = DiscoveryEngine("config/strategies.json")
    
    # Run discovery on EURUSD H1 with 1000 candles
    engine.run_discovery(
        symbol="EURUSD",      # None = current chart symbol
        timeframe="H1",        # M1, M5, M15, M30, H1, H4, D1, etc.
        data_count=1000        # Number of historical candles
    )

if __name__ == "__main__":
    main()
