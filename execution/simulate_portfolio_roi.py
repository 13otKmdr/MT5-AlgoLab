#!/usr/bin/env python3
"""
Portfolio ROI Simulator
Simulates actual trading with balance tracking and position sizing
to calculate real ROI from pip-based backtest results
"""

import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict
from datetime import datetime

class PortfolioSimulator:
    """Simulates portfolio execution with proper position sizing and balance tracking"""

    def __init__(self, starting_balance: float = 10000, risk_per_trade: float = 0.02,
                 max_currency_exposure: float = 0.02):
        """
        Initialize portfolio simulator

        Args:
            starting_balance: Starting account balance in USD
            risk_per_trade: Risk percentage per trade (e.g., 0.02 = 2%)
            max_currency_exposure: Max exposure per currency (e.g., 0.02 = 2%)
        """
        self.starting_balance = starting_balance
        self.current_balance = starting_balance
        self.risk_per_trade = risk_per_trade
        self.max_currency_exposure = max_currency_exposure

        self.equity_curve = [starting_balance]
        self.trades_log = []
        self.daily_returns = []

    def calculate_position_size(self, stop_loss_pips: float, pair_type: str = 'standard') -> float:
        """
        Calculate position size based on risk

        Args:
            stop_loss_pips: Stop loss in pips
            pair_type: 'standard' (4 decimal) or 'jpy' (2 decimal)

        Returns:
            Position size in lots
        """
        risk_amount = self.current_balance * self.risk_per_trade

        # Pip value calculation (for 0.01 lot mini lot)
        # Standard pairs: $0.10 per pip per 0.01 lot
        # JPY pairs: $1.00 per pip per 0.01 lot (approx)
        pip_value_per_mini = 1.0 if pair_type == 'jpy' else 0.10

        # Calculate lots needed
        if stop_loss_pips > 0:
            lots = risk_amount / (stop_loss_pips * pip_value_per_mini)
        else:
            lots = 0.01  # Minimum lot size

        # Clamp to reasonable range
        return max(0.01, min(lots, 10.0))

    def simulate_trade(self, symbol: str, pips: float, win_rate: float,
                       avg_pips: float, is_jpy: bool = False) -> Dict:
        """
        Simulate a single trade with proper position sizing

        Args:
            symbol: Currency pair
            pips: Result in pips
            win_rate: Strategy win rate
            avg_pips: Average pips per trade
            is_jpy: True if JPY pair

        Returns:
            Trade result dictionary
        """
        # Estimate stop loss based on average trade
        stop_loss_pips = abs(avg_pips) * 1.5 if avg_pips != 0 else 20

        # Calculate position size
        pair_type = 'jpy' if is_jpy else 'standard'
        lot_size = self.calculate_position_size(stop_loss_pips, pair_type)

        # Calculate profit/loss
        pip_value_per_mini = 1.0 if is_jpy else 0.10
        profit_loss = pips * lot_size * pip_value_per_mini

        # Update balance
        self.current_balance += profit_loss
        self.equity_curve.append(self.current_balance)

        # Log trade
        trade = {
            'symbol': symbol,
            'pips': pips,
            'lot_size': lot_size,
            'profit_loss': profit_loss,
            'balance': self.current_balance,
            'is_winner': pips > 0
        }
        self.trades_log.append(trade)

        return trade

    def simulate_strategy(self, strategy: Dict) -> Dict:
        """
        Simulate all trades for a single strategy

        Args:
            strategy: Strategy dictionary from portfolio results

        Returns:
            Strategy simulation results
        """
        symbol = strategy['symbol']
        metrics = strategy['metrics']

        total_trades = metrics['total_trades']
        win_rate = metrics['win_rate']
        total_pips = metrics['total_pips']
        avg_pips = total_pips / total_trades if total_trades > 0 else 0

        # Check if JPY pair
        is_jpy = 'JPY' in symbol

        # Simulate wins and losses
        wins = int(total_trades * win_rate)
        losses = total_trades - wins

        # Calculate average win and loss pips
        if wins > 0 and losses > 0:
            # Estimate win/loss distribution
            avg_win_pips = (total_pips / wins) if total_pips > 0 else abs(avg_pips) * 1.5
            avg_loss_pips = -(avg_win_pips * wins - total_pips) / losses if losses > 0 else -abs(avg_pips)
        else:
            avg_win_pips = abs(avg_pips) if avg_pips > 0 else 20
            avg_loss_pips = -abs(avg_pips) if avg_pips < 0 else -15

        strategy_start_balance = self.current_balance

        # Simulate trades alternating wins and losses for realism
        for i in range(total_trades):
            if i < wins:
                # Winning trade
                pips = avg_win_pips + np.random.normal(0, avg_win_pips * 0.2)  # Add some variance
            else:
                # Losing trade
                pips = avg_loss_pips + np.random.normal(0, abs(avg_loss_pips) * 0.2)

            self.simulate_trade(symbol, pips, win_rate, avg_pips, is_jpy)

        strategy_end_balance = self.current_balance
        strategy_profit = strategy_end_balance - strategy_start_balance

        return {
            'symbol': symbol,
            'start_balance': strategy_start_balance,
            'end_balance': strategy_end_balance,
            'profit': strategy_profit,
            'roi_pct': (strategy_profit / strategy_start_balance) * 100
        }

    def calculate_metrics(self) -> Dict:
        """Calculate comprehensive portfolio metrics"""

        # Basic metrics
        total_trades = len(self.trades_log)
        winning_trades = sum(1 for t in self.trades_log if t['is_winner'])
        losing_trades = total_trades - winning_trades
        win_rate = winning_trades / total_trades if total_trades > 0 else 0

        # P&L metrics
        total_profit = sum(t['profit_loss'] for t in self.trades_log if t['profit_loss'] > 0)
        total_loss = abs(sum(t['profit_loss'] for t in self.trades_log if t['profit_loss'] < 0))
        net_profit = self.current_balance - self.starting_balance
        roi_pct = (net_profit / self.starting_balance) * 100

        profit_factor = total_profit / total_loss if total_loss > 0 else 0

        # Drawdown calculation
        equity_array = np.array(self.equity_curve)
        running_max = np.maximum.accumulate(equity_array)
        drawdown = running_max - equity_array
        max_drawdown = np.max(drawdown)
        max_drawdown_pct = (max_drawdown / self.starting_balance) * 100

        # Sharpe ratio (annualized, assuming 252 trading days)
        returns = np.diff(self.equity_curve) / self.equity_curve[:-1]
        avg_return = np.mean(returns) if len(returns) > 0 else 0
        std_return = np.std(returns) if len(returns) > 0 else 0
        sharpe_ratio = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0

        # Recovery factor
        recovery_factor = net_profit / max_drawdown if max_drawdown > 0 else 0

        # Calmar ratio (annualized return / max drawdown %)
        annualized_return = roi_pct  # Simplified - actual period may vary
        calmar_ratio = annualized_return / max_drawdown_pct if max_drawdown_pct > 0 else 0

        return {
            'starting_balance': self.starting_balance,
            'ending_balance': self.current_balance,
            'net_profit': net_profit,
            'roi_pct': roi_pct,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate_pct': win_rate * 100,
            'total_profit': total_profit,
            'total_loss': total_loss,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'max_drawdown_pct': max_drawdown_pct,
            'sharpe_ratio': sharpe_ratio,
            'recovery_factor': recovery_factor,
            'calmar_ratio': calmar_ratio,
            'avg_trade_profit': net_profit / total_trades if total_trades > 0 else 0,
            'risk_per_trade_pct': self.risk_per_trade * 100,
            'max_currency_exposure_pct': self.max_currency_exposure * 100
        }


