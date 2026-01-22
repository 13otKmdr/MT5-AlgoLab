"""
Portfolio Generator
Reads Discovery Engine results and creates optimized portfolio configurations for Strategy Factory.
"""
import json
import logging
from pathlib import Path
from collections import defaultdict

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PortfolioGenerator")

def main():
    project_root = Path(__file__).parent.parent
    candidates_path = project_root / "DiscoveryEngine" / "database" / "nnfx_candidates.json"
    output_dir = project_root / "StrategyFactory" / "portfolios"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if not candidates_path.exists():
        logger.error(f"Candidates file not found: {candidates_path}")
        return

    # Load candidates
    with open(candidates_path, 'r') as f:
        candidates = json.load(f)
    
    logger.info(f"Loaded {len(candidates)} candidates.")
    
    # Organize by Timeframe -> Symbol -> Best Score
    # Structure: portfolios[timeframe][symbol] = candidate
    portfolios = defaultdict(dict)
    
    for c in candidates:
        tf = c['timeframe']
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
            # Convert candidate format to DynamicStrategy config format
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
            
        # Save
        with open(filepath, 'w') as f:
            json.dump(portfolio_config, f, indent=2)
            
        logger.info(f"Generated {filename} with {len(portfolio_config['strategies'])} strategies.")

if __name__ == "__main__":
    main()
