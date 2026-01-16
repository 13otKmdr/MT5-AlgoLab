"""
Discovery Engine - 42 Custom Indicators Test
Comprehensive test of all indicators in the library
"""
import sys
import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, List

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from indicators_library import IndicatorLibrary

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def calculate_indicator(name: str, price_data: pd.DataFrame, params: list) -> np.ndarray:
    """Calculate indicator based on name"""
    close = price_data['close'].values
    high = price_data['high'].values
    low = price_data['low'].values
    volume = price_data.get('tick_volume', np.ones(len(close))).values
    
    lib = IndicatorLibrary
    name_upper = name.upper()
    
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


def validate_strategy(trigger_buffer, confirm_buffer, close_prices, lookforward=10):
    """Simplified strategy validation"""
    # Simple threshold-based signals
    trigger_signal = trigger_buffer > 0
    confirm_signal = confirm_buffer > np.median(confirm_buffer[confirm_buffer != 0])
    
    valid_entries = trigger_signal & confirm_signal
    
    wins = 0
    losses = 0
    total_pips = 0
    
    for i in range(len(valid_entries) - lookforward):
        if valid_entries[i]:
            entry_price = close_prices[i]
            exit_price = close_prices[min(i + lookforward, len(close_prices) - 1)]
            
            pips = (exit_price - entry_price) * 10000
            total_pips += pips
            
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
        "total_pips": total_pips
    }