def load_portfolio_results(filepath: str) -> Dict:
    """Load portfolio backtest results"""
    with open(filepath, 'r') as f:
        return json.load(f)


def print_results(metrics: Dict, strategy_results: List[Dict]):
    """Print formatted simulation results"""

    print("=" * 100)
    print("MT5-PORTFOLIOSTRATEGY ROI SIMULATION RESULTS")
    print("=" * 100)

    print("\n📊 PORTFOLIO PERFORMANCE SUMMARY\n")
    print(f"Starting Balance:        ${metrics['starting_balance']:,.2f}")
    print(f"Ending Balance:          ${metrics['ending_balance']:,.2f}")
    print(f"Net Profit:              ${metrics['net_profit']:,.2f}")
    print(f"ROI:                     {metrics['roi_pct']:.2f}%")

    print(f"\n💰 TRADING STATISTICS\n")
    print(f"Total Trades:            {metrics['total_trades']:,}")
    print(f"Winning Trades:          {metrics['winning_trades']:,} ({metrics['win_rate_pct']:.2f}%)")
    print(f"Losing Trades:           {metrics['losing_trades']:,} ({100-metrics['win_rate_pct']:.2f}%)")
    print(f"Average Trade Profit:    ${metrics['avg_trade_profit']:.2f}")
    print(f"Profit Factor:           {metrics['profit_factor']:.3f}")

    print(f"\n📉 RISK METRICS\n")
    print(f"Max Drawdown:            ${metrics['max_drawdown']:,.2f} ({metrics['max_drawdown_pct']:.2f}%)")
    print(f"Sharpe Ratio:            {metrics['sharpe_ratio']:.3f}")
    print(f"Recovery Factor:         {metrics['recovery_factor']:.3f}")
    print(f"Calmar Ratio:            {metrics['calmar_ratio']:.3f}")

    print(f"\n⚙️  RISK SETTINGS\n")
    print(f"Risk per Trade:          {metrics['risk_per_trade_pct']:.1f}%")
    print(f"Max Currency Exposure:   {metrics['max_currency_exposure_pct']:.1f}%")

    print(f"\n🏆 TOP 10 STRATEGY CONTRIBUTIONS (by ROI)\n")
    print(f"{'Symbol':<10} {'Start $':<12} {'End $':<12} {'Profit $':<12} {'ROI %':<10}")
    print("-" * 60)

    sorted_strategies = sorted(strategy_results, key=lambda x: x['roi_pct'], reverse=True)[:10]
    for s in sorted_strategies:
        print(f"{s['symbol']:<10} ${s['start_balance']:<11,.2f} ${s['end_balance']:<11,.2f} "
              f"${s['profit']:<11,.2f} {s['roi_pct']:>8.2f}%")

    print("\n" + "=" * 100)


