"""
FTMO Discovery Engine
Tests indicator combinations against historical data for each instrument.
Finds profitable indicator combinations through systematic backtesting.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, asdict
from itertools import combinations, product
import numpy as np

try:
    import MetaTrader5 as mt5
except ImportError:
    print("❌ MetaTrader5 package not installed")
    sys.exit(1)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
OUTPUT_DIR = PROJECT_ROOT / "output" / "optimization_results"
TMP_DIR = PROJECT_ROOT / ".tmp"


@dataclass
class BacktestResult:
    """Container for backtest results."""
    symbol: str
    timeframe: str
    indicator_combo: List[str]
    parameters: Dict
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    profit_factor: float
    total_pnl: float
    max_drawdown_pct: float
    sharpe_ratio: float
    avg_trade_pnl: float
    max_consecutive_losses: int
    ftmo_compliant: bool


def load_config(filename: str) -> dict:
    """Load a configuration file."""
    with open(CONFIG_DIR / filename, "r") as f:
        return json.load(f)


def get_timeframe_constant(tf_str: str) -> int:
    """Convert timeframe string to MT5 constant."""
    mapping = {
        "M1": mt5.TIMEFRAME_M1,
        "M5": mt5.TIMEFRAME_M5,
        "M15": mt5.TIMEFRAME_M15,
        "M30": mt5.TIMEFRAME_M30,
        "H1": mt5.TIMEFRAME_H1,
        "H4": mt5.TIMEFRAME_H4,
        "D1": mt5.TIMEFRAME_D1,
    }
    return mapping.get(tf_str, mt5.TIMEFRAME_H1)


def fetch_ohlcv(symbol: str, timeframe: int, bars: int = 5000) -> Optional[np.ndarray]:
    """Fetch OHLCV data from MT5."""
    mt5.symbol_select(symbol, True)
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)
    return rates


# ============ INDICATOR CALCULATIONS ============

def calc_ema(prices: np.ndarray, period: int) -> np.ndarray:
    """Calculate Exponential Moving Average."""
    ema = np.zeros(len(prices))
    multiplier = 2 / (period + 1)
    ema[period - 1] = np.mean(prices[:period])
    for i in range(period, len(prices)):
        ema[i] = (prices[i] - ema[i - 1]) * multiplier + ema[i - 1]
    return ema


def calc_sma(prices: np.ndarray, period: int) -> np.ndarray:
    """Calculate Simple Moving Average."""
    sma = np.zeros(len(prices))
    for i in range(period - 1, len(prices)):
        sma[i] = np.mean(prices[i - period + 1:i + 1])
    return sma


def calc_rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """Calculate Relative Strength Index."""
    rsi = np.zeros(len(prices))
    deltas = np.diff(prices)
    
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)
    
    avg_gain = np.zeros(len(deltas))
    avg_loss = np.zeros(len(deltas))
    
    avg_gain[period - 1] = np.mean(gains[:period])
    avg_loss[period - 1] = np.mean(losses[:period])
    
    for i in range(period, len(deltas)):
        avg_gain[i] = (avg_gain[i - 1] * (period - 1) + gains[i]) / period
        avg_loss[i] = (avg_loss[i - 1] * (period - 1) + losses[i]) / period
    
    for i in range(period, len(rsi)):
        if avg_loss[i - 1] == 0:
            rsi[i] = 100
        else:
            rs = avg_gain[i - 1] / avg_loss[i - 1]
            rsi[i] = 100 - (100 / (1 + rs))
    
    return rsi


def calc_macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[np.ndarray, np.ndarray]:
    """Calculate MACD line and signal line."""
    ema_fast = calc_ema(prices, fast)
    ema_slow = calc_ema(prices, slow)
    macd_line = ema_fast - ema_slow
    signal_line = calc_ema(macd_line, signal)
    return macd_line, signal_line


def calc_bollinger_bands(prices: np.ndarray, period: int = 20, deviation: float = 2.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calculate Bollinger Bands."""
    middle = calc_sma(prices, period)
    std = np.zeros(len(prices))
    for i in range(period - 1, len(prices)):
        std[i] = np.std(prices[i - period + 1:i + 1])
    upper = middle + deviation * std
    lower = middle - deviation * std
    return upper, middle, lower


