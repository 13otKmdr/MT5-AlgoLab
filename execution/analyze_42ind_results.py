"""
Analyze 42 Indicator Discovery Results
"""
import json
from pathlib import Path
import glob

# Find the latest results file
output_dir = Path("output")
files = list(output_dir.glob("discovery_42ind_candidates_*.json"))
if not files:
    print("No results found!")
    exit(1)

latest_file = max(files, key=lambda p: p.stat().st_mtime)
print(f"Analyzing: {latest_file.name}\n")

with open(latest_file) as f:
    candidates = json.load(f)

print("="*90)
print(f"42 INDICATOR DISCOVERY - {len(candidates)} CANDIDATES FOUND")
print("="*90)

# Sort by total pips
candidates.sort(key=lambda x: x['total_pips'], reverse=True)

print("\n🏆 TOP 20 BEST PERFORMERS (by Total Pips)\n")
print(f"{'Rank':<6} {'Trigger':<20} {'Confirmation':<20} {'Win Rate':>10} {'Pips':>10} {'Trades':>8}")
print("-"*90)

for i, r in enumerate(candidates[:20], 1):
    medal = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i:2d}."
    print(f"{medal:<6} {r['trigger']:<20} {r['confirmation']:<20} {r['win_rate']:>9.2%} {r['total_pips']:>+10.1f} {r['total_trades']:>8}")

# Analyze by trigger
print("\n" + "="*90)
print("TRIGGER PERFORMANCE ANALYSIS")
print("="*90)

trigger_stats = {}
for r in candidates:
    trigger = r['trigger']
    if trigger not in trigger_stats:
        trigger_stats[trigger] = {'count': 0, 'total_pips': 0, 'avg_wr': 0}
    trigger_stats[trigger]['count'] += 1
    trigger_stats[trigger]['total_pips'] += r['total_pips']
    trigger_stats[trigger]['avg_wr'] += r['win_rate']

for trigger in trigger_stats:
    trigger_stats[trigger]['avg_wr'] /= trigger_stats[trigger]['count']

# Sort by total pips
sorted_triggers = sorted(trigger_stats.items(), key=lambda x: x[1]['total_pips'], reverse=True)

print(f"\n{'Trigger':<20} {'Profitable Combos':>18} {'Total Pips':>12} {'Avg Win Rate':>14}")
print("-"*90)

for trigger, stats in sorted_triggers[:15]:
    print(f"{trigger:<20} {stats['count']:>18} {stats['total_pips']:>+12.1f} {stats['avg_wr']:>13.2%}")

# Analyze by confirmation
print("\n" + "="*90)
print("CONFIRMATION PERFORMANCE ANALYSIS")
print("="*90)

confirm_stats = {}
for r in candidates:
    confirm = r['confirmation']
    if confirm not in confirm_stats:
        confirm_stats[confirm] = {'count': 0, 'total_pips': 0, 'avg_wr': 0}
    confirm_stats[confirm]['count'] += 1
    confirm_stats[confirm]['total_pips'] += r['total_pips']
    confirm_stats[confirm]['avg_wr'] += r['win_rate']

for confirm in confirm_stats:
    confirm_stats[confirm]['avg_wr'] /= confirm_stats[confirm]['count']

# Sort by total pips
sorted_confirms = sorted(confirm_stats.items(), key=lambda x: x[1]['total_pips'], reverse=True)

print(f"\n{'Confirmation':<20} {'Profitable Combos':>18} {'Total Pips':>12} {'Avg Win Rate':>14}")
print("-"*90)

for confirm, stats in sorted_confirms[:15]:
    print(f"{confirm:<20} {stats['count']:>18} {stats['total_pips']:>+12.1f} {stats['avg_wr']:>13.2%}")

# Key insights
print("\n" + "="*90)
print("🎯 KEY INSIGHTS")
print("="*90)

best_combo = candidates[0]
print(f"\n1. BEST COMBINATION: {best_combo['trigger']} + {best_combo['confirmation']}")
print(f"   Win Rate: {best_combo['win_rate']:.2%} | Pips: {best_combo['total_pips']:+.1f} | Trades: {best_combo['total_trades']}")

best_trigger = sorted_triggers[0]
print(f"\n2. BEST TRIGGER: {best_trigger[0]}")
print(f"   {best_trigger[1]['count']} profitable combinations | {best_trigger[1]['total_pips']:+.1f} total pips")

best_confirm = sorted_confirms[0]
print(f"\n3. BEST CONFIRMATION: {best_confirm[0]}")
print(f"   {best_confirm[1]['count']} profitable combinations | {best_confirm[1]['total_pips']:+.1f} total pips")

# Win rate analysis
high_wr = [r for r in candidates if r['win_rate'] >= 0.50]
print(f"\n4. COMBINATIONS WITH ≥50% WIN RATE: {len(high_wr)}")
if high_wr:
    high_wr.sort(key=lambda x: x['total_pips'], reverse=True)
    for i, r in enumerate(high_wr[:5], 1):
        print(f"   {i}. {r['trigger']} + {r['confirmation']}: {r['win_rate']:.2%} WR, {r['total_pips']:+.1f} pips")

print("\n" + "="*90)
