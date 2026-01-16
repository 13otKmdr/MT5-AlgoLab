"""
Discovery Engine Execution Script - Custom Indicators
Calculates indicators in Python using numpy/pandas
"""
import sys
import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))

from bridge.mt5_client import MT5Client

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class CustomIndicators:
    """Python implementations of custom indicators"""
    
    @staticmethod
    def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: int = 6) -> np.ndarray:
        """
        Arnaud Legoux Moving Average (ALMA)
        """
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
        """
        Impulse MACD - Returns the MACD histogram (impulse)
        """
        # Calculate EMAs
        ema_fast = pd.Series(prices).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(prices).ewm(span=slow, adjust=False).mean().values
        
        # MACD line
        macd_line = ema_fast - ema_slow
        
        # Signal line
        signal_line = pd.Series(macd_line).ewm(span=signal, adjust=False).mean().values
        
        # Histogram (impulse)
        histogram = macd_line - signal_line
        
        return histogram
    
    @staticmethod
    def qqe(prices: np.ndarray, period: int = 5) -> np.ndarray:
        """
        QQE (Quantitative Qualitative Estimation)
        Simplified version - returns oscillator values
        """
        # Calculate RSI
        delta = np.diff(prices, prepend=prices[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        avg_gain = pd.Series(gain).rolling(window=period).mean().values
        avg_loss = pd.Series(loss).rolling(window=period).mean().values
        
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        
        # Smooth RSI
        qqe = pd.Series(rsi).ewm(span=period, adjust=False).mean().values
        
        return qqe
    
    @staticmethod
    def jma(prices: np.ndarray, period: int = 14, phase: int = 0) -> np.ndarray:
        """
        Jurik Moving Average (JMA)
        Simplified implementation
        """
        # Use EMA as approximation for JMA
        alpha = 2 / (period + 1)
        jma = np.zeros_like(prices)
        jma[0] = prices[0]
        
        for i in range(1, len(prices)):
            jma[i] = alpha * prices[i] + (1 - alpha) * jma[i - 1]
        
        return jma
    
    @staticmethod
    def aroon(high: np.ndarray, low: np.ndarray, period: int = 14) -> np.ndarray:
        """
        Aroon Oscillator
        Returns Aroon Up - Aroon Down
        """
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


def calculate_indicator(name: str, price_data: pd.DataFrame, params: list) -> np.ndarray:
    """Calculate indicator based on name and parameters"""
    close = price_data['close'].values
    high = price_data['high'].values
    low = price_data['low'].values
    
    name_upper = name.upper()
    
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
    
    else:
        logger.warning(f"Unknown indicator: {name}")
        return np.zeros(len(close))


def validate_strategy(trigger_buffer, confirm_buffer, close_prices, trigger_config, confirm_config, lookforward=10):
    """
    Simplified strategy validation
    Returns basic metrics
    """
    # Generate signals
    trigger_threshold = trigger_config.get("threshold", 0.0)
    confirm_threshold = confirm_config.get("threshold", 50.0)
    
    # Trigger signal (cross zero or direction)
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
            
            pips = (exit_price - entry_price) * 10000  # Assuming 4-digit pairs
            total_pips += pips
            
            if pips > 0:
                wins += 1
            else:
                losses += 1
    
    total_trades = wins + losses
    if total_trades == 0:
        return None
    
    win_rate = wins / total_trades
    edge_score = win_rate * 2 - 1  # Simplified edge
    
    return {
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
        "edge_score": edge_score,
        "total_pips": total_pips
    }


def main():
    """Run discovery with custom indicators"""
    logger.info("🚀 Starting Discovery Engine with Custom Indicators")
    
    # Load config
    config_path = Path(__file__).parent.parent / "DiscoveryEngine" / "config" / "strategies.json"
    with open(config_path) as f:
        config = json.load(f)
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("❌ Failed to connect to MT5")
        return
    
    logger.info("✅ Connected to MT5")
    
    # Get configuration
    symbols = config.get("symbols", ["EURUSD"])
    timeframe = config.get("timeframe", "H1")
    triggers = config.get("triggers", [])
    confirmations = config.get("confirmations", [])
    
    results = []
    
    try:
        for symbol in symbols:
            logger.info(f"\n📊 Processing {symbol} ({timeframe})")
            
            # Get price data
            price_data = client.get_price_data(symbol, timeframe, count=1000)
            if price_data is None:
                logger.warning(f"⚠️  No price data for {symbol}")
                continue
            
            logger.info(f"✅ Retrieved {len(price_data)} bars")
            
            # Test each combination
            for trigger in triggers:
                logger.info(f"\n🔍 Calculating {trigger['name']}...")
                trigger_buffer = calculate_indicator(
                    trigger['name'],
                    price_data,
                    trigger.get('parameters', [])
                )
                
                for confirmation in confirmations:
                    logger.info(f"  + {confirmation['name']}")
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
                        lookforward=config.get('lookforward_candles', 10)
                    )
                    
                    if metrics and metrics['total_trades'] >= config.get('min_samples', 20):
                        combo_name = f"{trigger['name']} + {confirmation['name']}"
                        
                        logger.info(f"    📈 {combo_name}")
                        logger.info(f"       Trades: {metrics['total_trades']}")
                        logger.info(f"       Win Rate: {metrics['win_rate']:.2%}")
                        logger.info(f"       Edge Score: {metrics['edge_score']:.2f}")
                        logger.info(f"       Total Pips: {metrics['total_pips']:.1f}")
                        
                        # Check if candidate
                        if metrics['win_rate'] >= config.get('min_win_rate', 0.40) and \
                           metrics['edge_score'] >= config.get('min_edge_score', 0.5):
                            logger.info(f"       ⭐ CANDIDATE!")
                            
                            results.append({
                                "symbol": symbol,
                                "timeframe": timeframe,
                                "trigger": trigger['name'],
                                "confirmation": confirmation['name'],
                                **metrics
                            })
    
    finally:
        client.disconnect()
    
    # Save results
    if results:
        output_path = Path(__file__).parent.parent / "output" / "discovery_results.json"
        output_path.parent.mkdir(exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"\n✅ Discovery complete! Found {len(results)} candidates")
        logger.info(f"📁 Results saved to: {output_path}")
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("SUMMARY - Best Indicators for Core Stage")
        logger.info("="*60)
        
        # Sort by edge score
        results.sort(key=lambda x: x['edge_score'], reverse=True)
        
        for i, r in enumerate(results[:5], 1):
            logger.info(f"\n{i}. {r['trigger']} + {r['confirmation']}")
            logger.info(f"   Win Rate: {r['win_rate']:.2%} | Edge: {r['edge_score']:.2f} | Pips: {r['total_pips']:.1f}")
    else:
        logger.info("\n❌ No candidates found")


if __name__ == "__main__":
    main()
