"""
Portfolio Generator
Reads Discovery Engine results and creates optimized portfolio configurations for Strategy Factory.
Supports parallel execution via --timeframe argument.
"""
import json
import logging
import argparse
from pathlib import Path
from collections import defaultdict

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PortfolioGenerator")

def main():
    parser = argparse.ArgumentParser(description='Generate Optimized Portfolios')
    parser.add_argument('--timeframe', type=str, help='Specific timeframe to process (H1, H4, D1)')
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    output_dir = project_root / "StrategyFactory" / "portfolios"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine input file(s)
    if args.timeframe:
        candidates_path = project_root / "DiscoveryEngine" / "database" / f"nnfx_candidates_{args.timeframe}.json"
        target_timeframes = [args.timeframe]
        logger.info(f"Processing single timeframe: {args.timeframe}")
    else:
        candidates_path = project_root / "DiscoveryEngine" / "database" / "nnfx_candidates.json"
        target_timeframes = None # Process all found in file
        logger.info("Processing merged candidates file")

    if not candidates_path.exists():
        logger.error(f"Candidates file not found: {candidates_path}")
        return

    # Load candidates
    try:
        with open(candidates_path, 'r') as f:
            candidates = json.load(f)
    except json.JSONDecodeError:
        logger.error(f"Error reading JSON from {candidates_path}")
        return
    
    logger.info(f"Loaded {len(candidates)} candidates from {candidates_path.name}")
    
    # Organize by Timeframe -> Symbol -> Best Score
    portfolios = defaultdict(dict)
    
    for c in candidates:
        tf = c['timeframe']
        
        # Filter if specific TF requested
        if target_timeframes and tf not in target_timeframes:
            continue
            
        sym = c['symbol']
        score = c['metrics']['robustness_score']
        
        # Keep best score
        if sym not in portfolios[tf] or score > portfolios[tf][sym]['metrics']['robustness_score']:
            portfolios[tf][sym] = c
            
    # Generate Portfolio Files
    for tf, strategies in portfolios.items():
        filename = f"Forex_Majors_{tf}.json"
        filepath = output_dir / filename
        
        portfolio_config = {
            "description": f"Optimized Forex Majors Portfolio - {tf}",
            "timeframe": tf,
            "strategies": []
        }
        
        for sym, data in strategies.items():
            strategy_config = {
                "symbol": sym,
                "strategy": {
                    "name": "DynamicNNFX",
                    "c1": data['trigger'],
                    "c2": data['confirm'],
                    "baseline": data['baseline'],
                    "volume": data['volume'],
                    "exit": data['exit'],
                    "atr_period": 14,
                    "atr_multiplier": 1.5,
                    "tp1_multiplier": 1.0
                }
            }
            portfolio_config["strategies"].append(strategy_config)
            
        with open(filepath, 'w') as f:
            json.dump(portfolio_config, f, indent=2)
            
        logger.info(f"Generated {filename} with {len(portfolio_config['strategies'])} strategies.")

if __name__ == "__main__":
    main()
