"""
Health Check Script for Discovery Engine
Verifies ZMQ connectivity and MT5 data flow.
"""
import sys
import argparse
import time
import logging
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from bridge.zmq_client import ZMQClient

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def check_connectivity(host, port, timeout):
    logger.info(f"Checking connectivity to {host}:{port}...")
    start_time = time.time()
    
    with ZMQClient(host=host, port=port, timeout=timeout) as client:
        if client.heartbeat():
            elapsed = (time.time() - start_time) * 1000
            print(f"ZMQ HEARTBEAT: OK")
            print(f"MT5 RESPONSE TIME: {elapsed:.2f}ms")
            return True
        else:
            print("ZMQ HEARTBEAT: FAILED")
            return False

def check_data_flow(host, port, timeout):
    logger.info("Checking data flow (requesting dummy indicator)...")
    with ZMQClient(host=host, port=port, timeout=timeout) as client:
        # Request a common indicator buffer (e.g., Close price via dummy GET_PRICE)
        prices = client.get_price_buffer(symbol=None, timeframe="H1", count=10)
        if prices and len(prices) > 0:
            print(f"DATA FLOW: OK ({len(prices)} bars received)")
            return True
        else:
            print("DATA FLOW: FAILED")
            return False

def main():
    parser = argparse.ArgumentParser(description="Discovery Engine Health Check")
    parser.add_argument("--mode", choices=["connectivity", "data", "all"], default="all")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=5555)
    parser.add_argument("--timeout", type=int, default=5000)
    
    args = parser.parse_args()
    
    success = True
    if args.mode in ["connectivity", "all"]:
        if not check_connectivity(args.host, args.port, args.timeout):
            success = False
            
    if success and args.mode in ["data", "all"]:
        if not check_data_flow(args.host, args.port, args.timeout):
            success = False
            
    if not success:
        sys.exit(1)
    
    print("\nSYSTEM HEALTH: OK")

if __name__ == "__main__":
    main()
