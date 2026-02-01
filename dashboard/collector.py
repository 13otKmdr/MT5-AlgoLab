"""
Data Collector Service for Strategy Monitoring Dashboard

Background service that continuously polls MT5 for account and position data,
updating the dashboard state file for consumption by the Flask API.
"""
import time
import logging
import json
import argparse
import os
import tempfile
from typing import Optional, Dict
from datetime import datetime
from pathlib import Path

from dashboard.mt5_data_fetcher import MT5DataFetcher
from dashboard.models import AccountMetrics, Position, ComplianceMetrics

logger = logging.getLogger(__name__)


class DataCollector:
    """
    Background data collector service.

    Continuously fetches MT5 data on a polling interval and persists
    it to the state file for dashboard API consumption.
    """

    def __init__(self, config: dict):
        """
        Initialize Data Collector

        Args:
            config: Configuration dictionary with keys:
                - polling_interval: Seconds between data fetches
                - state_file: Path to output state file
                - mt5_timeout: Timeout for MT5 operations
                - compliance: Dict with max_daily_drawdown and max_total_drawdown
        """
        self.config = config
        self.polling_interval = config.get('polling_interval', 5)
        self.state_file = config.get('state_file', 'dashboard/state.json')
        self.mt5_timeout = config.get('mt5_timeout', 30)
        self.compliance_config = config.get('compliance', {})

        # Initialize MT5 Data Fetcher
        self.fetcher = MT5DataFetcher()

        self._running = False

        # Load previous state to restore _cycles_completed
        saved_state = self._load_state()
        self._cycles_completed = saved_state.get('collector_status', {}).get('cycles_completed', 0)

        logger.info(f"Data Collector initialized. Polling interval: {self.polling_interval}s, "
                   f"Restored cycles: {self._cycles_completed}")

    def _load_state(self) -> Dict:
        """
        Load state from file or return default state

        Returns:
            Previously saved state dictionary, or default if file doesn't exist
        """
        try:
            path = Path(self.state_file)
            if path.exists():
                with open(path, 'r') as f:
                    state = json.load(f)
                    logger.info(f"Loaded previous state from {self.state_file}")
                    return state
        except Exception as e:
            logger.error(f"Failed to load state: {e}")

        # Default State
        return {
            'last_update': None,
            'daily_pnl': 0.0,
            'account': None,
            'positions': [],
            'compliance': None,
            'collector_status': {
                'running': False,
                'cycles_completed': 0,
                'last_cycle_success': None
            }
        }

    def connect(self) -> bool:
        """
        Establish connection to MT5 terminal

        Returns:
            True if connection successful
        """
        logger.info("Connecting to MT5...")
        if self.fetcher.connect():
            logger.info("MT5 connection established")
            return True
        else:
            logger.error("Failed to connect to MT5")
            return False

    def run_cycle(self) -> bool:
        """
        Execute single data collection cycle.

        Fetches account metrics, positions, and compliance data from MT5,
        then persists all data to the state file.

        Returns:
            True if cycle completed successfully, False otherwise
        """
        try:
            # Check MT5 connection health
            if not self.fetcher.is_connected:
                logger.warning("MT5 not connected, attempting reconnection...")
                if not self.connect():
                    logger.warning("Reconnection failed - continuing with degraded state")
                    # Persist degraded state with connection error
                    degraded_state = {
                        'last_update': datetime.now().isoformat(),
                        'daily_pnl': 0.0,
                        'account': None,
                        'positions': [],
                        'compliance': None,
                        'collector_status': {
                            'running': True,
                            'cycles_completed': self._cycles_completed,
                            'last_cycle_success': False,
                            'mt5_connected': False,
                            'last_error': 'MT5 terminal not connected'
                        }
                    }
                    self._persist_state(degraded_state)
                    # Don't increment cycle count for failed connections
                    return False

            # Fetch Account Metrics
            logger.debug("Fetching account metrics...")
            metrics = self.fetcher.fetch_metrics()
            if metrics is None:
                logger.error("Failed to fetch account metrics - continuing with degraded state")
                # Even if metrics fetch fails, try to persist degraded state
                degraded_state = {
                    'last_update': datetime.now().isoformat(),
                    'daily_pnl': 0.0,
                    'account': None,
                    'positions': [],
                    'compliance': None,
                    'collector_status': {
                        'running': True,
                        'cycles_completed': self._cycles_completed,
                        'last_cycle_success': False,
                        'mt5_connected': True,
                        'last_error': 'Failed to fetch account metrics'
                    }
                }
                self._persist_state(degraded_state)
                return False

            # Fetch Positions
            logger.debug(f"Fetching positions...")
            positions = self.fetcher.fetch_positions()

            # Fetch Compliance Metrics
            logger.debug("Calculating compliance metrics...")
            compliance = self.fetcher.fetch_compliance_metrics(
                daily_limit_pct=self.compliance_config.get('max_daily_drawdown', 5.0),
                max_drawdown_limit_pct=self.compliance_config.get('max_total_drawdown', 10.0)
            )

            # Build state dictionary
            state = {
                'last_update': datetime.now().isoformat(),
                'daily_pnl': metrics.daily_pnl if metrics else 0.0,
                'account': metrics.to_dict() if metrics else None,
                'positions': [pos.to_dict() for pos in positions],
                'compliance': compliance.to_dict() if compliance else None,
                'collector_status': {
                    'running': True,
                    'cycles_completed': self._cycles_completed + 1,
                    'last_cycle_success': True,
                    'mt5_connected': True
                }
            }

            # Persist state
            self._persist_state(state)

            self._cycles_completed += 1
            logger.info(f"Cycle {self._cycles_completed} completed: "
                       f"Balance=${metrics.balance:.2f}, "
                       f"Equity=${metrics.equity:.2f}, "
                       f"Positions={len(positions)}, "
                       f"Daily P&L=${metrics.daily_pnl:.2f}")

            return True

        except Exception as e:
            logger.error(f"Error in collection cycle: {e}")
            # Update state with error
            try:
                error_state = {
                    'last_update': datetime.now().isoformat(),
                    'daily_pnl': 0.0,
                    'collector_status': {
                        'running': True,
                        'cycles_completed': self._cycles_completed,
                        'last_cycle_success': False,
                        'last_error': str(e)
                    }
                }
                self._persist_state(error_state)
            except Exception as persist_error:
                logger.error(f"Failed to persist error state: {persist_error}")
            return False

    def _persist_state(self, state: dict):
        """
        Persist state to JSON file atomically

        Args:
            state: State dictionary to write
        """
        try:
            # Ensure directory exists
            dir_name = os.path.dirname(self.state_file) or "."
            if dir_name and not os.path.exists(dir_name):
                os.makedirs(dir_name)

            # Atomic write pattern
            with tempfile.NamedTemporaryFile('w', dir=dir_name, delete=False, suffix='.tmp') as f:
                json.dump(state, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
                temp_name = f.name

            os.replace(temp_name, self.state_file)
            logger.debug(f"State persisted to {self.state_file}")

        except Exception as e:
            logger.error(f"Failed to persist state: {e}")
            if 'temp_name' in locals() and os.path.exists(temp_name):
                try:
                    os.remove(temp_name)
                except Exception:
                    pass
            raise

    def start(self, interval_seconds: int = None):
        """
        Start continuous polling loop

        Args:
            interval_seconds: Override default polling interval
        """
        interval = interval_seconds or self.polling_interval
        self._running = True

        logger.info(f"Data Collector starting. Polling interval: {interval}s")

        # Connect on start
        if not self.connect():
            logger.error("Initial connection failed. Collector will retry on next cycle.")

        while self._running:
            try:
                self.run_cycle()
                time.sleep(interval)

            except KeyboardInterrupt:
                logger.info("Keyboard interrupt received, stopping collector...")
                break

            except Exception as e:
                logger.error(f"Unexpected error in polling loop: {e}")
                time.sleep(interval)

        self._running = False
        logger.info("Data Collector stopped")

    def stop(self):
        """Stop the collector gracefully"""
        logger.info("Stopping data collector...")
        self._running = False

    def test_connection(self) -> bool:
        """
        Test MT5 connection and data fetch

        Returns:
            True if connection and test fetch successful
        """
        logger.info("Testing MT5 connection...")

        if not self.connect():
            logger.error("Connection test failed")
            return False

        try:
            # Test fetch
            metrics = self.fetcher.fetch_metrics()
            positions = self.fetcher.fetch_positions()

            if metrics:
                logger.info(f"Connection test successful: "
                           f"Balance=${metrics.balance:.2f}, "
                           f"Positions={len(positions)}")
                return True
            else:
                logger.error("Failed to fetch metrics during test")
                return False

        except Exception as e:
            logger.error(f"Connection test error: {e}")
            return False
        finally:
            self.fetcher.disconnect()

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.stop()
        if self.fetcher.is_connected:
            self.fetcher.disconnect()


def setup_logging(log_level: str = 'INFO'):
    """
    Configure logging for the collector

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """
    level = getattr(logging, log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def load_config(config_path: str = 'dashboard/config.json') -> dict:
    """
    Load configuration from JSON file

    Args:
        config_path: Path to config file

    Returns:
        Configuration dictionary
    """
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return {
            'polling_interval': 5,
            'state_file': 'dashboard/state.json',
            'mt5_timeout': 30,
            'compliance': {
                'max_daily_drawdown': 5.0,
                'max_total_drawdown': 10.0
            }
        }
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in config file: {e}, using defaults")
        return {
            'polling_interval': 5,
            'state_file': 'dashboard/state.json',
            'mt5_timeout': 30,
            'compliance': {
                'max_daily_drawdown': 5.0,
                'max_total_drawdown': 10.0
            }
        }


def main():
    """Main entry point for the collector service"""
    parser = argparse.ArgumentParser(
        description='Data Collector Service for Strategy Monitoring Dashboard'
    )
    parser.add_argument(
        '--config',
        default='dashboard/config.json',
        help='Path to configuration file (default: dashboard/config.json)'
    )
    parser.add_argument(
        '--interval',
        type=int,
        help='Override polling interval in seconds'
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Run connection test and exit'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Run single collection cycle and exit'
    )
    parser.add_argument(
        '--log-level',
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level (default: INFO)'
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.log_level)

    # Load configuration
    config = load_config(args.config)

    # Create collector
    collector = DataCollector(config)

    if args.test:
        # Test mode
        logger.info("Running in test mode...")
        success = collector.test_connection()
        if success:
            print("Collector started")
            exit(0)
        else:
            print("Collector test failed")
            exit(1)

    elif args.once:
        # Single cycle mode
        logger.info("Running single collection cycle...")
        if collector.connect():
            collector.run_cycle()
            collector.fetcher.disconnect()
            print("Collector cycle completed")
            exit(0)
        else:
            print("Collector failed to connect")
            exit(1)

    else:
        # Continuous mode
        try:
            print("Collector started")
            collector.start(interval_seconds=args.interval)
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            if collector.fetcher.is_connected:
                collector.fetcher.disconnect()


if __name__ == "__main__":
    main()