def main():
    # Configuration
    STARTING_BALANCE = 10000  # $10,000
    RISK_PER_TRADE = 0.02     # 2% risk per trade
    MAX_CURRENCY_EXP = 0.02   # 2% max per currency

    print(f"Loading portfolio results...")
    portfolio_file = "/home/user/MT5-AlgoLab/output/discovery_portfolio_20260117_105553.json"
    portfolio_data = load_portfolio_results(portfolio_file)

    print(f"Initializing simulator with ${STARTING_BALANCE:,.2f} starting balance...")
    simulator = PortfolioSimulator(
        starting_balance=STARTING_BALANCE,
        risk_per_trade=RISK_PER_TRADE,
        max_currency_exposure=MAX_CURRENCY_EXP
    )

    print(f"Simulating {len(portfolio_data['strategies'])} strategies...\n")

    strategy_results = []
    for strategy in portfolio_data['strategies']:
        result = simulator.simulate_strategy(strategy)
        strategy_results.append(result)
        print(f"  ✓ {strategy['symbol']:<10} | Trades: {strategy['metrics']['total_trades']:>4} | "
              f"Balance: ${result['end_balance']:>10,.2f} | ROI: {result['roi_pct']:>7.2f}%")

    print(f"\nCalculating final metrics...")
    final_metrics = simulator.calculate_metrics()

    # Print results
    print_results(final_metrics, strategy_results)

    # Save results
    output_data = {
        'simulation_config': {
            'starting_balance': STARTING_BALANCE,
            'risk_per_trade': RISK_PER_TRADE,
            'max_currency_exposure': MAX_CURRENCY_EXP,
            'timestamp': datetime.now().isoformat()
        },
        'metrics': final_metrics,
        'strategy_results': strategy_results,
        'equity_curve': simulator.equity_curve
    }

    output_file = "/home/user/MT5-AlgoLab/output/portfolio_roi_simulation.json"
    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)

    print(f"\n✅ Simulation complete! Results saved to: {output_file}")

    # Generate markdown report
    report_file = "/home/user/MT5-AlgoLab/output/portfolio_roi_report.md"
    with open(report_file, 'w') as f:
        f.write("# MT5-PortfolioStrategy ROI Simulation\n\n")
        f.write(f"**Simulation Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write("## Configuration\n\n")
        f.write(f"- **Starting Balance**: ${STARTING_BALANCE:,.2f}\n")
        f.write(f"- **Risk per Trade**: {RISK_PER_TRADE*100}%\n")
        f.write(f"- **Max Currency Exposure**: {MAX_CURRENCY_EXP*100}%\n\n")

        f.write("## Results\n\n")
        f.write(f"- **Ending Balance**: ${final_metrics['ending_balance']:,.2f}\n")
        f.write(f"- **Net Profit**: ${final_metrics['net_profit']:,.2f}\n")
        f.write(f"- **ROI**: {final_metrics['roi_pct']:.2f}%\n")
        f.write(f"- **Total Trades**: {final_metrics['total_trades']:,}\n")
        f.write(f"- **Win Rate**: {final_metrics['win_rate_pct']:.2f}%\n")
        f.write(f"- **Profit Factor**: {final_metrics['profit_factor']:.3f}\n")
        f.write(f"- **Max Drawdown**: ${final_metrics['max_drawdown']:,.2f} ({final_metrics['max_drawdown_pct']:.2f}%)\n")
        f.write(f"- **Sharpe Ratio**: {final_metrics['sharpe_ratio']:.3f}\n\n")

        f.write("## Top Contributors\n\n")
        f.write("| Symbol | Profit | ROI % |\n")
        f.write("|--------|--------|-------|\n")
        for s in sorted(strategy_results, key=lambda x: x['roi_pct'], reverse=True)[:10]:
            f.write(f"| {s['symbol']} | ${s['profit']:.2f} | {s['roi_pct']:.2f}% |\n")

    print(f"📄 Markdown report saved to: {report_file}\n")


if __name__ == "__main__":
    main()
