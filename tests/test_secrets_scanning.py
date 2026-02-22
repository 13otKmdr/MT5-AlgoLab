import sys
import unittest
import re
import os
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class TestSecretsScanning(unittest.TestCase):
    """Ensure no secrets are hardcoded in source code and proper safeguards are in place."""

    # Common secret patterns to detect
    # Note: Patterns are designed to avoid false positives from function calls
    API_KEY_PATTERNS = [
        (r'sk-[a-zA-Z0-9]{32,}', "OpenAI API key"),
        (r'sk-proj-[a-zA-Z0-9-]{40,}', "OpenAI project API key"),
        (r'gho_[a-zA-Z0-9]{32,}', "GitHub OAuth token"),
        (r'ghp_[a-zA-Z0-9]{36,}', "GitHub personal access token"),
        (r'ghu_[a-zA-Z0-9]{36,}', "GitHub user token"),
        (r'ghs_[a-zA-Z0-9]{36,}', "GitHub server token"),
        (r'ghr_[a-zA-Z0-9]{36,}', "GitHub refresh token"),
        (r'AKIA[0-9A-Z]{16}', "AWS Access Key ID"),
        (r'AIza[0-9A-Za-z\\-_]{35}', "Google API key"),
        (r'xox[baprs]-[0-9]{12}-[0-9]{12}-[0-9a-zA-Z]{24}', "Slack token"),
        (r'pk_live_[a-zA-Z0-9]{24,}', "Stripe live key"),
        (r'pk_test_[a-zA-Z0-9]{24,}', "Stripe test key"),
        (r'Bearer\s+[a-zA-Z0-9_\-\.~\+\/]+=', "Bearer token"),
        # Only match quoted strings for assignments to avoid function calls
        (r'api[_-]?key\s*=\s*["\'][a-zA-Z0-9_\-]{20,}["\']', "Generic API key assignment"),
        (r'secret[_-]?key\s*=\s*["\'][a-zA-Z0-9_\-]{20,}["\']', "Generic secret key assignment"),
        (r'password\s*=\s*["\'][^"\']{8,}["\']', "Hardcoded password"),
        (r'token\s*=\s*["\'][a-zA-Z0-9_\-]{20,}["\']', "Hardcoded token"),
    ]

    def test_no_api_keys_in_python_files(self):
        """Check for common API key patterns in Python files."""
        violations = []

        for root, dirs, files in os.walk(str(PROJECT_ROOT)):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if d not in [
                '.git', '__pycache__', '.venv', 'venv', 'env',
                'node_modules', '.pytest_cache', '.mypy_cache',
                'build', 'dist', '.eggs', '*.egg-info',
                'archive', '.auto-claude'
            ]]

            for file in files:
                if not file.endswith('.py'):
                    continue

                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        for pattern, description in self.API_KEY_PATTERNS:
                            matches = re.finditer(pattern, content, re.IGNORECASE)
                            for match in matches:
                                # Get line number
                                line_num = content[:match.start()].count('\n') + 1
                                # Get the matching text (truncated)
                                matched_text = match.group(0)[:20] + '...' if len(match.group(0)) > 20 else match.group(0)
                                violations.append(
                                    f"  {filepath}:{line_num} - Found {description}: {matched_text}"
                                )
                except (UnicodeDecodeError, PermissionError):
                    # Skip files that can't be read
                    continue

        if violations:
            self.fail(f"Found potential API keys or secrets:\n" + "\n".join(violations))

    def test_env_file_in_gitignore(self):
        """Verify .env files are excluded from git."""
        gitignore_path = PROJECT_ROOT / '.gitignore'

        if not gitignore_path.exists():
            self.fail(".gitignore file does not exist")

        with open(gitignore_path, 'r') as f:
            gitignore_content = f.read()

        # Check for core .env pattern (required)
        if '.env' not in gitignore_content:
            self.fail(".gitignore must exclude .env files")

        # Also check for .auto-claude/ directory exclusion
        if '.auto-claude/' not in gitignore_content and '.auto-claude' not in gitignore_content:
            self.fail(".gitignore must exclude .auto-claude/ directory")

    def test_no_pem_or_key_files_in_repo(self):
        """Verify no .pem or .key files are tracked in the repository."""
        violations = []

        for root, dirs, files in os.walk(str(PROJECT_ROOT)):
            # Skip .git and .venv directories
            dirs[:] = [d for d in dirs if d not in ['.git', '.venv', 'venv', 'node_modules']]

            for file in files:
                if file.endswith(('.pem', '.key', '.cert', '.crt')):
                    filepath = os.path.join(root, file)
                    violations.append(f"  {filepath}")

        if violations:
            self.fail(
                f"Found certificate or key files that should not be in the repository:\n"
                + "\n".join(violations)
            )

    def test_env_example_exists(self):
        """Verify .env.example template files exist for .env files."""
        # Check root .env.example
        root_env_example = PROJECT_ROOT / '.env.example'
        if not root_env_example.exists():
            self.fail("Root .env.example template file does not exist")

        # Check .auto-claude/.env.example
        auto_claude_env_example = PROJECT_ROOT / '.auto-claude' / '.env.example'
        if not auto_claude_env_example.exists():
            self.fail(".auto-claude/.env.example template file does not exist")

    def test_no_actual_env_files_committed(self):
        """Verify actual .env files are not present (they should be gitignored)."""
        # This test ensures .env files aren't accidentally committed
        env_files = [
            PROJECT_ROOT / '.env',
            PROJECT_ROOT / '.auto-claude' / '.env',
            PROJECT_ROOT / '.env.local',
            PROJECT_ROOT / '.auto-claude' / '.env.local',
        ]

        found_env_files = [str(f.relative_to(PROJECT_ROOT)) for f in env_files if f.exists()]

        if found_env_files:
            # This is a warning - these files might exist locally but shouldn't be in git
            # We'll just log them, not fail the test
            print(f"\n  WARNING: Found .env files (should not be committed): {', '.join(found_env_files)}")

    def test_no_credentials_json_files(self):
        """Verify no credentials.json or secrets.json files are tracked."""
        violations = []

        for root, dirs, files in os.walk(str(PROJECT_ROOT)):
            # Skip .git and .auto-claude directories (may have local configs)
            dirs[:] = [d for d in dirs if d not in ['.git', '.auto-claude']]

            for file in files:
                if file in ['credentials.json', 'secrets.json', 'service-account.json']:
                    filepath = os.path.join(root, file)
                    violations.append(f"  {filepath}")

        if violations:
            self.fail(
                f"Found credentials or secrets files that should not be in the repository:\n"
                + "\n".join(violations)
            )

    def test_pre_commit_config_exists(self):
        """Verify .pre-commit-config.yaml exists for automated secrets detection."""
        pre_commit_path = PROJECT_ROOT / '.pre-commit-config.yaml'

        if not pre_commit_path.exists():
            self.fail(
                ".pre-commit-config.yaml does not exist. "
                "Pre-commit hooks are recommended for automated secret detection."
            )

    def test_pre_commit_has_secret_detection(self):
        """Verify pre-commit config includes secret detection hooks."""
        pre_commit_path = PROJECT_ROOT / '.pre-commit-config.yaml'

        if not pre_commit_path.exists():
            self.skipTest(".pre-commit-config.yaml does not exist")

        with open(pre_commit_path, 'r') as f:
            config_content = f.read()

        # Check for common secret detection tools
        secret_tools = ['trufflehog', 'detect-secrets']
        found_tools = [tool for tool in secret_tools if tool in config_content]

        if not found_tools:
            self.fail(
                f".pre-commit-config.yaml does not include secret detection hooks. "
                f"Consider adding: {', '.join(secret_tools)}"
            )

    def test_ci_workflow_has_secret_scanning(self):
        """Verify GitHub Actions CI workflow includes secrets scanning."""
        ci_workflow_path = PROJECT_ROOT / '.github' / 'workflows' / 'ci.yml'

        if not ci_workflow_path.exists():
            self.skipTest(".github/workflows/ci.yml does not exist")

        with open(ci_workflow_path, 'r') as f:
            workflow_content = f.read()

        # Check for secrets scanning
        if 'trufflehog' not in workflow_content.lower():
            self.fail(
                "CI workflow does not include trufflehog secrets scanning. "
                "Add secrets scanning step to prevent secret commits."
            )


if __name__ == '__main__':
    unittest.main()
