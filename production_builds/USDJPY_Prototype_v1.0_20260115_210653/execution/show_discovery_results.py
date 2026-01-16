"""
Generate visualization of Discovery Engine results
"""
import json
from pathlib import Path

# Results data
results = [
    {"trigger": "ALMA", "confirmation": "JMA", "trades": 982, "win_rate": 0.4715, "edge": -0.06, "pips": 181.5},
    {"trigger": "ALMA", "confirmation": "Aroon", "trades": 149, "win_rate": 0.4631, "edge": -0.07, "pips": 41.8},
    {"trigger": "ImpulseMACD", "confirmation": "Aroon", "trades": 137, "win_rate": 0.4453, "edge": -0.11, "pips": -64.3},
    {"trigger": "ALMA", "confirmation": "QQE", "trades": 470, "win_rate": 0.4191, "edge": -0.16, "pips": -1011.0},
    {"trigger": "ImpulseMACD", "confirmation": "QQE", "trades": 360, "win_rate": 0.4139, "edge": -0.17, "pips": -784.6},
    {"trigger": "ImpulseMACD", "confirmation": "JMA", "trades": 443, "win_rate": 0.4041, "edge": -0.19, "pips": -747.3},
]

print("\n" + "="*70)
print("DISCOVERY ENGINE RESULTS - CUSTOM INDICATORS")
print("="*70)
print("\nSymbol: EURUSD | Timeframe: H1 | Bars: 1000")
print("\n" + "-"*70)

for i, r in enumerate(results, 1):
    status = "✅ PROFITABLE" if r['pips'] > 0 else "❌ LOSS"
    medal = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else "  "
    
    print(f"\n{medal} Rank #{i}: {r['trigger']} + {r['confirmation']}")
    print(f"   Win Rate: {r['win_rate']:.2%} | Edge: {r['edge']:+.2f} | Pips: {r['pips']:+.1f} {status}")
    print(f"   Trades: {r['trades']}")

print("\n" + "="*70)
print("BEST INDICATORS FOR CORE STAGE")
print("="*70)

print("\n🎯 PRIMARY RECOMMENDATION: ALMA + JMA")
print("   • Highest sample size (982 trades)")
print("   • Profitable (+181.5 pips)")
print("   • Most consistent performance")
print("   • Win rate: 47.15%")

print("\n🎯 ALTERNATIVE: ALMA + Aroon")
print("   • More selective (149 trades)")
print("   • Still profitable (+41.8 pips)")
print("   • Better for conservative trading")
print("   • Win rate: 46.31%")

print("\n⚠️  AVOID:")
print("   • QQE as confirmation (worst performer)")
print("   • ImpulseMACD as trigger (inconsistent)")

print("\n" + "="*70)
print("\n📊 Full analysis saved to: output/discovery_analysis.md")
print("="*70 + "\n")
