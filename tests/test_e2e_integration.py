"""
End-to-End Integration Verification Script
============================================

This script verifies all integration points for the web-based discovery interface
without requiring the server to be running. It validates:
- Backend API structure
- Frontend-backend integration
- WebSocket endpoint configuration
- Export functionality
- Data flow between components
"""

import sys
import ast
import json
from pathlib import Path
from typing import Dict, List, Any

# Colors for output
class Colors:
    GREEN = '\033[0;32m'
    RED = '\033[0;31m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'

def print_header(msg: str):
    print(f"\n{Colors.BLUE}{'='*70}{Colors.NC}")
    print(f"{Colors.BLUE}{msg}{Colors.NC}")
    print(f"{Colors.BLUE}{'='*70}{Colors.NC}\n")

def print_success(msg: str):
    print(f"{Colors.GREEN}✓ {msg}{Colors.NC}")

def print_error(msg: str):
    print(f"{Colors.RED}✗ {msg}{Colors.NC}")

def print_warning(msg: str):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.NC}")

def print_info(msg: str):
    print(f"  {msg}")

class E2EVerifier:
    """End-to-end integration verifier"""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.web_dir = project_root / "web"
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.checks_passed = 0
        self.checks_failed = 0

    def verify_file_exists(self, path: Path, description: str) -> bool:
        """Verify a file exists"""
        if path.exists():
            print_success(f"{description}: {path}")
            self.checks_passed += 1
            return True
        else:
            print_error(f"{description} NOT FOUND: {path}")
            self.errors.append(f"Missing file: {path}")
            self.checks_failed += 1
            return False

    def verify_python_syntax(self, path: Path) -> bool:
        """Verify Python file has valid syntax"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                ast.parse(f.read())
            print_success(f"Valid Python syntax: {path.name}")
            self.checks_passed += 1
            return True
        except SyntaxError as e:
            print_error(f"Syntax error in {path.name}: {e}")
            self.errors.append(f"Syntax error in {path}: {e}")
            self.checks_failed += 1
            return False

    def verify_backend_structure(self) -> bool:
        """Verify backend file structure"""
        print_header("VERIFYING BACKEND STRUCTURE")

        all_ok = True

        # Main application
        if not self.verify_file_exists(self.web_dir / "main.py", "FastAPI main app"):
            all_ok = False
        if not self.verify_python_syntax(self.web_dir / "main.py"):
            all_ok = False

        # API modules
        api_dir = self.web_dir / "api"
        for api_file in ["__init__.py", "discovery.py", "results.py"]:
            path = api_dir / api_file
            if not self.verify_file_exists(path, f"API module: {api_file}"):
                all_ok = False
            elif not self.verify_python_syntax(path):
                all_ok = False

        # Service modules
        svc_dir = self.web_dir / "services"
        for svc_file in ["__init__.py", "discovery_runner.py", "progress_monitor.py", "results_service.py"]:
            path = svc_dir / svc_file
            if not self.verify_file_exists(path, f"Service module: {svc_file}"):
                all_ok = False
            elif not self.verify_python_syntax(path):
                all_ok = False

        # Model modules
        model_dir = self.web_dir / "models"
        for model_file in ["__init__.py", "discovery_config.py"]:
            path = model_dir / model_file
            if not self.verify_file_exists(path, f"Model module: {model_file}"):
                all_ok = False
            elif not self.verify_python_syntax(path):
                all_ok = False

        return all_ok

    def verify_frontend_structure(self) -> bool:
        """Verify frontend file structure"""
        print_header("VERIFYING FRONTEND STRUCTURE")

        all_ok = True

        # HTML templates
        templates_dir = self.web_dir / "templates"
        if not self.verify_file_exists(templates_dir / "index.html", "HTML template"):
            all_ok = False

        # CSS
        css_dir = self.web_dir / "static" / "css"
        if not self.verify_file_exists(css_dir / "styles.css", "CSS stylesheet"):
            all_ok = False

        # JavaScript modules
        js_dir = self.web_dir / "static" / "js"
        for js_file in ["app.js", "discovery.js", "progress.js", "results.js"]:
            path = js_dir / js_file
            if not self.verify_file_exists(path, f"JavaScript module: {js_file}"):
                all_ok = False

        return all_ok

    def verify_html_script_references(self) -> bool:
        """Verify HTML references correct JavaScript files"""
        print_header("VERIFYING HTML SCRIPT REFERENCES")

        html_path = self.web_dir / "templates" / "index.html"
        if not html_path.exists():
            print_error("index.html not found")
            return False

        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        all_ok = True
        expected_scripts = [
            "/static/js/app.js",
            "/static/js/discovery.js",
            "/static/js/progress.js",
            "/static/js/results.js"
        ]

        for script in expected_scripts:
            if script in html_content:
                print_success(f"Script reference found: {script}")
                self.checks_passed += 1
            else:
                print_error(f"Script reference NOT found: {script}")
                self.errors.append(f"Missing script reference: {script}")
                self.checks_failed += 1
                all_ok = False

        # Verify CSS reference
        if "/static/css/styles.css" in html_content:
            print_success("CSS stylesheet reference found")
            self.checks_passed += 1
        else:
            print_error("CSS stylesheet reference NOT found")
            self.errors.append("Missing CSS reference")
            self.checks_failed += 1
            all_ok = False

        return all_ok

    def verify_api_endpoints(self) -> bool:
        """Verify API endpoints are defined"""
        print_header("VERIFYING API ENDPOINTS")

        all_ok = True

        # Check discovery API
        discovery_api = self.web_dir / "api" / "discovery.py"
        if not discovery_api.exists():
            print_error("discovery.py not found")
            return False

        with open(discovery_api, 'r', encoding='utf-8') as f:
            content = f.read()

        expected_endpoints = [
            ('POST', '"/launch"'),
            ('GET', '"/status/{run_id}"'),
            ('GET', '"/runs"'),
            ('GET', '"/output/{run_id}"'),
            ('DELETE', '"/runs/{run_id}"'),
            ('GET', '"/progress/{run_id}"'),
        ]

        for method, path in expected_endpoints:
            # Check if router decorator exists (path doesn't include /api/discovery prefix)
            if f'@router.{method.lower()}({path})' in content:
                print_success(f"Discovery API endpoint: {method} /api/discovery{path[1:-1]}")
                self.checks_passed += 1
            else:
                print_error(f"Discovery API endpoint NOT found: {method} /api/discovery{path[1:-1]}")
                self.errors.append(f"Missing endpoint: {method} /api/discovery{path[1:-1]}")
                self.checks_failed += 1
                all_ok = False

        # Check results API
        results_api = self.web_dir / "api" / "results.py"
        if not results_api.exists():
            print_error("results.py not found")
            return False

        with open(results_api, 'r', encoding='utf-8') as f:
            content = f.read()

        expected_results_endpoints = [
            ('GET', '"/"'),
            ('GET', '"/summary"'),
            ('GET', '"/filters"'),
            ('GET', '"/top"'),
            ('GET', '"/export/json"'),
            ('GET', '"/export/csv"'),
            ('GET', '"/{strategy_id}"'),
            ('GET', '"/{strategy_id}/trades"'),
        ]

        for method, path in expected_results_endpoints:
            # Check if router decorator exists (path doesn't include /api/results prefix)
            if f'@router.{method.lower()}({path})' in content:
                print_success(f"Results API endpoint: {method} /api/results{path[1:-1]}")
                self.checks_passed += 1
            else:
                print_error(f"Results API endpoint NOT found: {method} /api/results{path[1:-1]}")
                self.errors.append(f"Missing endpoint: {method} /api/results{path[1:-1]}")
                self.checks_failed += 1
                all_ok = False

        return all_ok

    def verify_websocket_endpoint(self) -> bool:
        """Verify WebSocket endpoint is configured"""
        print_header("VERIFYING WEBSOCKET ENDPOINT")

        main_py = self.web_dir / "main.py"
        if not main_py.exists():
            print_error("main.py not found")
            return False

        with open(main_py, 'r', encoding='utf-8') as f:
            content = f.read()

        all_ok = True

        # Check WebSocket decorator
        if '@app.websocket("/ws/progress")' in content:
            print_success("WebSocket endpoint defined: /ws/progress")
            self.checks_passed += 1
        else:
            print_error("WebSocket endpoint NOT found: /ws/progress")
            self.errors.append("Missing WebSocket endpoint")
            self.checks_failed += 1
            all_ok = False

        # Check ProgressMonitor integration
        if 'from web.services.progress_monitor import ProgressMonitor' in content:
            print_success("ProgressMonitor imported in main.py")
            self.checks_passed += 1
        else:
            print_error("ProgressMonitor NOT imported in main.py")
            self.errors.append("Missing ProgressMonitor import")
            self.checks_failed += 1
            all_ok = False

        # Check singleton function
        if 'def get_progress_monitor()' in content:
            print_success("ProgressMonitor singleton function defined")
            self.checks_passed += 1
        else:
            print_error("ProgressMonitor singleton function NOT found")
            self.errors.append("Missing get_progress_monitor() function")
            self.checks_failed += 1
            all_ok = False

        return all_ok

    def verify_javascript_integration(self) -> bool:
        """Verify JavaScript modules integration"""
        print_header("VERIFYING JAVASCRIPT INTEGRATION")

        all_ok = True
        js_dir = self.web_dir / "static" / "js"

        # Check discovery.js
        discovery_js = js_dir / "discovery.js"
        if discovery_js.exists():
            with open(discovery_js, 'r', encoding='utf-8') as f:
                content = f.read()

            checks = [
                ("DiscoveryForm class", "class DiscoveryForm"),
                ("Form submission handler", "handleSubmit"),
                ("API call to /api/discovery/launch", '/api/discovery/launch'),
                ("Event dispatch", "dispatchEvent"),
                ("discovery:launched event", "'discovery:launched'"),
            ]

            for desc, pattern in checks:
                if pattern in content:
                    print_success(f"discovery.js: {desc}")
                    self.checks_passed += 1
                else:
                    print_error(f"discovery.js: {desc} NOT found")
                    self.errors.append(f"Missing in discovery.js: {desc}")
                    self.checks_failed += 1
                    all_ok = False
        else:
            print_error("discovery.js not found")
            all_ok = False

        # Check progress.js
        progress_js = js_dir / "progress.js"
        if progress_js.exists():
            with open(progress_js, 'r', encoding='utf-8') as f:
                content = f.read()

            checks = [
                ("ProgressMonitor class", "class ProgressMonitor"),
                ("WebSocket connection", "new WebSocket"),
                ("Event listener for discovery:launched", "'discovery:launched'"),
                ("Progress update handling", "updateProgress"),
                ("DOM updates", "updateStageCards"),
            ]

            for desc, pattern in checks:
                if pattern in content:
                    print_success(f"progress.js: {desc}")
                    self.checks_passed += 1
                else:
                    print_error(f"progress.js: {desc} NOT found")
                    self.errors.append(f"Missing in progress.js: {desc}")
                    self.checks_failed += 1
                    all_ok = False
        else:
            print_error("progress.js not found")
            all_ok = False

        # Check results.js
        results_js = js_dir / "results.js"
        if results_js.exists():
            with open(results_js, 'r', encoding='utf-8') as f:
                content = f.read()

            checks = [
                ("ResultsManager class", "class ResultsManager"),
                ("Data fetching", "async fetchResults"),
                ("Filter system", "applyFilters"),
                ("Sorting functionality", "handleSort"),
                ("Pagination", "handlePageChange"),
                ("CSV export", "exportCsv"),
                ("JSON export", "exportJson"),
            ]

            for desc, pattern in checks:
                if pattern in content:
                    print_success(f"results.js: {desc}")
                    self.checks_passed += 1
                else:
                    print_error(f"results.js: {desc} NOT found")
                    self.errors.append(f"Missing in results.js: {desc}")
                    self.checks_failed += 1
                    all_ok = False
        else:
            print_error("results.js not found")
            all_ok = False

        return all_ok

    def verify_export_functionality(self) -> bool:
        """Verify export endpoints and frontend integration"""
        print_header("VERIFYING EXPORT FUNCTIONALITY")

        all_ok = True

        # Check backend export endpoints
        results_api = self.web_dir / "api" / "results.py"
        if results_api.exists():
            with open(results_api, 'r', encoding='utf-8') as f:
                content = f.read()

            if 'export_strategies_csv' in content:
                print_success("CSV export endpoint defined")
                self.checks_passed += 1
            else:
                print_error("CSV export endpoint NOT found")
                self.errors.append("Missing CSV export endpoint")
                self.checks_failed += 1
                all_ok = False

            if 'export_strategies_json' in content:
                print_success("JSON export endpoint defined")
                self.checks_passed += 1
            else:
                print_error("JSON export endpoint NOT found")
                self.errors.append("Missing JSON export endpoint")
                self.checks_failed += 1
                all_ok = False

        # Check frontend export buttons
        html_path = self.web_dir / "templates" / "index.html"
        if html_path.exists():
            with open(html_path, 'r', encoding='utf-8') as f:
                content = f.read()

            if 'export-csv' in content:
                print_success("CSV export button in HTML")
                self.checks_passed += 1
            else:
                print_error("CSV export button NOT found in HTML")
                self.errors.append("Missing CSV export button")
                self.checks_failed += 1
                all_ok = False

            if 'export-json' in content:
                print_success("JSON export button in HTML")
                self.checks_passed += 1
            else:
                print_error("JSON export button NOT found in HTML")
                self.errors.append("Missing JSON export button")
                self.checks_failed += 1
                all_ok = False

        return all_ok

    def verify_data_flow(self) -> bool:
        """Verify complete data flow from frontend to backend"""
        print_header("VERIFYING DATA FLOW INTEGRATION")

        all_ok = True

        # Check form submission -> API endpoint
        discovery_js = self.web_dir / "static" / "js" / "discovery.js"
        discovery_api = self.web_dir / "api" / "discovery.py"

        if discovery_js.exists() and discovery_api.exists():
            with open(discovery_js, 'r', encoding='utf-8') as f:
                js_content = f.read()
            with open(discovery_api, 'r', encoding='utf-8') as f:
                api_content = f.read()

            # Check if frontend sends correct request
            if "'/api/discovery/launch'" in js_content or '"/api/discovery/launch"' in js_content:
                print_success("Frontend calls /api/discovery/launch")
                self.checks_passed += 1
            else:
                print_error("Frontend does NOT call /api/discovery/launch")
                self.errors.append("Missing API call in frontend")
                self.checks_failed += 1
                all_ok = False

            # Check if backend accepts POST (router uses /launch, prefix added in main.py)
            if '@router.post("/launch")' in api_content:
                print_success("Backend accepts POST /api/discovery/launch")
                self.checks_passed += 1
            else:
                print_error("Backend does NOT accept POST /api/discovery/launch")
                self.errors.append("Missing POST endpoint in backend")
                self.checks_failed += 1
                all_ok = False

        # Check progress monitoring flow
        progress_js = self.web_dir / "static" / "js" / "progress.js"
        main_py = self.web_dir / "main.py"

        if progress_js.exists() and main_py.exists():
            with open(progress_js, 'r', encoding='utf-8') as f:
                js_content = f.read()
            with open(main_py, 'r', encoding='utf-8') as f:
                main_content = f.read()

            # Check WebSocket URL (may be constructed dynamically)
            if 'ws://' in js_content and '/ws/progress' in js_content:
                print_success("Progress.js connects to correct WebSocket URL")
                self.checks_passed += 1
            else:
                print_error("Progress.js does NOT use correct WebSocket URL")
                self.errors.append("Incorrect WebSocket URL in progress.js")
                self.checks_failed += 1
                all_ok = False

            # Check WebSocket endpoint
            if '@app.websocket("/ws/progress")' in main_content:
                print_success("main.py defines WebSocket endpoint")
                self.checks_passed += 1
            else:
                print_error("main.py does NOT define WebSocket endpoint")
                self.errors.append("Missing WebSocket endpoint in main.py")
                self.checks_failed += 1
                all_ok = False

        # Check results display flow
        results_js = self.web_dir / "static" / "js" / "results.js"
        results_api = self.web_dir / "api" / "results.py"

        if results_js.exists() and results_api.exists():
            with open(results_js, 'r', encoding='utf-8') as f:
                js_content = f.read()
            with open(results_api, 'r', encoding='utf-8') as f:
                api_content = f.read()

            # Check if frontend fetches results
            if "'/api/results'" in js_content or '"/api/results"' in js_content:
                print_success("Frontend fetches from /api/results")
                self.checks_passed += 1
            else:
                print_error("Frontend does NOT fetch from /api/results")
                self.errors.append("Missing results fetch in frontend")
                self.checks_failed += 1
                all_ok = False

            # Check if backend provides results endpoint (router uses /, prefix added in main.py)
            if '@router.get("/")' in api_content:
                print_success("Backend provides GET /api/results")
                self.checks_passed += 1
            else:
                print_error("Backend does NOT provide GET /api/results")
                self.errors.append("Missing results endpoint in backend")
                self.checks_failed += 1
                all_ok = False

        return all_ok

    def run_all_verifications(self) -> bool:
        """Run all verification checks"""
        print_header("MT5-ALGOLAB WEB INTERFACE - E2E INTEGRATION VERIFICATION")
        print_info("Project root: {}".format(self.project_root))
        print_info("Web directory: {}".format(self.web_dir))

        results = []

        # Run all verification checks
        results.append(self.verify_backend_structure())
        results.append(self.verify_frontend_structure())
        results.append(self.verify_html_script_references())
        results.append(self.verify_api_endpoints())
        results.append(self.verify_websocket_endpoint())
        results.append(self.verify_javascript_integration())
        results.append(self.verify_export_functionality())
        results.append(self.verify_data_flow())

        # Print summary
        print_header("VERIFICATION SUMMARY")
        total_checks = self.checks_passed + self.checks_failed
        success_rate = (self.checks_passed / total_checks * 100) if total_checks > 0 else 0

        print(f"Total checks: {total_checks}")
        print_success(f"Passed: {self.checks_passed} ({success_rate:.1f}%)")
        if self.checks_failed > 0:
            print_error(f"Failed: {self.checks_failed}")
        print()

        if self.errors:
            print_error("Errors found:")
            for error in self.errors:
                print_info(f"  - {error}")

        if self.warnings:
            print_warning("Warnings:")
            for warning in self.warnings:
                print_info(f"  - {warning}")

        all_ok = all(results)

        if all_ok:
            print_header("✓ ALL VERIFICATION CHECKS PASSED")
            print_info("The web interface is properly integrated and ready for testing.")
            print()
            print_info("To start the server, run:")
            print_info("  cd web && uvicorn main:app --reload --host 0.0.0.0 --port 8000")
            print()
            print_info("Then open your browser to: http://localhost:8000/")
        else:
            print_header("✗ VERIFICATION FAILED")
            print_error("Some integration checks failed. Please review the errors above.")

        return all_ok


def main():
    """Main entry point"""
    # Determine project root (this script is in tests/ directory)
    script_path = Path(__file__).resolve()
    project_root = script_path.parent.parent

    verifier = E2EVerifier(project_root)
    all_ok = verifier.run_all_verifications()

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
