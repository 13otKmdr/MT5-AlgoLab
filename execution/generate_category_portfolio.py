"""
Generate Portfolio Config for a specific FTMO category and timeframe.
Reads from volume_analysis_{category}_{tf}.json and applies optimized exits.
"""
import json
import argparse
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("CategoryPortfolioGenerator")

def main():
    parser = argparse.ArgumentParser(description='Generate Category Portfolios')
    parser.add_argument('--category', type=str, required=True)
    parser.add_argument('--timeframe', type=str, required=True)
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    
    # Sources
    # 1. Discovery Results (with full strategy components)
    discovery_file = project_root / "DiscoveryEngine" / "database" / f"volume_analysis_{args.category}_{args.timeframe}.json"
    # 2. Optimized Exits
    report_file = project_root / "StrategyFactory" / "reports" / f"backtest_results_{args.category}_{args.timeframe}.json"
    
    if not discovery_file.exists():
        logger.error(f"Discovery results not found: {discovery_file}")
        return

    with open(discovery_file, 'r') as f:
        discovery_results = json.load(f)
        
    # Map by symbol for easy lookup
    discovery_map = {r['symbol']: r for r in discovery_results}
    
    # Load optimized exits if available
    exit_map = {}
    if report_file.exists():
        with open(report_file, 'r') as f:
            report_data = json.load(f)
            for r in report_data.get('results', []):
                exit_map[r['symbol']] = {
                    "name": r['exit'],
                    "params": r['exit_params']
                }
        logger.info(f"Loaded {len(exit_map)} optimized exits from {report_file.name}")
    else:
        logger.warning(f"No optimized exits found in {report_file.name}, using default.")

    # Generate Portfolio
    portfolio_config = {
        "description": f"Optimized {args.category.upper()} Portfolio - {args.timeframe}",
        "timeframe": args.timeframe,
        "strategies": []
    }
    
    for symbol, data in discovery_map.items():
        # Get optimized exit or fallback to original (usually null in discovery)
        exit_ind = exit_map.get(symbol, {"name": "TRIX", "params": {"period": 7}})
        
        # Build components for DynamicNNFXStrategy
        strategy_config = {
            "symbol": symbol,
            "strategy": {
                "name": "DynamicNNFX",
                "c1": {
                    "name": data['trigger']['name'],
                    "params": data['trigger']['params'],
                    "signal_type": "cross_zero"
                },
                "c2": {
                    "name": data['confirmation']['name'],
                    "params": data['confirmation']['params'],
                    "signal_type": data['confirmation'].get('config', {}).get('signal_type', 'threshold'),
                    "threshold": data['confirmation'].get('config', {}).get('threshold', 0.0)
                },
                "baseline": data['baseline'],
                "volume": {
                    "name": data['volume']['name'],
                    "params": data['volume']['params'],
                    "threshold": data['volume'].get('threshold', 0.0)
                },
                "exit": exit_ind,
                "atr_period": 14,
                "atr_multiplier": 1.5,
                "tp1_multiplier": 1.0
            }
        }
        portfolio_config["strategies"].append(strategy_config)
        
    output_dir = project_root / "StrategyFactory" / "portfolios"
    output_dir.mkdir(parents=True, exist_ok=True)
    tf_str = args.timeframe.upper()
    cat_str = args.category.lower()
    output_path = output_dir / f"{cat_str}_{tf_str}.json"
    
    with open(output_path, 'w') as f:
        json.dump(portfolio_config, f, indent=2)
        
    logger.info(f"Generated {output_path.name} with {len(portfolio_config['strategies'])} strategies.")

if __name__ == "__main__":
    main()
