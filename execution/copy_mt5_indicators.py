#!/usr/bin/env python
"""
MT5 Indicator File Copy Script

Copies all .mq5 indicator files from the MT5-Indicator-Lib repository
to the MT5-AlgoLab project with deduplication logic.

Usage:
    python execution/copy_mt5_indicators.py
"""
import shutil
import logging
from pathlib import Path
from typing import Dict, List
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IndicatorCopyStats:
    """Track file copy statistics."""

    def __init__(self):
        self.copied: List[Path] = []
        self.skipped: List[Path] = []
        self.failed: List[tuple[Path, str]] = []
        self.directories_created: List[Path] = []

    def summary(self) -> Dict:
        """Generate summary statistics."""
        return {
            'copied': len(self.copied),
            'skipped': len(self.skipped),
            'failed': len(self.failed),
            'directories_created': len(self.directories_created),
            'total_processed': len(self.copied) + len(self.skipped) + len(self.failed)
        }


def copy_indicator_files(
    source_dir: Path,
    dest_dir: Path,
    stats: IndicatorCopyStats
) -> None:
    """
    Copy indicator files from source to destination with deduplication.

    Args:
        source_dir: Source directory containing .mq5 files
        dest_dir: Destination directory for .mq5 files
        stats: Statistics tracker for copy operations
    """
    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory not found: {source_dir}")

    # Ensure destination base directory exists
    if not dest_dir.exists():
        logger.info(f"Creating destination directory: {dest_dir}")
        dest_dir.mkdir(parents=True, exist_ok=True)
        stats.directories_created.append(dest_dir)

    # Find all .mq5 files recursively
    source_files = list(source_dir.rglob("*.mq5"))
    logger.info(f"Found {len(source_files)} .mq5 files in source directory")

    for source_file in source_files:
        try:
            # Calculate relative path from source directory
            relative_path = source_file.relative_to(source_dir)
            dest_file = dest_dir / relative_path

            # Check if file already exists (deduplication)
            if dest_file.exists():
                logger.debug(f"Skipping existing file: {relative_path}")
                stats.skipped.append(relative_path)
                continue

            # Create parent directories if needed
            dest_parent = dest_file.parent
            if not dest_parent.exists():
                dest_parent.mkdir(parents=True, exist_ok=True)
                if dest_parent not in stats.directories_created:
                    stats.directories_created.append(dest_parent)

            # Copy file preserving metadata
            shutil.copy2(source_file, dest_file)
            logger.info(f"Copied: {relative_path}")
            stats.copied.append(relative_path)

        except Exception as e:
            error_msg = f"{type(e).__name__}: {e}"
            logger.error(f"Failed to copy {source_file}: {error_msg}")
            stats.failed.append((source_file, error_msg))


def write_copy_log(stats: IndicatorCopyStats, log_file: Path) -> None:
    """
    Write detailed copy log to file.

    Args:
        stats: Copy operation statistics
        log_file: Path to log file
    """
    log_file.parent.mkdir(parents=True, exist_ok=True)

    with open(log_file, 'w') as f:
        f.write("MT5 Indicator File Copy Log\n")
        f.write("=" * 50 + "\n\n")

        # Summary
        summary = stats.summary()
        f.write("SUMMARY\n")
        f.write("-" * 50 + "\n")
        f.write(f"Total files processed: {summary['total_processed']}\n")
        f.write(f"Files copied: {summary['copied']}\n")
        f.write(f"Files skipped (duplicates): {summary['skipped']}\n")
        f.write(f"Files failed: {summary['failed']}\n")
        f.write(f"Directories created: {summary['directories_created']}\n\n")

        # Copied files
        if stats.copied:
            f.write("COPIED FILES\n")
            f.write("-" * 50 + "\n")
            for file_path in sorted(stats.copied):
                f.write(f"  + {file_path}\n")
            f.write("\n")

        # Skipped files
        if stats.skipped:
            f.write("SKIPPED FILES (Already Exist)\n")
            f.write("-" * 50 + "\n")
            for file_path in sorted(stats.skipped):
                f.write(f"  = {file_path}\n")
            f.write("\n")

        # Failed files
        if stats.failed:
            f.write("FAILED FILES\n")
            f.write("-" * 50 + "\n")
            for file_path, error in stats.failed:
                f.write(f"  ! {file_path}: {error}\n")
            f.write("\n")

    logger.info(f"Copy log written to: {log_file}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Copy MT5 indicator files from source to destination"
    )
    parser.add_argument(
        '--source',
        type=Path,
        default=Path(r"C:\Users\Administrator\Documents\MT5-Indicator-Lib\Indicators"),
        help='Source directory containing .mq5 files'
    )
    parser.add_argument(
        '--destination',
        type=Path,
        default=Path("MT5/Indicators"),
        help='Destination directory for .mq5 files'
    )
    parser.add_argument(
        '--log-file',
        type=Path,
        default=Path(".tmp/indicator_copy_log.txt"),
        help='Path to copy log file'
    )

    args = parser.parse_args()

    logger.info("Starting MT5 indicator file copy operation")
    logger.info(f"Source: {args.source}")
    logger.info(f"Destination: {args.destination}")

    # Initialize statistics tracker
    stats = IndicatorCopyStats()

    try:
        # Perform copy operation
        copy_indicator_files(args.source, args.destination, stats)

        # Write log file
        write_copy_log(stats, args.log_file)

        # Print summary
        summary = stats.summary()
        logger.info("=" * 50)
        logger.info("COPY OPERATION SUMMARY")
        logger.info("=" * 50)
        logger.info(f"Total files processed: {summary['total_processed']}")
        logger.info(f"Files copied: {summary['copied']}")
        logger.info(f"Files skipped (duplicates): {summary['skipped']}")
        logger.info(f"Files failed: {summary['failed']}")
        logger.info(f"Directories created: {summary['directories_created']}")

        if stats.failed:
            logger.warning(f"⚠️  {summary['failed']} files failed to copy")
            return 1

        logger.info("✅ Copy operation completed successfully")
        return 0

    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
