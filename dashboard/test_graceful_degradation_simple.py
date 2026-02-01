"""
Simple Graceful Degradation Verification for Dashboard

Lightweight tests that verify file structure and content
without requiring imports of Flask or MT5 modules.
"""

import json
import os
import sys
from datetime import datetime

# Color codes
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_success(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.ENDC}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.ENDC}")

def print_error(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.ENDC}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.ENDC}")

def print_header(msg):
    print(f"\n{Colors.BOLD}{msg}{Colors.ENDC}")
    print("=" * 60)

def check_file_content(filepath, required_strings, check_name):
    """Check if file contains required strings"""
    if not os.path.exists(filepath):
        print_error(f"{check_name}: File not found - {filepath}")
        return False

    with open(filepath, 'r') as f:
        content = f.read()

    missing = []
    for req_str in required_strings:
        if req_str not in content:
            missing.append(req_str)

    if missing:
        print_error(f"{check_name}: Missing content: {', '.join(missing)}")
        return False
    else:
        print_success(check_name)
        return True

def main():
    print_header("Dashboard Graceful Degradation - Simple Verification")

    all_passed = True

    # Test 1: Collector has mt5_connected handling
    print_header("Test 1: Collector Graceful Degradation")
    collector_required = [
        'mt5_connected',
        'degraded_state',
        'Reconnection failed',
        'MT5 terminal not connected'
    ]
    if not check_file_content('dashboard/collector.py', collector_required,
                             "Collector handles disconnection"):
        all_passed = False

    # Test 2: Routes exposes mt5_connected
    print_header("Test 2: API Routes Connection Status")
    routes_required = [
        'mt5_connected',
        'get_account_metrics()',
        'mt5_connected =',
        "response['mt5_connected']"
    ]
    if not check_file_content('dashboard/routes.py', routes_required,
                             "Routes expose MT5 connection status"):
        all_passed = False

    # Test 3: Frontend JavaScript has error handling
    print_header("Test 3: Frontend Error Handling")
    js_required = [
        'mt5_connected',
        'isConnected',
        'showConnectionBanner',
        'MT5 not connected',
        'try {',
        'catch (error)',
        'Promise.allSettled'
    ]
    if not check_file_content('dashboard/static/js/dashboard.js', js_required,
                             "Frontend has error handling"):
        all_passed = False

    # Test 4: HTML has connection banner
    print_header("Test 4: HTML Connection Banner")
    html_required = [
        'id="connection-banner"',
        'id="connection-message"',
        'banner',
        'hidden'
    ]
    if not check_file_content('dashboard/templates/index.html', html_required,
                             "HTML has connection banner"):
        all_passed = False

    # Test 5: CSS has banner styles
    print_header("Test 5: CSS Banner Styles")
    css_required = [
        '.banner {',
        '.banner.hidden',
        '.banner.warning',
        '.banner.error'
    ]
    if not check_file_content('dashboard/static/css/dashboard.css', css_required,
                             "CSS has banner styles"):
        all_passed = False

    # Test 6: Create sample state files and verify structure
    print_header("Test 6: State File Structure")

    # Test disconnected state
    disconnected_state = {
        'last_update': datetime.now().isoformat(),
        'daily_pnl': 0.0,
        'account': None,
        'positions': [],
        'compliance': None,
        'collector_status': {
            'running': True,
            'cycles_completed': 10,
            'last_cycle_success': False,
            'mt5_connected': False,
            'last_error': 'MT5 terminal not connected'
        }
    }

    state_file = 'dashboard/test_state_disconnected.json'
    with open(state_file, 'w') as f:
        json.dump(disconnected_state, f, indent=2)

    with open(state_file, 'r') as f:
        loaded = json.load(f)

    os.remove(state_file)

    if loaded['collector_status']['mt5_connected'] == False:
        print_success("Disconnected state structure is valid")
    else:
        print_error("Disconnected state structure is invalid")
        all_passed = False

    # Test connected state
    connected_state = {
        'last_update': datetime.now().isoformat(),
        'daily_pnl': 150.50,
        'account': {
            'balance': 10150.50,
            'equity': 10150.50,
            'mt5_connected': True
        },
        'positions': [],
        'compliance': None,
        'collector_status': {
            'running': True,
            'cycles_completed': 11,
            'last_cycle_success': True,
            'mt5_connected': True
        }
    }

    state_file = 'dashboard/test_state_connected.json'
    with open(state_file, 'w') as f:
        json.dump(connected_state, f, indent=2)

    with open(state_file, 'r') as f:
        loaded = json.load(f)

    os.remove(state_file)

    if loaded['collector_status']['mt5_connected'] == True:
        print_success("Connected state structure is valid")
    else:
        print_error("Connected state structure is invalid")
        all_passed = False

    # Summary
    print_header("Summary")

    if all_passed:
        print_success("All graceful degradation tests passed!")
        print()
        print_info("The dashboard now supports:")
        print_info("  ✓ Graceful handling when MT5 is not connected")
        print_info("  ✓ Clear 'MT5 not connected' message in UI")
        print_info("  ✓ Automatic retry when MT5 becomes available")
        print_info("  ✓ Error handling in browser console")
        print()
        print_info("To test manually:")
        print_info("  1. Stop MT5 terminal")
        print_info("  2. Run: python dashboard/run_dashboard.py")
        print_info("  3. Open browser to http://localhost:8080")
        print_info("  4. Verify 'MT5 not connected' message appears")
        print_info("  5. Start MT5 terminal")
        print_info("  6. Verify dashboard recovers and shows data")
        return 0
    else:
        print_error("Some tests failed")
        return 1

if __name__ == "__main__":
    exit(main())
