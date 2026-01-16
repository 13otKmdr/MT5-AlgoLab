"""
Baseline & Volume Stage Discovery - Progressive Testing
Tests TRIX + Aroon + ATR with baseline and volume filters
"""
import sys
import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from indicators_library import IndicatorLibrary

# Setup logging
log_dir = Path(__file__).parent.parent / "output" / "logs"
log_dir.mkdir(parents=True, exist_ok=True)
log_file = log_dir / f"baseline_volume_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def calculate_indicator(name: str, price_data: pd.DataFrame, params: list) -> np.ndarray:
    """Calculate indicator based on name"""
    close = price_data['close'].values
    high = price_data['high'].values
    low = price_data['low'].values
    volume = price_data.get('tick_volume', np.ones(len(close))).values
    
    lib = IndicatorLibrary
    name_upper = name.upper()
    
    try:
        # Trend Indicators
        if name_upper == "ALMA":
            return lib.alma(close, *params) if params else lib.alma(close)
        elif name_upper == "JMA":
            return lib.jma(close, *params) if params else lib.jma(close)
        elif name_upper == "TEMA":
            return lib.tema(close, params[0] if params else 14)
        elif name_upper == "DEMA":
            return lib.dema(close, params[0] if params else 14)
        elif name_upper == "KAMA":
            return lib.kama(close, *params) if params else lib.kama(close)
        elif name_upper == "HULLMA":
            return lib.hull_ma(close, params[0] if params else 14)
        elif name_upper == "ZLEMA":
            return lib.zlema(close, params[0] if params else 14)
        elif name_upper == "T3":
            return lib.t3(close, *params) if params else lib.t3(close)
        elif name_upper == "VWMA":
            return lib.vwma(close, volume, params[0] if params else 14)
        elif name_upper == "SMMA":
            return lib.smma(close, params[0] if params else 14)
        elif name_upper == "EMA":
            return pd.Series(close).ewm(span=params[0] if params else 200, adjust=False).mean().values
        elif name_upper == "SMA":
            return pd.Series(close).rolling(window=params[0] if params else 200).mean().values
        
        # Momentum Indicators
        elif name_upper == "TRIX":
            return lib.trix(close, params[0] if params else 14)
        elif name_upper == "RSI":
            return lib.rsi(close, params[0] if params else 14)
        elif name_upper == "STOCHASTIC":
            return lib.stochastic(high, low, close, params[0] if params else 14)
        elif name_upper == "CCI":
            return lib.cci(high, low, close, params[0] if params else 20)
        elif name_upper == "ROC":
            return lib.roc(close, params[0] if params else 12)
        elif name_upper == "PPO":
            return lib.ppo(close, *params) if params else lib.ppo(close)
        
        # Oscillators
        elif name_upper == "AROON":
            return lib.aroon(high, low, params[0] if params else 14)
        elif name_upper == "ADX":
            return lib.adx(high, low, close, params[0] if params else 14)
        elif name_upper == "DMI":
            return lib.dmi(high, low, close, params[0] if params else 14)
        
        # Volatility
        elif name_upper == "ATR":
            return lib.atr(high, low, close, params[0] if params else 14)
        elif name_upper == "BBWIDTH":
            return lib.bb_width(close, *params) if params else lib.bb_width(close)
        
        # Volume
        elif name_upper == "CMF":
            return lib.cmf(high, low, close, volume, params[0] if params else 20)
        elif name_upper == "OBV":
            return lib.obv(close, volume)
        elif name_upper == "MFI":
            return lib.mfi(high, low, close, volume, params[0] if params else 14)
        elif name_upper == "KLINGEROSCILLATOR":
            return lib.klinger_oscillator(high, low, close, volume)
        
        else:
            logger.warning(f"Unknown indicator: {name}")
            return np.zeros(len(close))
    except Exception as e:
        logger.error(f"Error calculating {name}: {e}")
        return np.zeros(len(close))


