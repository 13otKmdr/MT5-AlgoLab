# Secret Management

> [!WARNING]
> **CRITICAL SECURITY POLICY:** Secrets (API keys, tokens, passwords, credentials) must NEVER be hardcoded in source code or committed to version control. Violations of this policy are critical security vulnerabilities.

## Purpose

This directive establishes standard operating procedures for managing secrets in the MT5-AlgoLab codebase to prevent credential leakage and unauthorized access.

## What Constitutes a Secret

Any sensitive information that grants access to services or data, including:
- **API Keys:** OpenAI, Anthropic, GitHub, AWS, cloud services
- **OAuth Tokens:** GitHub personal access tokens, OAuth bearer tokens
- **Credentials:** Database passwords, MT5 account credentials
- **Private Keys:** SSH keys, cryptographic private keys
- **Webhook URLs:** Slack/Discord webhooks containing tokens
- **Configuration Secrets:** Any URL with embedded credentials

## Storage Requirements

### 1. Environment Variables (Preferred)

All secrets must be stored as environment variables, never in source code:

```python
# ✅ CORRECT - Load from environment
import os
api_key = os.getenv('OPENAI_API_KEY')
github_token = os.getenv('GITHUB_TOKEN')

# ❌ WRONG - Hardcoded
api_key = "sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
github_token = "gho_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

### 2. .env Files (Local Development)

For local development, use `.env` files:

```bash
# .auto-claude/.env
OPENAI_API_KEY=sk-proj-...
GITHUB_TOKEN=gho_...
MT5_LOGIN=12345678
MT5_PASSWORD=your_password
```

**Rules:**
- `.env` files must be listed in `.gitignore`
- Never commit `.env` files to version control
- Use `.env.example` templates (see below)

### 3. .env.example Templates

Provide example files showing required secrets without actual values:

```bash
# .auto-claude/.env.example
# Copy this file to .env and fill in your actual values
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxx
GITHUB_TOKEN=gho_xxxxxxxxxxxxxxxxxxxxxxxxxxx
MT5_LOGIN=your_account_number
MT5_PASSWORD=your_password
```

**Required:** Every `.env` file must have a corresponding `.env.example` template.

## Git Exclusion Patterns

### Required .gitignore Entries

```gitignore
# Environment files
.env
.env.local
.env.*.local

# Auto-claude environment
.auto-claude/.env
.auto-claude/.env.local

# Secret files
*.key
*.pem
secrets.txt
credentials.json
```

### Verify Exclusions

Before committing secrets, verify:

```bash
# Check if .env is ignored
git check-ignore -v .auto-claude/.env

# Should output: .gitignore:N:.auto-claude/.env
```

## Loading Environment Variables

### Python (python-dotenv)

```python
from dotenv import load_dotenv
import os

# Load .env from .auto-claude/
load_dotenv('.auto-claude/.env')

# Access secrets
api_key = os.getenv('OPENAI_API_KEY')
if not api_key:
    raise ValueError("OPENAI_API_KEY not found in environment")
```

### Shell Scripts

```bash
#!/bin/bash
# Load environment
set -a  # automatically export all variables
source .auto-claude/.env
set +a

# Use variables
curl -H "Authorization: token $GITHUB_TOKEN" https://api.github.com/user
```

## CI/CD Secret Management

### GitHub Actions

Use GitHub Secrets for CI/CD:

```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run tests
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          pytest
```

**Never** log or print secrets in CI output:

```python
# ❌ WRONG - Prints secret to logs
print(f"Using API key: {os.getenv('OPENAI_API_KEY')}")

# ✅ CORRECT - Redacts secret
api_key = os.getenv('OPENAI_API_KEY')
print(f"Using API key: {'*' * 10}{api_key[-4:] if api_key else 'NOT_SET'}")
```

## Pre-Commit Validation

### .pre-commit-config.yaml

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/semantic-release/semantic-release
    rev: v3.0.0
    hooks:
      - id: detect-secrets
        args: ['--baseline', '.secrets.baseline']
        exclude: package.lock.json

  - repo: https://github.com/Yelp/detect-secrets
    rev: v1.4.0
    hooks:
      - id: detect-secrets
        args: ['--baseline', '.secrets.baseline']
```

### Manual Secret Scanning

Before committing sensitive changes:

