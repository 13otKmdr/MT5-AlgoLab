"""
Confirmation Stage Discovery - Progressive Testing
Tests TRIX (trigger) + ATR (exit) with 1, 5, 15, and 40 confirmation indicators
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
log_file = log_dir / f"confirmation_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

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
        
        # Momentum Indicators
        elif name_upper == "IMPULSEMACD":
            return lib.impulse_macd(close, *params) if params else lib.impulse_macd(close)
        elif name_upper == "TRIX":
            return lib.trix(close, params[0] if params else 14)
        elif name_upper == "RSI":
            return lib.rsi(close, params[0] if params else 14)
        elif name_upper == "STOCHASTIC":
            return lib.stochastic(high, low, close, params[0] if params else 14)
        elif name_upper == "WILLIAMSR":
            return lib.williams_r(high, low, close, params[0] if params else 14)
        elif name_upper == "CCI":
            return lib.cci(high, low, close, params[0] if params else 20)
        elif name_upper == "MFI":
            return lib.mfi(high, low, close, volume, params[0] if params else 14)
        elif name_upper == "ROC":
            return lib.roc(close, params[0] if params else 12)
        elif name_upper == "MOMENTUM":
            return lib.momentum(close, params[0] if params else 10)
        elif name_upper == "QQE":
            return lib.qqe(close, params[0] if params else 5)
        elif name_upper == "PPO":
            return lib.ppo(close, *params) if params else lib.ppo(close)
        elif name_upper == "ULTIMATEOSCILLATOR":
            return lib.ultimate_oscillator(high, low, close)
        
        # Volatility Indicators
        elif name_upper == "ATR":
            return lib.atr(high, low, close, params[0] if params else 14)
        elif name_upper == "BBWIDTH":
            return lib.bb_width(close, *params) if params else lib.bb_width(close)
        elif name_upper == "KELTNERWIDTH":
            return lib.keltner_width(high, low, close, params[0] if params else 20)
        elif name_upper == "CHAIKINVOLATILITY":
            return lib.chaikin_volatility(high, low, params[0] if params else 10)
        elif name_upper == "HISTORICALVOLATILITY":
            return lib.historical_volatility(close, params[0] if params else 20)
        elif name_upper == "ULCERINDEX":
            return lib.ulcer_index(close, params[0] if params else 14)
        elif name_upper == "MASSINDEX":
            return lib.mass_index(high, low, params[0] if params else 25)
        elif name_upper == "DONCHIANWIDTH":
            return lib.donchian_width(high, low, params[0] if params else 20)
        
        # Oscillators & Others
        elif name_upper == "AROON":
            return lib.aroon(high, low, params[0] if params else 14)
        elif name_upper == "ADX":
            return lib.adx(high, low, close, params[0] if params else 14)
        elif name_upper == "DMI":
            return lib.dmi(high, low, close, params[0] if params else 14)
        elif name_upper == "VORTEX":
            return lib.vortex(high, low, close, params[0] if params else 14)
        elif name_upper == "CMF":
            return lib.cmf(high, low, close, volume, params[0] if params else 20)
        elif name_upper == "OBV":
            return lib.obv(close, volume)
        elif name_upper == "FISHERTRANSFORM":
            return lib.fisher_transform(high, low, params[0] if params else 10)
        elif name_upper == "SCHAFFTREND":
            return lib.schaff_trend(close, *params) if params else lib.schaff_trend(close)
        elif name_upper == "ELDERRAYBULL":
            return lib.elder_ray_bull(high, close, params[0] if params else 13)
        elif name_upper == "ELDERRAYBEAR":
            return lib.elder_ray_bear(low, close, params[0] if params else 13)
        elif name_upper == "AWESOMEOSCILLATOR":
            return lib.awesome_oscillator(high, low)
        elif name_upper == "KLINGEROSCILLATOR":
            return lib.klinger_oscillator(high, low, close, volume)
        else:
            logger.warning(f"Unknown indicator: {name}")
            return np.zeros(len(close))
    except Exception as e:
        logger.error(f"Error calculating {name}: {e}")
        return np.zeros(len(close))


def validate_strategy_with_exit(trigger_buffer, confirm_buffer, exit_buffer, close_prices, 
                                  atr_multiplier=2.0, max_hold_candles=20):
    """
    Strategy validation with ATR-based exit
    """
    # Entry signals
    trigger_signal = trigger_buffer > 0
    confirm_signal = confirm_buffer > np.median(confirm_buffer[confirm_buffer != 0])
    valid_entries = trigger_signal & confirm_signal
    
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
                # Check if stop loss or take profit hit
                if close_prices[j] <= stop_loss:
                    exit_price = stop_loss
                    break
                elif close_prices[j] >= take_profit:
                    exit_price = take_profit
                    break
            
            # If no exit triggered, use last price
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


def run_confirmation_test(price_data, trigger_name, trigger_params, exit_name, exit_params, 
                          confirmations, test_name):
    """Run confirmation test with specified indicators"""
    logger.info(f"\n{'='*80}")
    logger.info(f"CONFIRMATION TEST: {test_name}")
    logger.info(f"Trigger: {trigger_name} | Exit: {exit_name} | Confirmations: {len(confirmations)}")
    logger.info(f"{'='*80}")
    
    # Calculate trigger
    logger.info(f"Calculating trigger: {trigger_name}")
    trigger_buffer = calculate_indicator(trigger_name, price_data, trigger_params)
    
    # Calculate exit indicator
    logger.info(f"Calculating exit: {exit_name}")
    exit_buffer = calculate_indicator(exit_name, price_data, exit_params)
    
    results = []
    
    for idx, confirmation in enumerate(confirmations, 1):
        try:
            logger.info(f"[{idx}/{len(confirmations)}] Testing: {confirmation['name']}")
            
            confirm_buffer = calculate_indicator(confirmation['name'], price_data, confirmation['params'])
            
            metrics = validate_strategy_with_exit(
                trigger_buffer,
                confirm_buffer,
                exit_buffer,
                price_data['close'].values,
                atr_multiplier=2.0,
                max_hold_candles=20
            )
            
            if metrics and metrics['total_trades'] >= 20:
                result = {
                    "trigger": trigger_name,
                    "confirmation": confirmation['name'],
                    "exit": exit_name,
                    **metrics
                }
                results.append(result)
                
                logger.info(f"  ✅ Trades: {metrics['total_trades']} | WR: {metrics['win_rate']:.2%} | Pips: {metrics['total_pips']:+.1f}")
            else:
                logger.info(f"  ⚠️  Insufficient trades: {metrics['total_trades'] if metrics else 0}")
                
        except Exception as e:
            logger.error(f"  ❌ Error testing {confirmation['name']}: {e}")
            continue
    
    return results


def main():
    """Main execution"""
    logger.info("="*80)
    logger.info("🚀 CONFIRMATION STAGE DISCOVERY - PROGRESSIVE TESTING")
    logger.info("="*80)
    
    # Best trigger from previous test
    trigger = {"name": "TRIX", "params": [14]}
    
    # Exit indicator (ATR for dynamic stops)
    exit_indicator = {"name": "ATR", "params": [14]}
    
    # All 40 remaining confirmation indicators (excluding TRIX and ATR)
    all_confirmations = [
        # Trend (9 - excluding TRIX)
        {"name": "ALMA", "params": [9, 0.85, 6]},
        {"name": "JMA", "params": [14, 0]},
        {"name": "TEMA", "params": [14]},
        {"name": "DEMA", "params": [14]},
        {"name": "KAMA", "params": [10, 2, 30]},
        {"name": "HullMA", "params": [14]},
        {"name": "ZLEMA", "params": [14]},
        {"name": "T3", "params": [5, 0.7]},
        {"name": "VWMA", "params": [14]},
        {"name": "SMMA", "params": [14]},
        
        # Momentum (11 - excluding TRIX)
        {"name": "ImpulseMACD", "params": [12, 26, 9]},
        {"name": "RSI", "params": [14]},
        {"name": "Stochastic", "params": [14]},
        {"name": "WilliamsR", "params": [14]},
        {"name": "CCI", "params": [20]},
        {"name": "MFI", "params": [14]},
        {"name": "ROC", "params": [12]},
        {"name": "Momentum", "params": [10]},
        {"name": "QQE", "params": [5]},
        {"name": "PPO", "params": [12, 26]},
        {"name": "UltimateOscillator", "params": []},
        
        # Volatility (7 - excluding ATR)
        {"name": "BBWidth", "params": [20, 2.0]},
        {"name": "KeltnerWidth", "params": [20]},
        {"name": "ChaikinVolatility", "params": [10]},
        {"name": "HistoricalVolatility", "params": [20]},
        {"name": "UlcerIndex", "params": [14]},
        {"name": "MassIndex", "params": [25]},
        {"name": "DonchianWidth", "params": [20]},
        
        # Oscillators (12)
        {"name": "Aroon", "params": [14]},
        {"name": "ADX", "params": [14]},
        {"name": "DMI", "params": [14]},
        {"name": "Vortex", "params": [14]},
        {"name": "CMF", "params": [20]},
        {"name": "OBV", "params": []},
        {"name": "FisherTransform", "params": [10]},
        {"name": "SchaffTrend", "params": [23, 50, 10]},
        {"name": "ElderRayBull", "params": [13]},
        {"name": "ElderRayBear", "params": [13]},
        {"name": "AwesomeOscillator", "params": []},
        {"name": "KlingerOscillator", "params": []},
    ]
    
    logger.info(f"\nTrigger: {trigger['name']}")
    logger.info(f"Exit: {exit_indicator['name']}")
    logger.info(f"Total Confirmations Available: {len(all_confirmations)}")
    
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
        
        # Progressive testing: 1, 5, 15, 40
        test_configs = [
            {"name": "Test 1: Single Confirmation (Aroon)", "confirmations": all_confirmations[28:29]},  # Aroon
            {"name": "Test 2: Top 5 Confirmations", "confirmations": all_confirmations[28:33]},  # Aroon, ADX, DMI, Vortex, CMF
            {"name": "Test 3: Top 15 Confirmations", "confirmations": all_confirmations[:15]},
            {"name": "Test 4: All 40 Confirmations", "confirmations": all_confirmations},
        ]
        
        all_test_results = {}
        
        for config in test_configs:
            results = run_confirmation_test(
                price_data,
                trigger['name'],
                trigger['params'],
                exit_indicator['name'],
                exit_indicator['params'],
                config['confirmations'],
                config['name']
            )
            
            all_test_results[config['name']] = results
            
            # Log summary
            logger.info(f"\n{'='*80}")
            logger.info(f"SUMMARY: {config['name']}")
            logger.info(f"{'='*80}")
            logger.info(f"Combinations Tested: {len(config['confirmations'])}")
            logger.info(f"Profitable (>0 pips): {len([r for r in results if r['total_pips'] > 0])}")
            
            if results:
                # Sort by pips
                results.sort(key=lambda x: x['total_pips'], reverse=True)
                logger.info(f"\nTop 5 Performers:")
                for i, r in enumerate(results[:5], 1):
                    logger.info(f"{i}. {r['confirmation']}: {r['win_rate']:.2%} WR, {r['total_pips']:+.1f} pips, {r['total_trades']} trades")
        
        # Save all results
        output_dir = Path(__file__).parent.parent / "output"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        results_file = output_dir / f"confirmation_progressive_{timestamp}.json"
        with open(results_file, 'w') as f:
            # Convert to serializable format
            serializable_results = {}
            for test_name, results in all_test_results.items():
                serializable_results[test_name] = [
                    {k: v for k, v in r.items() if k != 'pips_array'} for r in results
                ]
            json.dump(serializable_results, f, indent=2)
        
        logger.info(f"\n{'='*80}")
        logger.info(f"✅ ALL TESTS COMPLETE")
        logger.info(f"{'='*80}")
        logger.info(f"Results saved to: {results_file}")
        logger.info(f"Log saved to: {log_file}")
        
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