def validate_strategy_with_filters(trigger_buffer, confirm_buffer, exit_buffer, 
                                     baseline_buffer, volume_buffer, close_prices,
                                     use_baseline=False, use_volume=False,
                                     atr_multiplier=2.0, max_hold_candles=20):
    """
    Strategy validation with baseline and volume filters
    """
    # Entry signals
    trigger_signal = trigger_buffer > 0
    confirm_signal = confirm_buffer > np.median(confirm_buffer[confirm_buffer != 0])
    
    # Baseline filter (price above baseline = bullish)
    if use_baseline:
        baseline_signal = close_prices > baseline_buffer
    else:
        baseline_signal = np.ones(len(close_prices), dtype=bool)
    
    # Volume filter (volume indicator above threshold)
    if use_volume:
        volume_signal = volume_buffer > np.median(volume_buffer[volume_buffer != 0])
    else:
        volume_signal = np.ones(len(close_prices), dtype=bool)
    
    # Combined entry
    valid_entries = trigger_signal & confirm_signal & baseline_signal & volume_signal
    
    wins = 0
    losses = 0
    total_pips = 0
    pips_array = []
    
    for i in range(len(valid_entries) - max_hold_candles):
        if valid_entries[i]:
            entry_price = close_prices[i]
            atr_value = exit_buffer[i]
            
            # ATR-based stop loss and take profit
            stop_loss = entry_price - (atr_multiplier * atr_value)
            take_profit = entry_price + (atr_multiplier * atr_value)
            
            # Check for exit within max_hold_candles
            exit_price = None
            for j in range(i + 1, min(i + max_hold_candles + 1, len(close_prices))):
                if close_prices[j] <= stop_loss:
                    exit_price = stop_loss
                    break
                elif close_prices[j] >= take_profit:
                    exit_price = take_profit
                    break
            
            if exit_price is None:
                exit_price = close_prices[min(i + max_hold_candles, len(close_prices) - 1)]
            
            pips = (exit_price - entry_price) * 10000
            total_pips += pips
            pips_array.append(pips)
            
            if pips > 0:
                wins += 1
            else:
                losses += 1
    
    total_trades = wins + losses
    if total_trades == 0:
        return None
    
    win_rate = wins / total_trades
    edge_score = win_rate * 2 - 1
    
    return {
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
        "edge_score": edge_score,
        "total_pips": total_pips,
        "avg_pips": total_pips / total_trades if total_trades > 0 else 0,
        "pips_array": pips_array
    }


def run_baseline_volume_test(price_data, core_strategy, test_configs):
    """Run baseline and volume tests"""
    logger.info(f"\n{'='*80}")
    logger.info(f"BASELINE & VOLUME STAGE TESTING")
    logger.info(f"Core: {core_strategy['trigger']} + {core_strategy['confirmation']} + {core_strategy['exit']}")
    logger.info(f"{'='*80}")
    
    # Calculate core indicators
    logger.info(f"Calculating core indicators...")
    trigger_buffer = calculate_indicator(core_strategy['trigger'], price_data, core_strategy['trigger_params'])
    confirm_buffer = calculate_indicator(core_strategy['confirmation'], price_data, core_strategy['confirm_params'])
    exit_buffer = calculate_indicator(core_strategy['exit'], price_data, core_strategy['exit_params'])
    
    all_results = {}
    
    for test_config in test_configs:
        test_name = test_config['name']
        logger.info(f"\n{'='*80}")
        logger.info(f"TEST: {test_name}")
        logger.info(f"{'='*80}")
        
        results = []
        
        for combo in test_config['combinations']:
            try:
                baseline_name = combo.get('baseline')
                volume_name = combo.get('volume')
                
                logger.info(f"Testing: Baseline={baseline_name or 'None'} | Volume={volume_name or 'None'}")
                
                # Calculate baseline if specified
                if baseline_name:
                    baseline_buffer = calculate_indicator(baseline_name, price_data, combo.get('baseline_params', []))
                else:
                    baseline_buffer = np.zeros(len(price_data))
                
                # Calculate volume if specified
                if volume_name:
                    volume_buffer = calculate_indicator(volume_name, price_data, combo.get('volume_params', []))
                else:
                    volume_buffer = np.zeros(len(price_data))
                
                # Validate strategy
                metrics = validate_strategy_with_filters(
                    trigger_buffer,
                    confirm_buffer,
                    exit_buffer,
                    baseline_buffer,
                    volume_buffer,
                    price_data['close'].values,
                    use_baseline=baseline_name is not None,
                    use_volume=volume_name is not None,
                    atr_multiplier=2.0,
                    max_hold_candles=20
                )
                
                if metrics and metrics['total_trades'] >= 20:
                    result = {
                        "trigger": core_strategy['trigger'],
                        "confirmation": core_strategy['confirmation'],
                        "exit": core_strategy['exit'],
                        "baseline": baseline_name or "None",
                        "volume": volume_name or "None",
                        **{k: v for k, v in metrics.items() if k != 'pips_array'}
                    }
                    results.append(result)
                    
                    logger.info(f"  ✅ Trades: {metrics['total_trades']} | WR: {metrics['win_rate']:.2%} | Pips: {metrics['total_pips']:+.1f}")
                else:
                    logger.info(f"  ⚠️  Insufficient trades: {metrics['total_trades'] if metrics else 0}")
                    
            except Exception as e:
                logger.error(f"  ❌ Error: {e}")
                continue
        
        all_results[test_name] = results
        
        # Log summary
        logger.info(f"\n{'='*80}")
        logger.info(f"SUMMARY: {test_name}")
        logger.info(f"{'='*80}")
        logger.info(f"Combinations Tested: {len(test_config['combinations'])}")
        logger.info(f"Valid Results: {len(results)}")
        
        if results:
            results.sort(key=lambda x: x['total_pips'], reverse=True)
            logger.info(f"\nTop 5 Performers:")
            for i, r in enumerate(results[:5], 1):
                logger.info(f"{i}. Baseline={r['baseline']}, Volume={r['volume']}: {r['win_rate']:.2%} WR, {r['total_pips']:+.1f} pips, {r['total_trades']} trades")
    
    return all_results


