#!/usr/bin/env python3
"""
End-to-End Verification Script for Real-Time Strategy Monitoring Dashboard

This script verifies the complete data flow: MT5 → Collector → API → UI

Verification Steps:
1. Check MT5 connection (if available)
2. Test data collector with/without MT5
3. Test all API endpoints
4. Verify state file creation and updates
5. Test frontend accessibility
6. Verify auto-refresh mechanism

Usage:
    python dashboard/verify_e2e.py [--skip-mt5] [--verbose]
"""

import os
import sys
import json
import time
import signal
import subprocess
import argparse
from datetime import datetime
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Add local lib directory for Flask and requests
local_lib = Path(__file__).parent / "lib"
if local_lib.exists():
    sys.path.insert(0, str(local_lib))

try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None
    print("WARNING: MetaTrader5 module not installed - MT5 tests will be skipped")

try:
    import requests
except ImportError:
    requests = None
    print("WARNING: requests module not installed - API tests will be limited")

# ANSI color codes for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_success(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def print_error(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def print_header(msg):
    print(f"\n{Colors.BOLD}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{msg:^70}{Colors.END}")
    print(f"{Colors.BOLD}{'='*70}{Colors.END}\n")

class E2EVerifier:
    """End-to-end verification test suite"""

    def __init__(self, skip_mt5=False, verbose=False):
        self.skip_mt5 = skip_mt5
        self.verbose = verbose
        self.results = {}
        self.dashboard_process = None
        self.api_base_url = "http://localhost:8080"
        self.state_file = Path(__file__).parent / "state.json"

    def log(self, msg, level="info"):
        """Log message with optional verbosity"""
        if level == "error":
            print_error(msg)
        elif level == "success":
            print_success(msg)
        elif level == "warning":
            print_warning(msg)
        else:
            if self.verbose:
                print_info(msg)

    def verify_mt5_connection(self):
        """Verify MT5 terminal connection"""
        print_header("STEP 1: Verify MT5 Connection")

        if mt5 is None:
            print_warning("MetaTrader5 module not available")
            self.results['mt5_module'] = "skipped"
            return False

        if self.skip_mt5:
            print_warning("Skipping MT5 connection test (--skip-mt5 flag)")
            self.results['mt5_connection'] = "skipped"
            return False

        try:
            if not mt5.initialize():
                error = mt5.last_error()
                print_error(f"MT5 initialization failed: {error}")
                self.results['mt5_connection'] = "failed"
                return False

            account_info = mt5.account_info()
            if account_info is None:
                print_error("MT5 account_info() returned None")
                self.results['mt5_connection'] = "no_account"
                mt5.shutdown()
                return False

            print_success(f"MT5 connected - Account: {account_info.login}")
            print_info(f"  Balance: ${account_info.balance:.2f}")
            print_info(f"  Equity: ${account_info.equity:.2f}")
            print_info(f"  Company: {account_info.company}")

            self.results['mt5_connection'] = "success"
            self.results['mt5_account'] = {
                'login': account_info.login,
                'balance': account_info.balance,
                'equity': account_info.equity
            }

            mt5.shutdown()
            return True

        except Exception as e:
            print_error(f"MT5 connection error: {e}")
            self.results['mt5_connection'] = "error"
            return False

    def verify_dashboard_files(self):
        """Verify all dashboard files exist"""
        print_header("STEP 2: Verify Dashboard Files")

        dashboard_dir = Path(__file__).parent
        required_files = {
            'Python files': [
                'app.py',
                'routes.py',
                'models.py',
                'collector.py',
                'mt5_data_fetcher.py',
                'run_dashboard.py'
            ],
            'Frontend files': [
                'templates/index.html',
                'static/css/dashboard.css',
                'static/js/dashboard.js'
            ],
            'Config files': [
                'config.json'
            ]
        }

        all_exist = True
        for category, files in required_files.items():
            print(f"\n{category}:")
            for file in files:
                file_path = dashboard_dir / file
                if file_path.exists():
                    print_success(f"  {file}")
                else:
                    print_error(f"  {file} - MISSING")
                    all_exist = False

        self.results['dashboard_files'] = "complete" if all_exist else "incomplete"
        return all_exist

    def start_dashboard(self):
        """Start the dashboard service"""
        print_header("STEP 3: Start Dashboard Service")

        try:
            # Start dashboard in background
            run_script = Path(__file__).parent / "run_dashboard.py"
            cmd = [sys.executable, str(run_script)]

            self.log(f"Starting dashboard: {' '.join(cmd)}")

            self.dashboard_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Wait for dashboard to start
            print("Waiting for dashboard to start...")
            time.sleep(5)

            # Check if process is still running
            if self.dashboard_process.poll() is not None:
                stdout, stderr = self.dashboard_process.communicate()
                print_error("Dashboard process terminated unexpectedly")
                print(f"STDOUT: {stdout}")
                print(f"STDERR: {stderr}")
                self.results['dashboard_start'] = "failed"
                return False

            print_success("Dashboard process started")
            self.results['dashboard_start'] = "success"
            return True

        except Exception as e:
            print_error(f"Failed to start dashboard: {e}")
            self.results['dashboard_start'] = "error"
            return False

    def verify_api_endpoints(self):
        """Verify all API endpoints are accessible"""
        print_header("STEP 4: Verify API Endpoints")

        if requests is None:
            print_error("requests module not available - cannot test API endpoints")
            self.results['api_endpoints'] = "no_requests"
            return False

        endpoints = {
            '/api/health': 'Health check',
            '/api/account': 'Account metrics',
            '/api/positions': 'Positions list',
            '/api/compliance': 'Compliance metrics'
        }

        all_success = True
        for endpoint, description in endpoints.items():
            url = f"{self.api_base_url}{endpoint}"
            try:
                print(f"\nTesting {description}: {endpoint}")
                response = requests.get(url, timeout=5)

                if response.status_code == 200:
                    print_success(f"  HTTP {response.status_code} - OK")
                    self.log(f"  Response: {response.text[:100]}...", "info")

                    # Verify response is valid JSON
                    try:
                        data = response.json()
                        if isinstance(data, dict):
                            self.log(f"  JSON parsed successfully: {list(data.keys())}", "info")
                        elif isinstance(data, list):
                            self.log(f"  JSON parsed successfully: list with {len(data)} items", "info")
                        else:
                            self.log(f"  JSON parsed successfully: {type(data).__name__}", "info")
                        self.results[f'api_{endpoint.replace("/", "_")}'] = "success"
                    except json.JSONDecodeError as e:
                        print_error(f"  Invalid JSON response: {e}")
                        self.results[f'api_{endpoint.replace("/", "_")}'] = "invalid_json"
                        all_success = False
                else:
                    print_error(f"  HTTP {response.status_code} - FAILED")
                    self.results[f'api_{endpoint.replace("/", "_")}'] = f"http_{response.status_code}"
                    all_success = False

            except requests.exceptions.ConnectionError:
                print_error(f"  Connection refused - API not running")
                self.results[f'api_{endpoint.replace("/", "_")}'] = "connection_refused"
                all_success = False
            except Exception as e:
                print_error(f"  Error: {e}")
                self.results[f'api_{endpoint.replace("/", "_")}'] = "error"
                all_success = False

        self.results['api_endpoints'] = "complete" if all_success else "partial"
        return all_success

    def verify_state_file(self):
        """Verify state file is created and updated"""
        print_header("STEP 5: Verify State File Persistence")

        if not self.state_file.exists():
            print_warning("State file does not exist yet")
            print_info("Waiting 5 seconds for collector to create state file...")
            time.sleep(5)

        if not self.state_file.exists():
            print_error("State file still does not exist - collector may not be running")
            self.results['state_file'] = "not_created"
            return False

        print_success(f"State file exists: {self.state_file}")

        try:
            with open(self.state_file, 'r') as f:
                state = json.load(f)

            print("State file structure:")

            # Check required keys
            required_keys = ['last_update', 'account', 'positions', 'compliance', 'collector_status']
            all_keys_present = True

            for key in required_keys:
                if key in state:
                    print_success(f"  {key}: present")
                else:
                    print_error(f"  {key}: MISSING")
                    all_keys_present = False

            # Show account metrics
            if 'account' in state:
                account = state['account']
                print("\nAccount metrics:")
                print(f"  Balance: ${account.get('balance', 0):.2f}")
                print(f"  Equity: ${account.get('equity', 0):.2f}")
                print(f"  Daily P&L: ${account.get('daily_pnl', 0):.2f}")
                print(f"  Positions: {account.get('position_count', 0)}")

            # Show positions count
            if 'positions' in state:
                positions = state['positions']
                print(f"\nOpen positions: {len(positions)}")

            # Show compliance status
            if 'compliance' in state:
                compliance = state['compliance']
                print("\nCompliance metrics:")
                print(f"  Daily loss used: {compliance.get('daily_loss_used_pct', 0):.1f}%")
                print(f"  Max drawdown used: {compliance.get('max_drawdown_used_pct', 0):.1f}%")
                print(f"  Status: {'COMPLIANT' if compliance.get('is_compliant', True) else 'NON-COMPLIANT'}")

            # Show collector status
            if 'collector_status' in state:
                status = state['collector_status']
                print("\nCollector status:")
                print(f"  Running: {status.get('running', False)}")
                print(f"  Cycles completed: {status.get('cycles_completed', 0)}")
                print(f"  Last cycle success: {status.get('last_cycle_success', False)}")
                print(f"  Last update: {state.get('last_update', 'N/A')}")

            # Verify update timestamp
            if 'last_update' in state:
                try:
                    last_update = datetime.fromisoformat(state['last_update'])
                    age_seconds = (datetime.now() - last_update).total_seconds()
                    print(f"\nData age: {age_seconds:.1f} seconds")

                    if age_seconds < 10:
                        print_success("Data is fresh (< 10 seconds old)")
                    elif age_seconds < 30:
                        print_warning("Data is getting old (10-30 seconds)")
                    else:
                        print_error("Data is stale (> 30 seconds old)")

                except ValueError as e:
                    print_error(f"Invalid timestamp format: {e}")

            self.results['state_file'] = "complete" if all_keys_present else "incomplete"
            return all_keys_present

        except json.JSONDecodeError as e:
            print_error(f"State file contains invalid JSON: {e}")
            self.results['state_file'] = "invalid_json"
            return False
        except Exception as e:
            print_error(f"Error reading state file: {e}")
            self.results['state_file'] = "error"
            return False

    def verify_data_refresh(self):
        """Verify data is being refreshed periodically"""
        print_header("STEP 6: Verify Data Auto-Refresh")

        if requests is None:
            print_error("requests module not available - cannot test refresh")
            self.results['data_refresh'] = "no_requests"
            return False

        if not self.state_file.exists():
            print_error("State file does not exist - cannot test refresh")
            self.results['data_refresh'] = "no_state_file"
            return False

        print("Monitoring data updates for 15 seconds...")
        print("(Watching for state file and API changes)\n")

        timestamps = []
        account_values = []

        for i in range(3):  # Check 3 times over 15 seconds
            try:
                # Read state file timestamp
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                timestamp = state.get('last_update')
                balance = state.get('account', {}).get('balance')

                if timestamp:
                    timestamps.append(timestamp)
                    if balance is not None:
                        print(f"  [{i+1}/3] {timestamp} - Balance: ${balance:.2f}")
                    else:
                        print(f"  [{i+1}/3] {timestamp} - Balance: N/A")

                    if balance is not None:
                        account_values.append(balance)

            except Exception as e:
                print_error(f"  Error reading state: {e}")

            if i < 2:  # Don't sleep after last iteration
                time.sleep(5)

        # Check if timestamps are different (data is being updated)
        if len(timestamps) >= 2:
            unique_timestamps = set(timestamps)
            if len(unique_timestamps) > 1:
                print_success(f"Data is refreshing! Found {len(unique_timestamps)} unique timestamps")
                self.results['data_refresh'] = "refreshing"
                return True
            else:
                print_warning("Data is not refreshing - all timestamps identical")
                print_info("This is expected if MT5 is not connected")
                self.results['data_refresh'] = "not_refreshing"
                return False
        else:
            print_error("Not enough data points to verify refresh")
            self.results['data_refresh'] = "insufficient_data"
            return False

    def verify_frontend(self):
        """Verify frontend is accessible"""
        print_header("STEP 7: Verify Frontend Accessibility")

        if requests is None:
            print_error("requests module not available - cannot test frontend")
            self.results['frontend'] = "no_requests"
            return False

        url = f"{self.api_base_url}/"

        try:
            print(f"Fetching: {url}")
            response = requests.get(url, timeout=5)

            if response.status_code != 200:
                print_error(f"HTTP {response.status_code} - Page not accessible")
                self.results['frontend'] = f"http_{response.status_code}"
                return False

            print_success(f"HTTP {response.status_code} - Page loaded")

            # Check for key elements in HTML
            html = response.text
            checks = {
                'Dashboard title': r'<h1[^>]*>.*Dashboard.*</h1>',
                'Account Overview section': r'Account Overview',
                'Positions table': r'positions-table',
                'JavaScript dashboard.js': r'<script[^>]*src=["\'].*dashboard\.js',
                'CSS dashboard.css': r'<link[^>]*href=["\'].*dashboard\.css',
                'Meta viewport': r'<meta[^>]*name=["\']viewport'
            }

            print("\nVerifying page content:")
            import re
            all_present = True
            for check_name, pattern in checks.items():
                if re.search(pattern, html, re.IGNORECASE):
                    print_success(f"  {check_name}: present")
                else:
                    print_error(f"  {check_name}: MISSING")
                    all_present = False

            self.results['frontend'] = "complete" if all_present else "incomplete"
            return all_present

        except requests.exceptions.ConnectionError:
            print_error("Connection refused - Frontend not accessible")
            self.results['frontend'] = "connection_refused"
            return False
        except Exception as e:
            print_error(f"Error: {e}")
            self.results['frontend'] = "error"
            return False

    def stop_dashboard(self):
        """Stop the dashboard service"""
        print_header("Stopping Dashboard")

        if self.dashboard_process is None:
            print_info("Dashboard process not running")
            return

        try:
            print("Sending SIGTERM to dashboard process...")
            self.dashboard_process.send_signal(signal.SIGTERM)

            # Wait for graceful shutdown
            try:
                self.dashboard_process.wait(timeout=10)
                print_success("Dashboard stopped gracefully")
            except subprocess.TimeoutExpired:
                print_warning("Dashboard did not stop in time - forcing SIGKILL")
                self.dashboard_process.kill()
                self.dashboard_process.wait()
                print_warning("Dashboard force-killed")

        except Exception as e:
            print_error(f"Error stopping dashboard: {e}")

    def print_summary(self):
        """Print verification summary"""
        print_header("VERIFICATION SUMMARY")

        # Group results by category
        categories = {
            'MT5 Connection': ['mt5_module', 'mt5_connection'],
            'Dashboard Files': ['dashboard_files'],
            'Dashboard Start': ['dashboard_start'],
            'API Endpoints': ['api_endpoints', 'api_/api_health', 'api_/api_account',
                            'api_/api_positions', 'api_/api_compliance'],
            'State Persistence': ['state_file'],
            'Data Refresh': ['data_refresh'],
            'Frontend': ['frontend']
        }

        total_checks = 0
        passed_checks = 0

        for category, keys in categories.items():
            print(f"\n{category}:")
            for key in keys:
                if key in self.results:
                    total_checks += 1
                    result = self.results[key]
                    if result == "success" or result == "complete" or result == "refreshing":
                        print_success(f"  {key}: {result}")
                        passed_checks += 1
                    elif result == "skipped":
                        print_warning(f"  {key}: {result}")
                    else:
                        print_error(f"  {key}: {result}")

        print(f"\n{'='*70}")
        print(f"Total: {passed_checks}/{total_checks} checks passed")
        print(f"{'='*70}\n")

        # Save results to file
        results_file = Path(__file__).parent / "verification_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'results': self.results
            }, f, indent=2)
        print(f"Results saved to: {results_file}")

    def run_all(self):
        """Run all verification steps"""
        print(f"{Colors.BOLD}Real-Time Strategy Monitoring Dashboard{Colors.END}")
        print(f"{Colors.BOLD}End-to-End Verification{Colors.END}")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            # Step 1: Check MT5 connection
            self.verify_mt5_connection()

            # Step 2: Verify dashboard files
            if not self.verify_dashboard_files():
                print_error("Dashboard files incomplete - aborting verification")
                return False

            # Step 3: Start dashboard
            if not self.start_dashboard():
                print_error("Failed to start dashboard - aborting verification")
                return False

            # Step 4: Test API endpoints
            self.verify_api_endpoints()

            # Step 5: Verify state file
            self.verify_state_file()

            # Step 6: Verify data refresh
            self.verify_data_refresh()

            # Step 7: Verify frontend
            self.verify_frontend()

            return True

        except KeyboardInterrupt:
            print_warning("\nVerification interrupted by user")
            return False
        finally:
            # Always stop dashboard and print summary
            self.stop_dashboard()
            self.print_summary()

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='End-to-end verification for dashboard',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dashboard/verify_e2e.py              # Full verification
  python dashboard/verify_e2e.py --skip-mt5   # Skip MT5 connection test
  python dashboard/verify_e2e.py --verbose    # Show detailed output
        """
    )

    parser.add_argument(
        '--skip-mt5',
        action='store_true',
        help='Skip MT5 connection test (useful for testing without MT5 terminal)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show detailed verbose output'
    )

    args = parser.parse_args()

    verifier = E2EVerifier(skip_mt5=args.skip_mt5, verbose=args.verbose)
    success = verifier.run_all()

    return 0 if success else 1

if __name__ == '__main__':
    sys.exit(main())