def main():
    """Run discovery with 42 custom indicators"""
    logger.info("="*80)
    logger.info("🚀 DISCOVERY ENGINE - 42 CUSTOM INDICATORS")
    logger.info("="*80)
    
    # Define all 42 indicators
    # Triggers (momentum-based, trend-following)
    triggers = [
        # Trend
        {"name": "ALMA", "params": [9, 0.85, 6]},
        {"name": "JMA", "params": [14, 0]},
        {"name": "TEMA", "params": [14]},
        {"name": "DEMA", "params": [14]},
        {"name": "KAMA", "params": [10, 2, 30]},
        {"name": "HullMA", "params": [14]},
        {"name": "ZLEMA", "params": [14]},
        {"name": "T3", "params": [5, 0.7]},
        # Momentum
        {"name": "ImpulseMACD", "params": [12, 26, 9]},
        {"name": "TRIX", "params": [14]},
        {"name": "ROC", "params": [12]},
        {"name": "Momentum", "params": [10]},
        {"name": "PPO", "params": [12, 26]},
        {"name": "DMI", "params": [14]},
        {"name": "Vortex", "params": [14]},
        {"name": "FisherTransform", "params": [10]},
        {"name": "SchaffTrend", "params": [23, 50, 10]},
        {"name": "ElderRayBull", "params": [13]},
        {"name": "AwesomeOscillator", "params": []},
    ]
    
    # Confirmations (oscillators, volatility)
    confirmations = [
        # Oscillators
        {"name": "RSI", "params": [14]},
        {"name": "Stochastic", "params": [14]},
        {"name": "WilliamsR", "params": [14]},
        {"name": "CCI", "params": [20]},
        {"name": "MFI", "params": [14]},
        {"name": "QQE", "params": [5]},
        {"name": "UltimateOscillator", "params": []},
        {"name": "Aroon", "params": [14]},
        {"name": "ADX", "params": [14]},
        {"name": "CMF", "params": [20]},
        {"name": "OBV", "params": []},
        {"name": "ElderRayBear", "params": [13]},
        {"name": "KlingerOscillator", "params": []},
        # Volatility
        {"name": "ATR", "params": [14]},
        {"name": "BBWidth", "params": [20, 2.0]},
        {"name": "KeltnerWidth", "params": [20]},
        {"name": "ChaikinVolatility", "params": [10]},
        {"name": "HistoricalVolatility", "params": [20]},
        {"name": "UlcerIndex", "params": [14]},
        {"name": "MassIndex", "params": [25]},
        {"name": "DonchianWidth", "params": [20]},
        # Trend confirmation
        {"name": "VWMA", "params": [14]},
        {"name": "SMMA", "params": [14]},
    ]
    
    total_combinations = len(triggers) * len(confirmations)
    logger.info(f"Testing {len(triggers)} triggers × {len(confirmations)} confirmations = {total_combinations} combinations")
    logger.info(f"Estimated time: ~{total_combinations * 0.5:.0f} seconds")
    logger.info("="*80 + "\n")
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("❌ Failed to connect to MT5")
        return
    
    logger.info("✅ Connected to MT5\n")
    
    symbol = "EURUSD"
    timeframe = "H1"
    all_results = []
    
    try:
        logger.info(f"📊 Processing {symbol} ({timeframe})")
        
        # Get price data
        price_data = client.get_price_data(symbol, timeframe, count=1000)
        if price_data is None:
            logger.warning(f"⚠️  No price data for {symbol}")
            return
        
        logger.info(f"✅ Retrieved {len(price_data)} bars\n")
        
        combo_count = 0
        start_time = datetime.now()
        
        # Test each combination
        for t_idx, trigger in enumerate(triggers, 1):
            logger.info(f"[{t_idx}/{len(triggers)}] Trigger: {trigger['name']}")
            
            try:
                trigger_buffer = calculate_indicator(trigger['name'], price_data, trigger['params'])
            except Exception as e:
                logger.error(f"  ❌ Error calculating {trigger['name']}: {e}")
                continue
            
            for c_idx, confirmation in enumerate(confirmations, 1):
                combo_count += 1
                
                try:
                    confirm_buffer = calculate_indicator(confirmation['name'], price_data, confirmation['params'])
                    
                    # Validate strategy
                    metrics = validate_strategy(
                        trigger_buffer,
                        confirm_buffer,
                        price_data['close'].values,
                        lookforward=10
                    )
                    
                    if metrics and metrics['total_trades'] >= 20:
                        result = {
                            "symbol": symbol,
                            "timeframe": timeframe,
                            "trigger": trigger['name'],
                            "confirmation": confirmation['name'],
                            **metrics
                        }
                        all_results.append(result)
                        
                        # Log progress every 50 combinations
                        if combo_count % 50 == 0:
                            elapsed = (datetime.now() - start_time).total_seconds()
                            rate = combo_count / elapsed
                            remaining = (total_combinations - combo_count) / rate
                            logger.info(f"  Progress: {combo_count}/{total_combinations} ({combo_count/total_combinations*100:.1f}%) - ETA: {remaining:.0f}s")
                
                except Exception as e:
                    logger.error(f"  ❌ Error testing {trigger['name']} + {confirmation['name']}: {e}")
                    continue
        
        logger.info(f"\n✅ Completed all {combo_count} combinations")
        
    finally:
        client.disconnect()
    
    # Save results
    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save all results
    all_results_path = output_dir / f"discovery_42ind_all_{timestamp}.json"
    with open(all_results_path, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    # Filter candidates (profitable)
    candidates = [r for r in all_results if r['total_pips'] > 0 and r['win_rate'] >= 0.45]
    
    if candidates:
        candidates_path = output_dir / f"discovery_42ind_candidates_{timestamp}.json"
        with open(candidates_path, 'w') as f:
            json.dump(candidates, f, indent=2)
    
    # Print summary
    logger.info("\n" + "="*80)
    logger.info("DISCOVERY COMPLETE - 42 INDICATOR TEST")
    logger.info("="*80)
    logger.info(f"Total Combinations Tested: {len(all_results)}")
    logger.info(f"Candidates Found (profitable + 45% WR): {len(candidates)}")
    logger.info(f"📁 All results: {all_results_path}")
    if candidates:
        logger.info(f"📁 Candidates: {candidates_path}")
    
    if candidates:
        logger.info("\n" + "="*80)
        logger.info("TOP 20 BEST PERFORMERS (by Total Pips)")
        logger.info("="*80)
        
        # Sort by total pips
        candidates.sort(key=lambda x: x['total_pips'], reverse=True)
        
        for i, r in enumerate(candidates[:20], 1):
            medal = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i:2d}."
            logger.info(f"\n{medal} {r['trigger']:20s} + {r['confirmation']:20s}")
            logger.info(f"    WR: {r['win_rate']:.2%} | Pips: {r['total_pips']:+8.1f} | Edge: {r['edge_score']:+.3f} | Trades: {r['total_trades']}")
    
    else:
        logger.info("\n⚠️  No candidates met criteria. Showing top 10 by profitability:")
        all_results.sort(key=lambda x: x['total_pips'], reverse=True)
        for i, r in enumerate(all_results[:10], 1):
            logger.info(f"\n{i}. {r['trigger']} + {r['confirmation']}")
            logger.info(f"   WR: {r['win_rate']:.2%} | Pips: {r['total_pips']:+.1f} | Trades: {r['total_trades']}")
    
    logger.info("\n" + "="*80)


if __name__ == "__main__":
    main()