def main():
    """Main execution"""
    logger.info("="*80)
    logger.info("🚀 BASELINE & VOLUME STAGE DISCOVERY")
    logger.info("="*80)
    
    # Core strategy (validated from confirmation stage)
    core_strategy = {
        "trigger": "TRIX",
        "trigger_params": [14],
        "confirmation": "Aroon",
        "confirm_params": [14],
        "exit": "ATR",
        "exit_params": [14]
    }
    
    # Baseline indicators (trend-following)
    baseline_indicators = [
        {"name": "EMA", "params": [200]},
        {"name": "SMA", "params": [200]},
        {"name": "EMA", "params": [50]},
        {"name": "ALMA", "params": [50, 0.85, 6]},
        {"name": "JMA", "params": [50, 0]},
        {"name": "TEMA", "params": [50]},
        {"name": "DEMA", "params": [50]},
        {"name": "HullMA", "params": [50]},
        {"name": "KAMA", "params": [50, 2, 30]},
        {"name": "ZLEMA", "params": [50]},
    ]
    
    # Volume indicators
    volume_indicators = [
        {"name": "CMF", "params": [20]},
        {"name": "OBV", "params": []},
        {"name": "MFI", "params": [14]},
        {"name": "KlingerOscillator", "params": []},
        {"name": "VWMA", "params": [20]},
    ]
    
    # Progressive test configurations
    test_configs = [
        {
            "name": "Test 1: No Filters (Baseline)",
            "combinations": [
                {"baseline": None, "volume": None}
            ]
        },
        {
            "name": "Test 2: Single Baseline (EMA 200)",
            "combinations": [
                {"baseline": "EMA", "baseline_params": [200], "volume": None}
            ]
        },
        {
            "name": "Test 3: Top 5 Baselines",
            "combinations": [
                {"baseline": ind["name"], "baseline_params": ind["params"], "volume": None}
                for ind in baseline_indicators[:5]
            ]
        },
        {
            "name": "Test 4: All 10 Baselines",
            "combinations": [
                {"baseline": ind["name"], "baseline_params": ind["params"], "volume": None}
                for ind in baseline_indicators
            ]
        },
        {
            "name": "Test 5: Single Volume (CMF)",
            "combinations": [
                {"baseline": None, "volume": "CMF", "volume_params": [20]}
            ]
        },
        {
            "name": "Test 6: All 5 Volume Indicators",
            "combinations": [
                {"baseline": None, "volume": ind["name"], "volume_params": ind["params"]}
                for ind in volume_indicators
            ]
        },
        {
            "name": "Test 7: Best Baseline + Best Volume",
            "combinations": [
                {"baseline": "EMA", "baseline_params": [200], "volume": "CMF", "volume_params": [20]}
            ]
        },
        {
            "name": "Test 8: All Baseline + Volume Combinations (Top 3 each)",
            "combinations": [
                {"baseline": b["name"], "baseline_params": b["params"], 
                 "volume": v["name"], "volume_params": v["params"]}
                for b in baseline_indicators[:3]
                for v in volume_indicators[:3]
            ]
        }
    ]
    
    logger.info(f"\nCore Strategy: {core_strategy['trigger']} + {core_strategy['confirmation']} + {core_strategy['exit']}")
    logger.info(f"Baseline Indicators: {len(baseline_indicators)}")
    logger.info(f"Volume Indicators: {len(volume_indicators)}")
    logger.info(f"Total Tests: {len(test_configs)}")
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("❌ Failed to connect to MT5")
        return
    
    logger.info("✅ Connected to MT5\n")
    
    try:
        # Get price data
        symbol = "EURUSD"
        timeframe = "H1"
        logger.info(f"📊 Fetching {symbol} {timeframe} data...")
        
        price_data = client.get_price_data(symbol, timeframe, count=1000)
        if price_data is None:
            logger.error(f"❌ No price data for {symbol}")
            return
        
        logger.info(f"✅ Retrieved {len(price_data)} bars\n")
        
        # Run tests
        all_results = run_baseline_volume_test(price_data, core_strategy, test_configs)
        
        # Save results
        output_dir = Path(__file__).parent.parent / "output"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        results_file = output_dir / f"baseline_volume_{timestamp}.json"
        with open(results_file, 'w') as f:
            json.dump(all_results, f, indent=2)
        
        logger.info(f"\n{'='*80}")
        logger.info(f"✅ ALL TESTS COMPLETE")
        logger.info(f"{'='*80}")
        logger.info(f"Results saved to: {results_file}")
        logger.info(f"Log saved to: {log_file}")
        
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
