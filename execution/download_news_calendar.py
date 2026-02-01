#!/usr/bin/env python3
"""
Download economic calendar data for news event filtering

Supports downloading economic calendar data from free sources or loading from CSV files.
This data is used by news filter to avoid trading during high-impact events.

Usage:
    # Show download instructions for manual download
    python execution/download_news_calendar.py --source instructions

    # Download from API (future feature, requires API integration)
    python execution/download_news_calendar.py --source api --api-source economic --start-date 2020-01-01 --end-date 2024-12-31

    # Validate existing calendar file
    python execution/download_news_calendar.py --source csv --input data/news/my_calendar.csv --output data/news/economic_calendar.csv

    # Download with custom output location
    python execution/download_news_calendar.py --source instructions --output custom/path/economic_calendar.csv
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# Add project root to path
from pathlib import Path as PathLib
PROJECT_ROOT = PathLib(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def show_download_instructions(output_path: Path):
    """Display instructions for downloading economic calendar data"""
    try:
        from DiscoveryEngine.bridge.news_calendar_loader import download_calendar_instructions
        download_calendar_instructions()
    except ImportError:
        # If we can't import, show basic instructions
        print("""
╔══════════════════════════════════════════════════════════════════╗
║           ECONOMIC CALENDAR DATA DOWNLOAD                        ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  Option 1: ForexFactory (Free)                                   ║
║  1. Go to: https://www.forexfactory.com/calendar.php            ║
║  2. Use browser extension or script to export calendar           ║
║  3. Save as: data/news/economic_calendar.csv                     ║
║                                                                  ║
║  Option 2: Investing.com (Free)                                  ║
║  1. Go to: https://www.investing.com/economic-calendar/          ║
║  2. Export or scrape data for desired date range                 ║
║  3. Save as: data/news/economic_calendar.csv                     ║
║                                                                  ║
║  CSV Format Requirements:                                         ║
║  Columns: time, event, currency, impact, actual, forecast, prev  ║
║  Time format: YYYY-MM-DD HH:MM:SS                                ║
║  Impact: High, Medium, Low                                       ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
        """)

    logger.info(f"\nTarget output location: {output_path}")
    logger.info("\nAfter downloading the CSV file, place it at the location above.")
    logger.info("The script will validate and format the file automatically.")


def validate_and_save_csv(input_path: Path, output_path: Path) -> bool:
    """
    Validate and save a CSV calendar file

    Args:
        input_path: Path to input CSV file
        output_path: Path to save validated CSV file

    Returns:
        True if validation successful, False otherwise
    """
    try:
        from DiscoveryEngine.bridge.news_calendar_loader import NewsCalendarLoader
    except ImportError as e:
        logger.error(f"Failed to import NewsCalendarLoader: {e}")
        logger.error("Please ensure required dependencies are installed: pip install pandas")
        return False

    logger.info(f"Validating calendar file: {input_path}")

    if not input_path.exists():
        logger.error(f"Input file not found: {input_path}")
        return False

    try:
        # Create a temporary loader to validate the file
        temp_dir = input_path.parent
        loader = NewsCalendarLoader(str(temp_dir))

        # Try to load the calendar
        df = loader.load_calendar(force_reload=True)

        if df is None or len(df) == 0:
            logger.error("Failed to load calendar or calendar is empty")
            return False

        # Show statistics
        logger.info(f"✓ Valid calendar with {len(df)} events")

        # Show date range
        date_range = loader.get_date_range()
        if date_range:
            start, end = date_range
            logger.info(f"✓ Date range: {start} to {end}")

        # Show currencies
        currencies = loader.list_currencies()
        if currencies:
            logger.info(f"✓ Currencies: {', '.join(currencies)}")

        # Show impact distribution
        impact_counts = loader.get_event_count()
        if impact_counts:
            logger.info(f"✓ Impact distribution:")
            for impact, count in sorted(impact_counts.items()):
                logger.info(f"    - {impact}: {count} events")

        # Create output directory
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Save to output location
        df.to_csv(output_path, index=False)
        logger.info(f"\n✓ Calendar saved to: {output_path}")

        return True

    except Exception as e:
        logger.error(f"Error validating calendar: {e}")
        return False


def download_from_api(api_source: str, start_date: str, end_date: str, output_path: Path) -> bool:
    """
    Download economic calendar from API (future feature)

    This is a placeholder for future API integration. Currently shows instructions
    and returns False since API integration is not yet implemented.

    Args:
        api_source: API source name (forexfactory, investing, economic)
        start_date: Start date string (YYYY-MM-DD)
        end_date: End date string (YYYY-MM-DD)
        output_path: Path to save downloaded calendar

    Returns:
        True if download successful, False otherwise
    """
    logger.warning(f"API download from '{api_source}' is not yet implemented.")
    logger.warning("\nThis feature requires:")
    logger.warning("  1. API credentials for the economic calendar service")
    logger.warning("  2. Implementation of HTTP client in NewsCalendarLoader")
    logger.warning("  3. Rate limiting and error handling")

    logger.info(f"\nRequested date range: {start_date} to {end_date}")
    logger.info(f"Requested output: {output_path}")

    logger.info("\nFor now, please use manual download:")
    logger.info("  python execution/download_news_calendar.py --source instructions")

    return False


def create_sample_calendar(output_path: Path) -> bool:
    """
    Create a sample economic calendar with test data

    Args:
        output_path: Path to save sample calendar

    Returns:
        True if successful, False otherwise
    """
    try:
        import pandas as pd
    except ImportError as e:
        logger.error(f"Failed to import pandas: {e}")
        logger.error("Please install required dependencies: pip install pandas")
        return False

    logger.info("Creating sample economic calendar with test data...")

    # Sample events covering different currencies and impact levels
    sample_events = [
        # US Non-Farm Payrolls (High impact)
        {'time': '2024-01-05 14:30:00', 'event': 'Non-Farm Payrolls', 'currency': 'USD', 'impact': 'High', 'actual': '216K', 'forecast': '170K', 'previous': '173K'},
        {'time': '2024-02-02 14:30:00', 'event': 'Non-Farm Payrolls', 'currency': 'USD', 'impact': 'High', 'actual': '353K', 'forecast': '180K', 'previous': '216K'},
        {'time': '2024-03-08 14:30:00', 'event': 'Non-Farm Payrolls', 'currency': 'USD', 'impact': 'High', 'actual': '275K', 'forecast': '200K', 'previous': '353K'},

        # US Interest Rate Decisions (High impact)
        {'time': '2024-01-31 20:00:00', 'event': 'FOMC Interest Rate Decision', 'currency': 'USD', 'impact': 'High', 'actual': '5.50%', 'forecast': '5.50%', 'previous': '5.50%'},
        {'time': '2024-03-20 20:00:00', 'event': 'FOMC Interest Rate Decision', 'currency': 'USD', 'impact': 'High', 'actual': '5.50%', 'forecast': '5.50%', 'previous': '5.50%'},

        # US CPI (High impact)
        {'time': '2024-01-11 14:30:00', 'event': 'CPI m/m', 'currency': 'USD', 'impact': 'High', 'actual': '0.3%', 'forecast': '0.2%', 'previous': '0.1%'},
        {'time': '2024-02-13 14:30:00', 'event': 'CPI m/m', 'currency': 'USD', 'impact': 'High', 'actual': '0.3%', 'forecast': '0.3%', 'previous': '0.3%'},

        # Euro Zone events (High impact)
        {'time': '2024-01-25 14:15:00', 'event': 'ECB Interest Rate Decision', 'currency': 'EUR', 'impact': 'High', 'actual': '4.50%', 'forecast': '4.50%', 'previous': '4.50%'},
        {'time': '2024-03-07 11:00:00', 'event': 'ECB Interest Rate Decision', 'currency': 'EUR', 'impact': 'High', 'actual': '4.50%', 'forecast': '4.50%', 'previous': '4.50%'},

        # UK events (High impact)
        {'time': '2024-01-23 13:00:00', 'event': 'BoE Interest Rate Decision', 'currency': 'GBP', 'impact': 'High', 'actual': '5.25%', 'forecast': '5.25%', 'previous': '5.25%'},
        {'time': '2024-03-21 13:00:00', 'event': 'BoE Interest Rate Decision', 'currency': 'GBP', 'impact': 'High', 'actual': '5.25%', 'forecast': '5.25%', 'previous': '5.25%'},

        # Japan events (Medium impact)
        {'time': '2024-01-23 04:30:00', 'event': 'BoJ Interest Rate Decision', 'currency': 'JPY', 'impact': 'Medium', 'actual': '-0.10%', 'forecast': '-0.10%', 'previous': '-0.10%'},
        {'time': '2024-03-19 04:30:00', 'event': 'BoJ Interest Rate Decision', 'currency': 'JPY', 'impact': 'Medium', 'actual': '-0.10%', 'forecast': '-0.10%', 'previous': '-0.10%'},

        # US Retail Sales (Medium impact)
        {'time': '2024-01-17 15:00:00', 'event': 'Retail Sales m/m', 'currency': 'USD', 'impact': 'Medium', 'actual': '0.4%', 'forecast': '0.4%', 'previous': '0.3%'},
        {'time': '2024-02-15 15:00:00', 'event': 'Retail Sales m/m', 'currency': 'USD', 'impact': 'Medium', 'actual': '-0.8%', 'forecast': '-0.2%', 'previous': '0.4%'},

        # Euro Zone PMI (Medium impact)
        {'time': '2024-01-24 10:00:00', 'event': 'Manufacturing PMI', 'currency': 'EUR', 'impact': 'Medium', 'actual': '46.6', 'forecast': '44.8', 'previous': '44.4'},
        {'time': '2024-02-22 10:00:00', 'event': 'Manufacturing PMI', 'currency': 'EUR', 'impact': 'Medium', 'actual': '46.5', 'forecast': '46.8', 'previous': '46.6'},

        # UK PMI (Medium impact)
        {'time': '2024-01-24 10:30:00', 'event': 'Manufacturing PMI', 'currency': 'GBP', 'impact': 'Medium', 'actual': '47.3', 'forecast': '47.5', 'previous': '46.8'},
        {'time': '2024-02-22 10:30:00', 'event': 'Manufacturing PMI', 'currency': 'GBP', 'impact': 'Medium', 'actual': '47.9', 'forecast': '47.5', 'previous': '47.3'},

        # US GDP (High impact)
        {'time': '2024-01-25 14:30:00', 'event': 'GDP q/q', 'currency': 'USD', 'impact': 'High', 'actual': '3.3%', 'forecast': '2.0%', 'previous': '4.9%'},
        {'time': '2024-02-28 14:30:00', 'event': 'GDP q/q', 'currency': 'USD', 'impact': 'High', 'actual': '3.2%', 'forecast': '3.3%', 'previous': '3.3%'},
    ]

    df = pd.DataFrame(sample_events)

    # Parse time to ensure proper datetime format
    df['time'] = pd.to_datetime(df['time'])

    # Sort by time
    df = df.sort_values('time').reset_index(drop=True)

    # Create output directory
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Save to CSV
    df.to_csv(output_path, index=False)

    logger.info(f"✓ Created sample calendar with {len(df)} events")
    logger.info(f"✓ Saved to: {output_path}")

    # Show statistics
    logger.info(f"\nSample calendar includes:")
    logger.info(f"  - Currencies: USD, EUR, GBP, JPY")
    logger.info(f"  - Impact levels: High, Medium")
    logger.info(f"  - Event types: NFP, CPI, Rate Decisions, PMI, GDP")
    logger.info(f"  - Date range: {df['time'].min()} to {df['time'].max()}")

    return True


def main():
    parser = argparse.ArgumentParser(
        description='Download economic calendar data for news event filtering',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Show download instructions
  python execution/download_news_calendar.py --source instructions

  # Create sample calendar for testing
  python execution/download_news_calendar.py --source sample

  # Validate and save existing CSV
  python execution/download_news_calendar.py --source csv --input my_calendar.csv --output data/news/economic_calendar.csv

  # Download from API (future feature)
  python execution/download_news_calendar.py --source api --api-source economic --start-date 2020-01-01 --end-date 2024-12-31
        """
    )

    parser.add_argument(
        '--source',
        choices=['instructions', 'api', 'csv', 'sample'],
        default='instructions',
        help='Source: instructions (show manual download), api (download from API - future), csv (validate existing file), sample (create test data)'
    )

    parser.add_argument(
        '--api-source',
        choices=['forexfactory', 'investing', 'economic'],
        help='API source (only used with --source api)'
    )

    parser.add_argument(
        '--start-date',
        help='Start date for API download (YYYY-MM-DD format)'
    )

    parser.add_argument(
        '--end-date',
        help='End date for API download (YYYY-MM-DD format)'
    )

    parser.add_argument(
        '--input',
        help='Input CSV file path (only used with --source csv)'
    )

    parser.add_argument(
        '--output',
        default='data/news/economic_calendar.csv',
        help='Output path for calendar file (default: data/news/economic_calendar.csv)'
    )

    args = parser.parse_args()

    output_path = Path(args.output)

    logger.info("=" * 70)
    logger.info("ECONOMIC CALENDAR DOWNLOAD")
    logger.info("=" * 70)

    success = False

    if args.source == 'instructions':
        show_download_instructions(output_path)
        success = True  # Instructions shown successfully

    elif args.source == 'sample':
        success = create_sample_calendar(output_path)

    elif args.source == 'csv':
        if not args.input:
            logger.error("--input is required when --source is csv")
            return 1
        input_path = Path(args.input)
        success = validate_and_save_csv(input_path, output_path)

    elif args.source == 'api':
        if not args.api_source:
            logger.error("--api-source is required when --source is api")
            return 1
        if not args.start_date or not args.end_date:
            logger.error("--start-date and --end-date are required when --source is api")
            return 1

        # Validate date format
        try:
            datetime.strptime(args.start_date, '%Y-%m-%d')
            datetime.strptime(args.end_date, '%Y-%m-%d')
        except ValueError:
            logger.error("Dates must be in YYYY-MM-DD format")
            return 1

        success = download_from_api(args.api_source, args.start_date, args.end_date, output_path)

    logger.info("=" * 70)

    if success:
        logger.info("\n✓ Operation completed successfully")
        logger.info("\nNext steps:")
        logger.info("  1. Verify the calendar file contains the expected events")
        logger.info("  2. Use in strategy backtesting with news_filter=True")
        logger.info("  3. Compare performance with/without news filter")
        return 0
    else:
        logger.error("\n✗ Operation failed")
        return 1


if __name__ == '__main__':
    exit(main())