```bash
# Scan for secrets in git history
trufflehog filesystem --directory ./

# Scan current branch
git-secrets --scan

# Check for common patterns
grep -r "sk-" . --exclude-dir=node_modules
grep -r "gho_" . --exclude-dir=node_modules
grep -r "api_key\s*=" . --exclude-dir=node_modules
```

## Testing Requirements

### Secret Detection Tests

```python
# tests/test_secrets_scanning.py
import unittest
import re
import os

class TestSecretsScanning(unittest.TestCase):
    """Ensure no secrets are hardcoded in source code."""

    def test_no_api_keys_in_python_files(self):
        """Check for common API key patterns in Python files."""
        api_key_patterns = [
            r'sk-[a-zA-Z0-9]{32,}',  # OpenAI
            r'gho_[a-zA-Z0-9]{32,}',  # GitHub OAuth
            r'AKIA[0-9A-Z]{16}',      # AWS Access Key
        ]

        for root, dirs, files in os.walk('.'):
            # Skip virtual environments and cache
            dirs[:] = [d for d in dirs if d not in ['.venv', '__pycache__', '.git']]

            for file in files:
                if not file.endswith('.py'):
                    continue

                filepath = os.path.join(root, file)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    for pattern in api_key_patterns:
                        matches = re.findall(pattern, content)
                        self.assertEqual(
                            len(matches), 0,
                            f"Found potential API key in {filepath}: {matches[0][:10]}..."
                        )

    def test_env_file_in_gitignore(self):
        """Verify .env files are excluded from git."""
        with open('.gitignore', 'r') as f:
            gitignore = f.read()
        self.assertIn('.env', gitignore)

if __name__ == '__main__':
    unittest.main()
```

## Rotation and Revocation

### When to Rotate Secrets

Rotate secrets immediately when:
- A secret is confirmed leaked in git history or logs
- A team member with access leaves the project
- A secret is exposed in a public repository or communication channel
- Security audit recommends rotation (annually at minimum)

### Rotation Procedure

1. **Revoke the compromised secret** in the service provider's console
2. **Generate a new secret** with strong entropy
3. **Update environment variables** in all deployment environments
4. **Update .env.example** if the secret format changed
5. **Verify all services** work with the new secret
6. **Document the rotation** in incident log

### Git History Cleanup

If secrets are leaked in git history:

```bash
# BFG Repo-Cleaner (faster for large repos)
bfg --replace-text passwords.txt  # passwords.txt lists patterns to remove
git reflog expire --expire=now --all
git gc --prune=now --aggressive

# Or git-filter-branch (slower but more control)
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch path/to/secret/file" \
  --prune-empty --tag-name-filter cat -- --all
```

**After cleanup:** Force push with caution and notify all team members to re-clone.

## Incident Response

### Secret Exposure Checklist

If a secret is discovered in code or logs:

- [ ] **Immediately revoke** the exposed secret
- [ ] **Generate new secret** and update all environments
- [ ] **Review git history** for additional exposures
- [ ] **Scan all branches** for the secret
- [ ] **Document the incident** (date, exposure scope, actions taken)
- [ ] **Add detection pattern** to pre-commit hooks
- [ ] **Team notification** if external access occurred
- [ ] **Monitor service logs** for unauthorized access

## Best Practices Summary

| Practice | Status |
|----------|--------|
| Use environment variables for all secrets | ✅ REQUIRED |
| .env files in .gitignore | ✅ REQUIRED |
| Provide .env.example templates | ✅ REQUIRED |
| Never log/print secrets | ✅ REQUIRED |
| Pre-commit secret detection | ✅ RECOMMENDED |
| CI/CD secret scanning | ✅ RECOMMENDED |
| Annual secret rotation | ✅ RECOMMENDED |
| Document secret exposure incidents | ✅ REQUIRED |

## Incident Log

### [DATE]: [Description]

**Issue:** [Brief description of secret exposure]

**Root Cause:** [How the secret was exposed]

**Actions Taken:**
- [ ] Secret revoked
- [ ] New secret generated
- [ ] Git history cleaned (if applicable)
- [ ] Pre-commit hooks updated
- [ ] Team notified

**Prevention:** [Steps taken to prevent recurrence]

---

**Version:** 1.0
**Owner:** MT5-AlgoLab Security Team
**Status:** ACTIVE
**Last Updated:** 2026-02-01
