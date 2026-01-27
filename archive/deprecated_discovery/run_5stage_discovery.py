"""
5-Stage NNFX Discovery Pipeline Orchestrator
Runs all 5 stages sequentially to build complete trading strategies

Stages:
1. Trigger Discovery - Find best entry signals
2. Confirmation Discovery - Find best confirmation filters
3. Baseline Discovery - Find best trend alignment filters
4. Volume Discovery - Find best volume confirmation
5. Exit Discovery - Find best exit indicators

Usage:
    python execution/run_5stage_discovery.py --timeframe H1
    python execution/run_5stage_discovery.py --timeframe H1 --start-stage 5  # Resume from Stage 5
"""
import subprocess
import sys
import argparse
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("5StageOrchestrator")

project_root = Path(__file__).parent.parent


def run_stage(stage_name, script_path, config_name, description):
    """Run a single discovery stage"""
    logger.info(f"\n{'='*60}")
    logger.info(f"STAGE: {stage_name}")
    logger.info(f"Description: {description}")
    logger.info(f"{'='*60}\n")

    cmd = f"python {script_path} --config {config_name}"

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=True,
            cwd=project_root,
            capture_output=True,
            text=True
        )
        logger.info(f"[OK] {stage_name} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"[FAIL] {stage_name} failed with exit code {e.returncode}")
        logger.error(f"Error output: {e.stderr}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Run 5-Stage NNFX Discovery Pipeline')
    parser.add_argument('--timeframe', type=str, required=True, help='Timeframe (H1, H4, D1)')
    parser.add_argument('--start-stage', type=int, default=1, help='Start from stage N (1-5)')
    parser.add_argument('--end-stage', type=int, default=5, help='End at stage N (1-5)')
    args = parser.parse_args()

    tf = args.timeframe

    logger.info(f"\n{'#'*60}")
    logger.info(f"5-STAGE NNFX DISCOVERY PIPELINE - {tf}")
    logger.info(f"{'#'*60}\n")

    stages = [
        {
            'number': 1,
            'name': 'Trigger Discovery',
            'script': 'DiscoveryEngine/main_trigger_analyzer.py',
            'config': f'trigger_analyzer_{tf}',
            'description': 'Find best entry signals via forward-looking analysis'
        },
        {
            'number': 2,
            'name': 'Confirmation Discovery',
            'script': 'DiscoveryEngine/main_confirmation_analyzer.py',
            'config': f'confirmation_analyzer_{tf}',
            'description': 'Find best confirmation filters for triggers'
        },
        {
            'number': 3,
            'name': 'Baseline Discovery',
            'script': 'DiscoveryEngine/main_baseline_analyzer.py',
            'config': f'baseline_analyzer_{tf}',
            'description': 'Find best trend alignment filters'
        },
        {
            'number': 4,
            'name': 'Volume Discovery',
            'script': 'DiscoveryEngine/main_volume_analyzer.py',
            'config': f'volume_analyzer_{tf}',
            'description': 'Find best volume confirmation filters'
        },
        {
            'number': 5,
            'name': 'Exit Discovery',
            'script': 'DiscoveryEngine/main_exit_analyzer.py',
            'config': f'exit_analyzer_{tf}',
            'description': 'Find best exit indicators via trade simulation'
        }
    ]

    # Run stages
    for stage in stages:
        if stage['number'] < args.start_stage:
            logger.info(f"Skipping Stage {stage['number']}: {stage['name']}")
            continue

        if stage['number'] > args.end_stage:
            logger.info(f"Stopping before Stage {stage['number']}: {stage['name']}")
            break

        success = run_stage(
            f"Stage {stage['number']}: {stage['name']}",
            stage['script'],
            stage['config'],
            stage['description']
        )

        if not success:
            logger.error(f"\n[FAIL] Pipeline failed at Stage {stage['number']}")
            sys.exit(1)

    logger.info(f"\n{'#'*60}")
    logger.info(f"[OK] 5-STAGE PIPELINE COMPLETE FOR {tf}")
    logger.info(f"{'#'*60}\n")

    # Show output files
    logger.info("Output files:")
    db_path = project_root / "DiscoveryEngine" / "database"
    stage_files = {
        1: f"trigger_analysis_{tf}.json",
        2: f"confirmation_analysis_{tf}.json",
        3: f"baseline_analysis_{tf}.json",
        4: f"volume_analysis_{tf}.json",
        5: f"nnfx_candidates_{tf}.json"
    }

    for stage in stages:
        if stage['number'] < args.start_stage or stage['number'] > args.end_stage:
            continue
        output_file = db_path / stage_files[stage['number']]
        if output_file.exists():
            logger.info(f"  Stage {stage['number']}: {output_file}")


if __name__ == "__main__":
    main()