def calc_atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """Calculate Average True Range."""
    atr = np.zeros(len(high))
    tr = np.zeros(len(high))
    
    for i in range(1, len(high)):
        tr[i] = max(
            high[i] - low[i],
            abs(high[i] - close[i - 1]),
            abs(low[i] - close[i - 1])
        )
    
    atr[period] = np.mean(tr[1:period + 1])
    for i in range(period + 1, len(atr)):
        atr[i] = (atr[i - 1] * (period - 1) + tr[i]) / period
    
    return atr


# ============ SIGNAL GENERATION ============

def generate_signals(rates: np.ndarray, indicators: List[str], params: Dict) -> np.ndarray:
    """Generate trading signals based on indicator combination."""
    closes = np.array([r['close'] for r in rates])
    highs = np.array([r['high'] for r in rates])
    lows = np.array([r['low'] for r in rates])
    
    signals = np.zeros(len(closes))  # 1 = buy, -1 = sell, 0 = no signal
    
    # Calculate all indicators
    indicator_values = {}
    
    for ind in indicators:
        if ind == "EMA":
            fast = params.get("ema_fast", 12)
            slow = params.get("ema_slow", 50)
            indicator_values["ema_fast"] = calc_ema(closes, fast)
            indicator_values["ema_slow"] = calc_ema(closes, slow)
        
        elif ind == "RSI":
            period = params.get("rsi_period", 14)
            indicator_values["rsi"] = calc_rsi(closes, period)
        
        elif ind == "MACD":
            fast = params.get("macd_fast", 12)
            slow = params.get("macd_slow", 26)
            signal = params.get("macd_signal", 9)
            macd_line, signal_line = calc_macd(closes, fast, slow, signal)
            indicator_values["macd"] = macd_line
            indicator_values["macd_signal"] = signal_line
        
        elif ind == "Bollinger_Bands":
            period = params.get("bb_period", 20)
            dev = params.get("bb_deviation", 2.0)
            upper, middle, lower = calc_bollinger_bands(closes, period, dev)
            indicator_values["bb_upper"] = upper
            indicator_values["bb_lower"] = lower
            indicator_values["bb_middle"] = middle
        
        elif ind == "ATR":
            period = params.get("atr_period", 14)
            indicator_values["atr"] = calc_atr(highs, lows, closes, period)
    
    # Generate signals based on combination
    warmup = 100  # Skip initial bars for indicator warmup
    
    for i in range(warmup, len(closes) - 1):
        buy_signals = 0
        sell_signals = 0
        required_signals = len(indicators)
        
        # EMA crossover
        if "ema_fast" in indicator_values:
            if indicator_values["ema_fast"][i] > indicator_values["ema_slow"][i]:
                if indicator_values["ema_fast"][i - 1] <= indicator_values["ema_slow"][i - 1]:
                    buy_signals += 1
            elif indicator_values["ema_fast"][i] < indicator_values["ema_slow"][i]:
                if indicator_values["ema_fast"][i - 1] >= indicator_values["ema_slow"][i - 1]:
                    sell_signals += 1
            else:
                # Trend confirmation without crossover
                if indicator_values["ema_fast"][i] > indicator_values["ema_slow"][i]:
                    buy_signals += 0.5
                else:
                    sell_signals += 0.5
        
        # RSI
        if "rsi" in indicator_values:
            oversold = params.get("rsi_oversold", 30)
            overbought = params.get("rsi_overbought", 70)
            rsi_val = indicator_values["rsi"][i]
            
            if rsi_val < oversold:
                buy_signals += 1
            elif rsi_val > overbought:
                sell_signals += 1
        
        # MACD
        if "macd" in indicator_values:
            if indicator_values["macd"][i] > indicator_values["macd_signal"][i]:
                if indicator_values["macd"][i - 1] <= indicator_values["macd_signal"][i - 1]:
                    buy_signals += 1
            elif indicator_values["macd"][i] < indicator_values["macd_signal"][i]:
                if indicator_values["macd"][i - 1] >= indicator_values["macd_signal"][i - 1]:
                    sell_signals += 1
        
        # Bollinger Bands
        if "bb_upper" in indicator_values:
            if closes[i] < indicator_values["bb_lower"][i]:
                buy_signals += 1
            elif closes[i] > indicator_values["bb_upper"][i]:
                sell_signals += 1
        
        # Require majority signal consensus
        min_required = max(1, required_signals * 0.6)
        
        if buy_signals >= min_required and buy_signals > sell_signals:
            signals[i] = 1
        elif sell_signals >= min_required and sell_signals > buy_signals:
            signals[i] = -1
    
    return signals


