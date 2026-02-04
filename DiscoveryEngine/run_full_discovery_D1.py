"""
D1 Discovery Pipeline Runner
Runs all stages for all FTMO categories on D1 timeframe
"""
import subprocess
import sys
from pathlib import Path
from datetime import datetime

# Categories to run
CATEGORIES = [
    "spot_fx_tier1",
    "spot_fx_tier2",
    "spot_fx_tier3",
    "spot_fx_tier4",
    "indices",
    "commodities",
    "crypto"
]

TIMEFRAME = "D1"

# Stages in order
STAGES = [
    ("trigger", "main_trigger_analyzer.py", "trigger_analyzer"),
    ("confirmation", "main_confirmation_analyzer.py", "confirmation_analyzer"),
    ("baseline", "main_baseline_analyzer.py", "baseline_analyzer"),
    ("volume", "main_volume_analyzer.py", "volume_analyzer"),
]

def run_stage(stage_name, script, config_prefix, category, timeframe):
    config_file = f"{config_prefix}_{category}_{timeframe}.json"
    config_path = Path(__file__).parent / "config" / config_file

    if not config_path.exists():
        print(f"  [SKIP] Config not found: {config_file}")
        return False

    print(f"  [{stage_name.upper()}] Running {config_file}...")

    script_path = Path(__file__).parent / script
    result = subprocess.run(
        [sys.executable, str(script_path), "--config", str(config_path)],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"    [ERROR] {result.stderr[-500:] if result.stderr else 'Unknown error'}")
        return False

    # Extract result count from output
    for line in result.stdout.split('\n'):
        if 'Analysis complete' in line or 'Total results' in line:
            print(f"    {line.strip()}")

    return True

def main():
    start_time = datetime.now()
    print("=" * 60)
    print(f"FULL DISCOVERY PIPELINE - {TIMEFRAME}")
    print(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    results = {}

    for category in CATEGORIES:
        print(f"\n{'='*60}")
        print(f"CATEGORY: {category.upper()}")
        print("=" * 60)

        category_results = {}

        # Run each stage
        for stage_name, script, config_prefix in STAGES:
            success = run_stage(stage_name, script, config_prefix, category, TIMEFRAME)
            category_results[stage_name] = success

        results[category] = category_results

    # Summary
    end_time = datetime.now()
    duration = end_time - start_time

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    for category, stages in results.items():
        passed = sum(1 for v in stages.values() if v)
        total = len(stages)
        print(f"  {category}: {passed}/{total} stages completed")

    print(f"\nTotal time: {duration}")
    print("=" * 60)

if __name__ == "__main__":
    main()
