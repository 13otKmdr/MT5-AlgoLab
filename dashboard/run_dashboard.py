"""
Dashboard Runner
Launches the data collector and Flask API together for the Strategy Monitoring Dashboard.
"""
import sys
import time
import json
import logging
import argparse
import threading
import signal
from pathlib import Path

# Add directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Add local lib directory for dependencies
local_lib = Path(__file__).parent / "lib"
if local_lib.exists():
    sys.path.insert(0, str(local_lib))

from dashboard.app import create_app
from dashboard.collector import DataCollector, load_config, setup_logging

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("dashboard/dashboard.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class DashboardRunner:
    """
    Manages the dashboard lifecycle by running both the data collector
    and Flask API server concurrently.
    """

    def __init__(self, config_path: str, test_mode: bool = False):
        """
        Initialize Dashboard Runner

        Args:
            config_path: Path to configuration file
            test_mode: If True, run in test mode (short duration)
        """
        self.config_path = config_path
        self.test_mode = test_mode
        self.config = self._load_config(config_path)

        # Initialize components
        self.collector = DataCollector(self.config)
        self.flask_app = create_app(config_path)

        self._running = False
        self._threads = []

        logger.info("DASHBOARD RUNNER INITIALIZED")

    def _load_config(self, path: str) -> dict:
        """Load configuration from JSON file"""
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"Config file not found: {path}, using defaults")
            return {
                'polling_interval': 5,
                'state_file': 'dashboard/state.json',
                'mt5_timeout': 30,
                'compliance': {
                    'max_daily_drawdown': 5.0,
                    'max_total_drawdown': 10.0
                },
                'host': 'localhost',
                'port': 8080,
                'debug': False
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
                },
                'host': 'localhost',
                'port': 8080,
                'debug': False
            }

    def _run_collector(self):
        """Run data collector in background thread"""
        try:
            logger.info("Data collector thread started")
            self.collector.start()
        except Exception as e:
            logger.error(f"Data collector error: {e}")

    def _run_flask(self):
        """Run Flask API server in background thread"""
        try:
            host = self.config.get('host', 'localhost')
            port = self.config.get('port', 8080)
            debug = self.config.get('debug', False)

            logger.info(f"Flask API starting on {host}:{port}")
            self.flask_app.run(host=host, port=port, debug=debug, use_reloader=False)
        except Exception as e:
            logger.error(f"Flask API error: {e}")

    def start(self):
        """Start both collector and API"""
        self._running = True

        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # Start collector in background thread
        collector_thread = threading.Thread(
            target=self._run_collector,
            name="DataCollector",
            daemon=False
        )
        collector_thread.start()
        self._threads.append(collector_thread)

        # Give collector a moment to initialize
        time.sleep(1)

        # Start Flask in background thread
        flask_thread = threading.Thread(
            target=self._run_flask,
            name="FlaskAPI",
            daemon=False
        )
        flask_thread.start()
        self._threads.append(flask_thread)

        logger.info("=" * 60)
        logger.info("DASHBOARD STARTED")
        logger.info("=" * 60)
        logger.info(f"API Endpoint: http://{self.config.get('host', 'localhost')}:{self.config.get('port', 8080)}/")
        logger.info(f"Collector Polling: {self.config.get('polling_interval', 5)}s")
        logger.info("Press Ctrl+C to stop")
        logger.info("=" * 60)

        if self.test_mode:
            logger.info("Test mode: waiting 3 seconds...")
            time.sleep(3)
            logger.info("Test complete, shutting down...")
            self.stop()
        else:
            # Keep main thread alive
            try:
                while self._running:
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("Keyboard interrupt received")
                self.stop()

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"Signal {signum} received, shutting down...")
        self.stop()

    def stop(self):
        """Stop all components gracefully"""
        if not self._running:
            return

        logger.info("Stopping dashboard...")
        self._running = False

        # Stop collector
        if self.collector:
            self.collector.stop()

        # Wait for threads to finish (with timeout)
        for thread in self._threads:
            if thread.is_alive():
                thread.join(timeout=5)

        logger.info("Dashboard stopped")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Strategy Monitoring Dashboard - Launch Collector and API'
    )
    parser.add_argument(
        '--config',
        default='dashboard/config.json',
        help='Path to configuration file (default: dashboard/config.json)'
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Run in test mode (start, verify, and exit after 3 seconds)'
    )
    parser.add_argument(
        '--log-level',
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level (default: INFO)'
    )

    args = parser.parse_args()

    # Setup logging level
    log_level = getattr(logging, args.log_level.upper(), logging.INFO)
    logging.getLogger().setLevel(log_level)

    # Create and start dashboard
    try:
        runner = DashboardRunner(
            config_path=args.config,
            test_mode=args.test
        )
        runner.start()

        if args.test:
            print("Dashboard started")
            sys.exit(0)

    except Exception as e:
        logger.error(f"Dashboard failed to start: {e}")
        if args.test:
            print("Dashboard failed to start")
            sys.exit(1)
        raise


if __name__ == "__main__":
    main()
