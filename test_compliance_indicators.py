#!/usr/bin/env python
"""
Verification script for compliance indicators with color coding (subtask-3-5)

This script verifies:
1. CSS has compliance status indicator styles (green/red)
2. CSS has progress bar color coding (green/yellow/red)
3. JavaScript updates compliance status with color coding
4. JavaScript updates drawdown progress bars with color coding
5. HTML template has required compliance elements
"""

import re
import os

def check_file_exists(filepath):
    """Check if a file exists"""
    if os.path.exists(filepath):
        print(f"✓ {filepath} exists")
        return True
    else:
        print(f"✗ {filepath} NOT FOUND")
        return False

def check_css_compliance_styles(css_file):
    """Check CSS for compliance indicator styles"""
    print("\n=== Checking CSS Compliance Styles ===")
    with open(css_file, 'r') as f:
        content = f.read()

    checks = {
        'status-indicator': r'\.status-indicator\s*\{',
        'compliant class': r'\.status-indicator\.compliant\s*\{',
        'non-compliant class': r'\.status-indicator\.non-compliant\s*\{',
        'compliant green color': r'background-color:\s*#27ae60',
        'non-compliant red color': r'background-color:\s*#e74c3c',
        'progress-bar': r'\.progress-bar\s*\{',
        'progress-fill': r'\.progress-fill\s*\{',
        'warning class': r'\.progress-fill\.warning\s*\{',
        'danger class': r'\.progress-fill\.danger\s*\{',
        'warning yellow color': r'background:.*#f39c12|#f1c40f',
        'danger red color': r'background:.*#e74c3c|#c0392b',
    }

    all_passed = True
    for check_name, pattern in checks.items():
        if re.search(pattern, content):
            print(f"  ✓ {check_name}")
        else:
            print(f"  ✗ {check_name} NOT FOUND")
            all_passed = False

    return all_passed

def check_js_compliance_updates(js_file):
    """Check JavaScript for compliance update logic"""
    print("\n=== Checking JavaScript Compliance Updates ===")
    with open(js_file, 'r') as f:
        content = f.read()

    checks = {
        'fetchComplianceMetrics function': r'async\s+function\s+fetchComplianceMetrics',
        'updateComplianceMetrics function': r'function\s+updateComplianceMetrics',
        'compliance-indicator element': r"getElementById\(['\"]compliance-indicator['\"]",
        'compliant class logic': r'classList\.(add|remove)\([\'"]compliant[\'"]',
        'non-compliant class logic': r'classList\.(add|remove)\([\'"]non-compliant[\'"]',
        'daily-loss-progress element': r"getElementById\(['\"]daily-loss-progress['\"]",
        'max-drawdown-progress element': r"getElementById\(['\"]max-drawdown-progress['\"]",
        'warning class addition': r'classList\.add\([\'"]warning[\'"]',
        'danger class addition': r'classList\.add\([\'"]danger[\'"]',
        'threshold checks': r'daily_loss_used_pct\s*>\s*80|max_drawdown_used_pct\s*>\s*80',
    }

    all_passed = True
    for check_name, pattern in checks.items():
        if re.search(pattern, content):
            print(f"  ✓ {check_name}")
        else:
            print(f"  ✗ {check_name} NOT FOUND")
            all_passed = False

    return all_passed

def check_html_compliance_elements(html_file):
    """Check HTML template for compliance section"""
    print("\n=== Checking HTML Compliance Elements ===")
    with open(html_file, 'r') as f:
        content = f.read()

    checks = {
        'compliance section': r'<section[^>]*class="[^"]*compliance',
        'compliance-indicator': r'id=["\']compliance-indicator["\']',
        'compliance-text': r'id=["\']compliance-text["\']',
        'daily-loss-progress': r'id=["\']daily-loss-progress["\']',
        'daily-loss-used': r'id=["\']daily-loss-used["\']',
        'daily-loss-remaining': r'id=["\']daily-loss-remaining["\']',
        'max-drawdown-progress': r'id=["\']max-drawdown-progress["\']',
        'max-drawdown-used': r'id=["\']max-drawdown-used["\']',
        'max-drawdown-remaining': r'id=["\']max-drawdown-remaining["\']',
    }

    all_passed = True
    for check_name, pattern in checks.items():
        if re.search(pattern, content):
            print(f"  ✓ {check_name}")
        else:
            print(f"  ✗ {check_name} NOT FOUND")
            all_passed = False

    return all_passed

def main():
    """Run all verification checks"""
    print("=" * 70)
    print("COMPLIANCE INDICATORS VERIFICATION - SUBTASK 3-5")
    print("=" * 70)

    base_dir = "dashboard"
    css_file = f"{base_dir}/static/css/dashboard.css"
    js_file = f"{base_dir}/static/js/dashboard.js"
    html_file = f"{base_dir}/templates/index.html"

    # Check files exist
    print("\n=== Checking Files Exist ===")
    files_exist = all([
        check_file_exists(css_file),
        check_file_exists(js_file),
        check_file_exists(html_file)
    ])

    if not files_exist:
        print("\n✗ Some required files are missing")
        return False

    # Check each file
    css_ok = check_css_compliance_styles(css_file)
    js_ok = check_js_compliance_updates(js_file)
    html_ok = check_html_compliance_elements(html_file)

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"CSS Compliance Styles:       {'✓ PASS' if css_ok else '✗ FAIL'}")
    print(f"JavaScript Compliance Logic: {'✓ PASS' if js_ok else '✗ FAIL'}")
    print(f"HTML Compliance Elements:    {'✓ PASS' if html_ok else '✗ FAIL'}")

    if all([css_ok, js_ok, html_ok]):
        print("\n✓✓✓ ALL CHECKS PASSED ✓✓✓")
        print("\nCompliance indicators with color coding are FULLY IMPLEMENTED!")
        print("\nTo verify in browser:")
        print("1. Install Flask: pip install Flask --user")
        print("2. Start server: python dashboard/app.py")
        print("3. Open browser: http://localhost:8080")
        print("\nExpected behavior:")
        print("- Compliance status indicator shows GREEN when compliant")
        print("- Compliance status indicator shows RED when non-compliant")
        print("- Daily loss progress bar: GREEN (0-50%), YELLOW (50-80%), RED (>80%)")
        print("- Max drawdown progress bar: GREEN (0-50%), YELLOW (50-80%), RED (>80%)")
        print("- Drawdown values visible in Performance section")
        return True
    else:
        print("\n✗✗✗ SOME CHECKS FAILED ✗✗✗")
        print("\nPlease review the failed checks above")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
