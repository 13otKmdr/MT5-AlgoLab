#!/usr/bin/env python3
"""
Fast Git History Secret Scanner
Uses git grep to efficiently search git history for secrets.
"""

import subprocess
import sys
import re
from datetime import datetime

# Secret patterns to search for
SECRET_PATTERNS = {
    'GitHub Token': r'gho_[A-Za-z0-9]{36}',
    'GitHub OAuth': r'github_pat_[A-Za-z0-9_]{82}',
    'OpenAI API Key': r'sk-proj-[A-Za-z0-9_-]{48}',
    'OpenAI Key (legacy)': r'sk-[A-Za-z0-9]{48}',
    'AWS Access Key': r'AKIA[0-9A-Z]{16}',
    'API Key (generic)': r'api[_-]?key["\']?\s*[:=]\s*["\']?[A-Za-z0-9_\-]{20,}',
    'Password in URL': r'[a-zA-Z][a-zA-Z0-9+.-]+://[^:\s]+:[^@\s]+@',
    'Private Key': r'-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----',
    'Bearer Token': r'Bearer\s+[A-Za-z0-9_\-\.]{20,}',
}


def run_command(cmd):
    """Run command and return output."""
    try:
        result = subprocess.run(
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=120
        )
        return result.stdout, result.returncode
    except subprocess.TimeoutExpired:
        print(f"Command timed out: {cmd}")
        return "", 1
    except Exception as e:
        return "", 1


def main():
    """Main scanning function."""
    print("=" * 80)
    print("Fast Git History Secret Scanner")
    print("=" * 80)
    print(f"Scan started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Check if we're in a git repository
    stdout, _ = run_command('git rev-parse --git-dir')
    if not stdout:
        print("ERROR: Not in a git repository")
        sys.exit(1)

    print("Scanning git history for secrets...\n")

    all_findings = []

    # Scan for each pattern
    for secret_type, pattern in SECRET_PATTERNS.items():
        print(f"Scanning for {secret_type}...")

        # Use git grep to search all commits
        # -E: extended regex
        # -i: case insensitive
        # --all: search all branches
        cmd = f'git grep -Ei "{pattern}" --all'
        stdout, returncode = run_command(cmd)

        if stdout and returncode == 0:
            # Parse the output
            for line in stdout.split('\n'):
                if line.strip():
                    # Format: commit:file:content
                    parts = line.split(':', 2)
                    if len(parts) >= 3:
                        commit_hash = parts[0]
                        file_path = parts[1]
                        content = parts[2]

                        # Mask the secret value
                        match = re.search(pattern, content, re.IGNORECASE)
                        if match:
                            matched_text = match.group(0)
                            if len(matched_text) > 30:
                                masked = matched_text[:15] + '...' + matched_text[-15:]
                            else:
                                masked = '*' * len(matched_text)

                            all_findings.append({
                                'secret_type': secret_type,
                                'commit': commit_hash[:8],
                                'file': file_path,
                                'matched_pattern': masked,
                                'context': content[:100] + '...' if len(content) > 100 else content
                            })

        print(f"  Found {len([f for f in all_findings if f['secret_type'] == secret_type])} matches")

    # Report results
    print("\n" + "=" * 80)
    print("SCAN RESULTS")
    print("=" * 80)

    if all_findings:
        print(f"\n⚠️  FOUND {len(all_findings)} POTENTIAL SECRET(S)\n")
        print("-" * 80)

        # Group by secret type
        by_type = {}
        for finding in all_findings:
            secret_type = finding['secret_type']
            if secret_type not in by_type:
                by_type[secret_type] = []
            by_type[secret_type].append(finding)

        for secret_type, findings in by_type.items():
            print(f"\n🔍 {secret_type}: {len(findings)} occurrence(s)")
            print("-" * 40)
            for finding in findings[:10]:  # Show first 10
                print(f"  Commit: {finding['commit']}")
                print(f"  File: {finding['file']}")
                print(f"  Pattern: {finding['matched_pattern']}")
                print(f"  Context: {finding['context']}")
                print()
            if len(findings) > 10:
                print(f"  ... and {len(findings) - 10} more")
    else:
        print("\n✅ NO SECRETS DETECTED")
        print("\nGit history appears to be clean of common secret patterns.")

    print("\n" + "=" * 80)
    print(f"Scan completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total findings: {len(all_findings)}")
    print("=" * 80)

    return len(all_findings)


if __name__ == '__main__':
    finding_count = main()
    sys.exit(0 if finding_count == 0 else 1)