# ============ BACKTESTING ENGINE ============

def backtest_strategy(
    rates: np.ndarray,
    signals: np.ndarray,
    initial_balance: float = 100000,
    risk_pct: float = 1.0,
    atr_for_sl: Optional[np.ndarray] = None
) -> Dict:
    """Run backtest on signal array."""
    closes = np.array([r['close'] for r in rates])
    
    balance = initial_balance
    peak_balance = initial_balance
    max_drawdown = 0
    
    trades = []
    position = 0  # 1 = long, -1 = short, 0 = flat
    entry_price = 0
    entry_idx = 0
    
    equity_curve = [initial_balance]
    
    for i in range(1, len(signals)):
        current_equity = balance
        
        # Check for exit
        if position != 0:
            pnl = (closes[i] - entry_price) * position
            pnl_pct = (pnl / entry_price) * 100
            
            # Exit conditions: opposite signal or >2% move
            should_exit = (
                (signals[i] != 0 and signals[i] != position) or
                abs(pnl_pct) > 2.0 or
                i - entry_idx > 48  # Max 48 bars holding
            )
            
            if should_exit:
                trade_pnl = (closes[i] - entry_price) / entry_price * position * balance * (risk_pct / 100)
                balance += trade_pnl
                trades.append({
                    "entry_idx": entry_idx,
                    "exit_idx": i,
                    "direction": "long" if position == 1 else "short",
                    "entry_price": entry_price,
                    "exit_price": closes[i],
                    "pnl": trade_pnl,
                    "pnl_pct": (trade_pnl / initial_balance) * 100
                })
                position = 0
        
        # Check for entry (only if flat)
        if position == 0 and signals[i] != 0:
            position = int(signals[i])
            entry_price = closes[i]
            entry_idx = i
        
        # Track drawdown
        current_equity = balance
        if position != 0:
            unrealized = (closes[i] - entry_price) / entry_price * position * balance * (risk_pct / 100)
            current_equity += unrealized
        
        equity_curve.append(current_equity)
        peak_balance = max(peak_balance, current_equity)
        dd = (peak_balance - current_equity) / peak_balance * 100
        max_drawdown = max(max_drawdown, dd)
    
    # Calculate metrics
    if not trades:
        return {"total_trades": 0}
    
    winning = [t for t in trades if t["pnl"] > 0]
    losing = [t for t in trades if t["pnl"] <= 0]
    
    gross_profit = sum(t["pnl"] for t in winning)
    gross_loss = abs(sum(t["pnl"] for t in losing))
    
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    win_rate = len(winning) / len(trades) * 100
    
    # Sharpe ratio (simplified)
    returns = [t["pnl_pct"] for t in trades]
    avg_return = np.mean(returns)
    std_return = np.std(returns) if len(returns) > 1 else 1
    sharpe = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0
    
    # Max consecutive losses
    max_consec_loss = 0
    current_consec = 0
    for t in trades:
        if t["pnl"] <= 0:
            current_consec += 1
            max_consec_loss = max(max_consec_loss, current_consec)
        else:
            current_consec = 0
    
    return {
        "total_trades": len(trades),
        "winning_trades": len(winning),
        "losing_trades": len(losing),
        "win_rate": round(win_rate, 2),
        "profit_factor": round(min(profit_factor, 10), 2),
        "total_pnl": round(balance - initial_balance, 2),
        "max_drawdown_pct": round(max_drawdown, 2),
        "sharpe_ratio": round(sharpe, 2),
        "avg_trade_pnl": round(np.mean([t["pnl"] for t in trades]), 2),
        "max_consecutive_losses": max_consec_loss,
        "trades": trades
    }


def check_ftmo_compliance(result: Dict, config: Dict) -> bool:
    """Check if results comply with FTMO rules."""
    ftmo = config.get("ftmo_compliance", {})
    
    if result.get("max_drawdown_pct", 100) > ftmo.get("max_total_loss_pct", 10):
        return False
    
    return True


# ============ MAIN DISCOVERY LOOP ============

def generate_indicator_combinations(indicators_config: Dict) -> List[Tuple]:
    """Generate all 2 and 3 indicator combinations."""
    all_indicators = []
    
    for category in ["trend", "momentum", "volatility"]:
        if category in indicators_config.get("indicators", {}):
            for ind in indicators_config["indicators"][category]:
                all_indicators.append(ind["name"])
    
    # Generate 2-indicator and 3-indicator combos
    combos = []
    for r in [2, 3]:
        for combo in combinations(all_indicators, r):
            combos.append(combo)
    
    return combos


