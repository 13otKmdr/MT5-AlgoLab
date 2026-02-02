"""
H4 Portfolio - Live Trading Entry Point

Standalone production build for 4-strategy H4 portfolio.
Can be copied and run independently of MT5-AlgoLab project.
"""
import logging
from pathlib import Path
from lib.portfolio_runner import H4PortfolioRunner

# Setup basic logging before imports
logger = logging.getLogger(__name__)


def main():
    """Main entry point"""
    # Default to local portfolio_config.json
    portfolio_config = Path(__file__).parent / "portfolio_config.json"
    
    if not portfolio_config.exists():
        print(f"ERROR: Portfolio configuration not found: {portfolio_config}")
        print("Expected location: portfolio_config.json in same directory as main.py")
        return 1
    
    try:
        trader = H4PortfolioRunner(str(portfolio_config))
        trader.run()
    except Exception as e:
        logger.error(f"Failed to start trading: {e}", exc_info=True)
        print(f"\nERROR: {e}")
        return 1


if __name__ == "__main__":
    main()
