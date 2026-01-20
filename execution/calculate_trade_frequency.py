import json
from pathlib import Path

def calculate_expected_trades():
    config_path = Path(r"c:\Users\jaredking\dev.win\AlgoLab\MT5-AlgoLab\production_builds\MT5-PortfolioStrategy\config\portfolio_config.json")
    
    with open(config_path, 'r') as f:
        config = json.load(f)
        
    total_trades = 0
    symbols_count = 0
    
    for strategy in config['strategies']:
        total_trades += strategy['metrics']['total_trades']
        symbols_count += 1
        
    # The backtest window used in discovery was 1000 H1 bars.
    # 1000 bars / 24 hours = 41.67 trading days
    total_days = 1000 / 24
    
    avg_trades_per_day = total_trades / total_days
    avg_trades_per_pair_per_day = avg_trades_per_day / symbols_count
    
    print(f"Total Symbols: {symbols_count}")
    print(f"Total Trades: {total_trades}")
    print(f"Backtest Duration: {total_days:.2f} trading days (1000 H1 bars)")
    print(f"Average Trades per Day: {avg_trades_per_day:.2f}")
    print(f"Average Trades per Pair per Day: {avg_trades_per_pair_per_day:.2f}")

if __name__ == "__main__":
    calculate_expected_trades()
