"""
Discovery Engine Execution Script - 10 Custom Indicators
Expanded test with comprehensive indicator suite
"""
import sys
import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))

from bridge.mt5_client import MT5Client

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class CustomIndicators:
    """Python implementations of 10 custom indicators"""
    
    # ========== EXISTING 5 INDICATORS ==========
    
    @staticmethod
    def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: int = 6) -> np.ndarray:
        """Arnaud Legoux Moving Average (ALMA)"""
        m = offset * (period - 1)
        s = period / sigma
        
        result = np.zeros_like(prices)
        weights = np.zeros(period)
        
        for i in range(period):
            weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
        
        weights /= weights.sum()
        
        for i in range(period - 1, len(prices)):
            result[i] = np.dot(prices[i - period + 1:i + 1], weights)
        
        return result
    
    @staticmethod
    def impulse_macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> np.ndarray:
        """Impulse MACD - Returns the MACD histogram"""
        ema_fast = pd.Series(prices).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(prices).ewm(span=slow, adjust=False).mean().values
        macd_line = ema_fast - ema_slow
        signal_line = pd.Series(macd_line).ewm(span=signal, adjust=False).mean().values
        histogram = macd_line - signal_line
        return histogram
    
    @staticmethod
    def qqe(prices: np.ndarray, period: int = 5) -> np.ndarray:
        """QQE (Quantitative Qualitative Estimation)"""
        delta = np.diff(prices, prepend=prices[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        avg_gain = pd.Series(gain).rolling(window=period).mean().values
        avg_loss = pd.Series(loss).rolling(window=period).mean().values
        
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        qqe = pd.Series(rsi).ewm(span=period, adjust=False).mean().values
        
        return qqe
    
    @staticmethod
    def jma(prices: np.ndarray, period: int = 14, phase: int = 0) -> np.ndarray:
        """Jurik Moving Average (JMA) - Simplified"""
        alpha = 2 / (period + 1)
        jma = np.zeros_like(prices)
        jma[0] = prices[0]
        
        for i in range(1, len(prices)):
            jma[i] = alpha * prices[i] + (1 - alpha) * jma[i - 1]
        
        return jma
    
    @staticmethod
    def aroon(high: np.ndarray, low: np.ndarray, period: int = 14) -> np.ndarray:
        """Aroon Oscillator"""
        aroon_up = np.zeros(len(high))
        aroon_down = np.zeros(len(low))
        
        for i in range(period, len(high)):
            high_window = high[i - period + 1:i + 1]
            low_window = low[i - period + 1:i + 1]
            
            periods_since_high = period - 1 - np.argmax(high_window)
            periods_since_low = period - 1 - np.argmin(low_window)
            
            aroon_up[i] = ((period - periods_since_high) / period) * 100
            aroon_down[i] = ((period - periods_since_low) / period) * 100
        
        return aroon_up - aroon_down
    
    # ========== NEW 5 INDICATORS ==========
    
    @staticmethod
    def stochastic(high: np.ndarray, low: np.ndarray, close: np.ndarray, 
                   k_period: int = 14, d_period: int = 3) -> np.ndarray:
        """Stochastic Oscillator - Returns %K"""
        stoch_k = np.zeros(len(close))
        
        for i in range(k_period - 1, len(close)):
            highest_high = np.max(high[i - k_period + 1:i + 1])
            lowest_low = np.min(low[i - k_period + 1:i + 1])
            
            if highest_high != lowest_low:
                stoch_k[i] = ((close[i] - lowest_low) / (highest_high - lowest_low)) * 100
            else:
                stoch_k[i] = 50
        
        # Smooth with SMA for %D
        stoch_d = pd.Series(stoch_k).rolling(window=d_period).mean().values
        
        return stoch_k
    
    @staticmethod
    def rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Relative Strength Index (RSI)"""
        delta = np.diff(prices, prepend=prices[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        avg_gain = pd.Series(gain).rolling(window=period).mean().values
        avg_loss = pd.Series(loss).rolling(window=period).mean().values
        
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def cci(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 20) -> np.ndarray:
        """Commodity Channel Index (CCI)"""
        typical_price = (high + low + close) / 3
        sma = pd.Series(typical_price).rolling(window=period).mean().values
        
        cci = np.zeros(len(close))
        for i in range(period - 1, len(close)):
            mean_dev = np.mean(np.abs(typical_price[i - period + 1:i + 1] - sma[i]))
            if mean_dev != 0:
                cci[i] = (typical_price[i] - sma[i]) / (0.015 * mean_dev)
        
        return cci
    
    @staticmethod
    def williams_r(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Williams %R"""
        williams = np.zeros(len(close))
        
        for i in range(period - 1, len(close)):
            highest_high = np.max(high[i - period + 1:i + 1])
            lowest_low = np.min(low[i - period + 1:i + 1])
            
            if highest_high != lowest_low:
                williams[i] = ((highest_high - close[i]) / (highest_high - lowest_low)) * -100
            else:
                williams[i] = -50
        
        return williams
    
    @staticmethod
    def trix(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """TRIX - Triple Exponential Average"""
        ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
        
        # Calculate rate of change
        trix = np.zeros(len(prices))
        for i in range(1, len(ema3)):
            if ema3[i - 1] != 0:
                trix[i] = ((ema3[i] - ema3[i - 1]) / ema3[i - 1]) * 10000
        
        return trix


def calculate_indicator(name: str, price_data: pd.DataFrame, params: list) -> np.ndarray:
    """Calculate indicator based on name and parameters"""
    close = price_data['close'].values
    high = price_data['high'].values
    low = price_data['low'].values
    
    name_upper = name.upper()
    
    # Original 5
    if name_upper == "ALMA":
        period, offset, sigma = params if len(params) >= 3 else (9, 0.85, 6)
        return CustomIndicators.alma(close, int(period), float(offset), int(sigma))
    
    elif name_upper == "IMPULSEMACD":
        fast, slow, signal = params if len(params) >= 3 else (12, 26, 9)
        return CustomIndicators.impulse_macd(close, int(fast), int(slow), int(signal))
    
    elif name_upper == "QQE":
        period = params[0] if params else 5
        return CustomIndicators.qqe(close, int(period))
    
    elif name_upper == "JMA":
        period, phase = params[:2] if len(params) >= 2 else (14, 0)
        return CustomIndicators.jma(close, int(period), int(phase))
    
    elif name_upper == "AROON":
        period = params[0] if params else 14
        return CustomIndicators.aroon(high, low, int(period))
    
    # New 5
    elif name_upper == "STOCHASTIC":
        k_period, d_period = params[:2] if len(params) >= 2 else (14, 3)
        return CustomIndicators.stochastic(high, low, close, int(k_period), int(d_period))
    
    elif name_upper == "RSI":
        period = params[0] if params else 14
        return CustomIndicators.rsi(close, int(period))
    
    elif name_upper == "CCI":
        period = params[0] if params else 20
        return CustomIndicators.cci(high, low, close, int(period))
    
    elif name_upper == "WILLIAMSR":
        period = params[0] if params else 14
        return CustomIndicators.williams_r(high, low, close, int(period))
    
    elif name_upper == "TRIX":
        period = params[0] if params else 14
        return CustomIndicators.trix(close, int(period))
    
    else:
        logger.warning(f"Unknown indicator: {name}")
        return np.zeros(len(close))


def validate_strategy(trigger_buffer, confirm_buffer, close_prices, trigger_config, confirm_config, lookforward=10):
    """Simplified strategy validation"""
    trigger_threshold = trigger_config.get("threshold", 0.0)
    confirm_threshold = confirm_config.get("threshold", 50.0)
    
    # Trigger signal
    if trigger_config.get("signal_type") == "cross_zero":
        trigger_signal = trigger_buffer > trigger_threshold
    else:
        trigger_signal = trigger_buffer > trigger_threshold
    
    # Confirmation signal
    confirm_signal = confirm_buffer > confirm_threshold
    
    # Combined signal
    valid_entries = trigger_signal & confirm_signal
    
    # Calculate wins/losses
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
    """Run discovery with 10 custom indicators"""
    logger.info("🚀 Starting Discovery Engine with 10 Custom Indicators")
    logger.info("="*70)
    
    # Define 10 indicators
    triggers = [
        {"name": "ALMA", "parameters": [9, 0.85, 6], "config": {"signal_type": "direction", "threshold": 0.0}},
        {"name": "ImpulseMACD", "parameters": [12, 26, 9], "config": {"signal_type": "cross_zero", "threshold": 0.0}},
        {"name": "TRIX", "parameters": [14], "config": {"signal_type": "cross_zero", "threshold": 0.0}},
    ]
    
    confirmations = [
        {"name": "QQE", "parameters": [5], "config": {"confirmation_type": "threshold", "threshold": 50.0}},
        {"name": "JMA", "parameters": [14, 0], "config": {"confirmation_type": "threshold", "threshold": 0.0}},
        {"name": "Aroon", "parameters": [14], "config": {"confirmation_type": "threshold", "threshold": 0.0}},
        {"name": "Stochastic", "parameters": [14, 3], "config": {"confirmation_type": "threshold", "threshold": 50.0}},
        {"name": "RSI", "parameters": [14], "config": {"confirmation_type": "threshold", "threshold": 50.0}},
        {"name": "CCI", "parameters": [20], "config": {"confirmation_type": "threshold", "threshold": 0.0}},
        {"name": "WilliamsR", "parameters": [14], "config": {"confirmation_type": "threshold", "threshold": -50.0}},
    ]
    
    total_combinations = len(triggers) * len(confirmations)
    logger.info(f"Testing {len(triggers)} triggers × {len(confirmations)} confirmations = {total_combinations} combinations")
    logger.info("="*70)
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("❌ Failed to connect to MT5")
        return
    
    logger.info("✅ Connected to MT5\n")
    
    symbol = "EURUSD"
    timeframe = "H1"
    results = []
    all_results = []  # Track all results, not just candidates
    
    try:
        logger.info(f"📊 Processing {symbol} ({timeframe})")
        
        # Get price data
        price_data = client.get_price_data(symbol, timeframe, count=1000)
        if price_data is None:
            logger.warning(f"⚠️  No price data for {symbol}")
            return
        
        logger.info(f"✅ Retrieved {len(price_data)} bars\n")
        
        combo_count = 0
        # Test each combination
        for trigger in triggers:
            logger.info(f"🔍 Trigger: {trigger['name']}")
            trigger_buffer = calculate_indicator(
                trigger['name'],
                price_data,
                trigger.get('parameters', [])
            )
            
            for confirmation in confirmations:
                combo_count += 1
                logger.info(f"  [{combo_count}/{total_combinations}] + {confirmation['name']}")
                
                confirm_buffer = calculate_indicator(
                    confirmation['name'],
                    price_data,
                    confirmation.get('parameters', [])
                )
                
                # Validate strategy
                metrics = validate_strategy(
                    trigger_buffer,
                    confirm_buffer,
                    price_data['close'].values,
                    trigger.get('config', {}),
                    confirmation.get('config', {}),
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
                    
                    logger.info(f"      Trades: {metrics['total_trades']} | Win Rate: {metrics['win_rate']:.2%} | Pips: {metrics['total_pips']:+.1f}")
                    
                    # Check if candidate (lowered thresholds)
                    if metrics['win_rate'] >= 0.45 and metrics['total_pips'] > 0:
                        logger.info(f"      ⭐ CANDIDATE!")
                        results.append(result)
            
            logger.info("")  # Blank line between triggers
    
    finally:
        client.disconnect()
    
    # Save all results
    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save all results
    all_results_path = output_dir / f"discovery_10ind_all_{timestamp}.json"
    with open(all_results_path, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    # Save candidates
    if results:
        candidates_path = output_dir / f"discovery_10ind_candidates_{timestamp}.json"
        with open(candidates_path, 'w') as f:
            json.dump(results, f, indent=2)
    
    # Print summary
    logger.info("\n" + "="*70)
    logger.info("DISCOVERY COMPLETE - 10 INDICATOR TEST")
    logger.info("="*70)
    logger.info(f"Total Combinations Tested: {len(all_results)}")
    logger.info(f"Candidates Found: {len(results)}")
    logger.info(f"📁 All results: {all_results_path}")
    if results:
        logger.info(f"📁 Candidates: {candidates_path}")
    
    if results:
        logger.info("\n" + "="*70)
        logger.info("TOP 10 BEST PERFORMERS")
        logger.info("="*70)
        
        # Sort by total pips (profitability)
        results.sort(key=lambda x: x['total_pips'], reverse=True)
        
        for i, r in enumerate(results[:10], 1):
            medal = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i}."
            logger.info(f"\n{medal} {r['trigger']} + {r['confirmation']}")
            logger.info(f"   Win Rate: {r['win_rate']:.2%} | Edge: {r['edge_score']:+.2f} | Pips: {r['total_pips']:+.1f} | Trades: {r['total_trades']}")
    else:
        logger.info("\n❌ No candidates met the criteria (45% win rate + profitable)")
        logger.info("\nTop 5 by profitability (all results):")
        all_results.sort(key=lambda x: x['total_pips'], reverse=True)
        for i, r in enumerate(all_results[:5], 1):
            logger.info(f"\n{i}. {r['trigger']} + {r['confirmation']}")
            logger.info(f"   Win Rate: {r['win_rate']:.2%} | Pips: {r['total_pips']:+.1f} | Trades: {r['total_trades']}")


if __name__ == "__main__":
    main()