def run_discovery(
    symbol: str,
    timeframe: str = "H1",
    test_mode: bool = False,
    max_combos: int = 50
) -> List[Dict]:
    """Run discovery for a single symbol."""
    
    print(f"\n🔍 Discovery: {symbol} ({timeframe})")
    print("-" * 40)
    
    # Initialize MT5
    if not mt5.initialize():
        print(f"❌ MT5 init failed: {mt5.last_error()}")
        return []
    
    # Load configs
    indicators_config = load_config("indicators.json")
    opt_config = load_config("optimization_params.json")
    
    # Fetch data
    tf_const = get_timeframe_constant(timeframe)
    rates = fetch_ohlcv(symbol, tf_const, 5000)
    
    if rates is None or len(rates) < 500:
        print(f"❌ Insufficient data for {symbol}")
        mt5.shutdown()
        return []
    
    print(f"📊 Loaded {len(rates)} bars")
    
    # Generate combinations
    combos = generate_indicator_combinations(indicators_config)
    if test_mode:
        combos = combos[:5]  # Limit for testing
    else:
        combos = combos[:max_combos]
    
    print(f"🧪 Testing {len(combos)} indicator combinations...")
    
    results = []
    
    # Default parameters (will be optimized in optimizer.py)
    default_params = {
        "ema_fast": 12,
        "ema_slow": 50,
        "rsi_period": 14,
        "rsi_oversold": 30,
        "rsi_overbought": 70,
        "macd_fast": 12,
        "macd_slow": 26,
        "macd_signal": 9,
        "bb_period": 20,
        "bb_deviation": 2.0,
        "atr_period": 14
    }
    
    for combo in combos:
        try:
            # Generate signals
            signals = generate_signals(rates, list(combo), default_params)
            
            # Backtest
            bt_result = backtest_strategy(rates, signals)
            
            if bt_result.get("total_trades", 0) < 20:
                continue  # Skip low-trade count results
            
            # Check FTMO compliance
            ftmo_compliant = check_ftmo_compliance(bt_result, opt_config.get("scoring", {}))
            
            result = {
                "symbol": symbol,
                "timeframe": timeframe,
                "indicators": list(combo),
                "parameters": default_params,
                "total_trades": bt_result["total_trades"],
                "win_rate": bt_result["win_rate"],
                "profit_factor": bt_result["profit_factor"],
                "sharpe_ratio": bt_result["sharpe_ratio"],
                "max_drawdown_pct": bt_result["max_drawdown_pct"],
                "total_pnl": bt_result["total_pnl"],
                "ftmo_compliant": ftmo_compliant
            }
            
            results.append(result)
            
            if bt_result["profit_factor"] > 1.5:
                print(f"  ✅ {combo}: PF={bt_result['profit_factor']:.2f}, WR={bt_result['win_rate']:.1f}%")
        
        except Exception as e:
            print(f"  ⚠️ {combo}: Error - {e}")
    
    # Sort by profit factor
    results.sort(key=lambda x: x["profit_factor"], reverse=True)
    
    mt5.shutdown()
    return results


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run FTMO Discovery Engine")
    parser.add_argument("--symbol", type=str, default="EURUSD", help="Symbol to analyze")
    parser.add_argument("--timeframe", type=str, default="H1", help="Timeframe (M5, M15, H1, H4, D1)")
    parser.add_argument("--test-mode", action="store_true", help="Run with limited combinations")
    parser.add_argument("--max-combos", type=int, default=50, help="Max combinations to test")
    args = parser.parse_args()
    
    results = run_discovery(
        symbol=args.symbol,
        timeframe=args.timeframe,
        test_mode=args.test_mode,
        max_combos=args.max_combos
    )
    
    if results:
        # Save results
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        output_path = OUTPUT_DIR / f"{args.symbol}_{args.timeframe}_discovery.json"
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)
        
        print(f"\n💾 Results saved: {output_path}")
        print(f"\n🏆 Top 5 Combinations:")
        for i, r in enumerate(results[:5], 1):
            print(f"  {i}. {r['indicators']} - PF: {r['profit_factor']:.2f}, Sharpe: {r['sharpe_ratio']:.2f}")
    else:
        print("\n❌ No valid results found")


if __name__ == "__main__":
    main()
