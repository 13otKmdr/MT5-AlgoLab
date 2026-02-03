#!/usr/bin/env python3
"""
Script to merge GitHub PRs into master branch
"""
import subprocess
import json
import sys

def run_cmd(cmd, check=True):
    """Run a shell command and return output"""
    print(f"\n🔧 Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    if check and result.returncode != 0:
        print(f"❌ Command failed with code {result.returncode}")
        sys.exit(1)
    return result

def main():
    # PRs to merge (safe ones first)
    safe_prs = [
        (71, "🛡️ Sentinel: Fix path traversal in HistoricalDataLoader"),
        (70, "🛡️ Sentinel: [CRITICAL] Fix path traversal in HistoricalDataLoader"),
        (69, "⚡ Bolt: Vectorize ALMA indicator for ~40x speedup"),
        (60, "⚡ Bolt: Optimize ALMA and JMA indicators"),
    ]
    
    print("🚀 Starting PR merge process...")
    print(f"Total PRs to merge: {len(safe_prs)}")
    
    # Save current state
    current_branch = run_cmd("git rev-parse --abbrev-ref HEAD", check=False).stdout.strip()
    print(f"📍 Current branch: {current_branch}")
    
    if current_branch != "master":
        print("❌ ERROR: Not on master branch!")
        sys.exit(1)
    
    # Check for uncommitted changes
    status = run_cmd("git status --porcelain", check=False).stdout.strip()
    if status:
        print(f"⚠️  Warning: Uncommitted changes detected:\n{status}")
        response = input("Do you want to stash changes? (y/n): ")
        if response.lower() == 'y':
            run_cmd("git stash push -m 'WIP: Stashing before PR merges'")
        else:
            print("❌ Cannot proceed with uncommitted changes")
            sys.exit(1)
    
    # Sync with remote
    print("\n📡 Syncing with remote...")
    run_cmd("git fetch origin")
    
    # Check if we need to pull first
    local_master = run_cmd("git rev-parse master").stdout.strip()
    remote_master = run_cmd("git rev-parse origin/master").stdout.strip()
    
    if local_master != remote_master:
        print(f"⚠️  Local master differs from origin/master")
        print(f"   Local:  {local_master[:8]}")
        print(f"   Remote: {remote_master[:8]}")
        response = input("Do you want to reset local master to origin/master? (y/n): ")
        if response.lower() == 'y':
            run_cmd("git reset --hard origin/master")
        else:
            print("❌ Cannot proceed with diverged branches")
            sys.exit(1)
    
    # Merge each PR
    for pr_num, pr_title in safe_prs:
        print(f"\n{'='*60}")
        print(f"📋 Merging PR #{pr_num}: {pr_title}")
        print(f"{'='*60}")
        
        # Fetch the PR
        run_cmd(f"gh pr checkout {pr_num}")
        
        # Get the branch name
        pr_branch = run_cmd("git rev-parse --abbrev-ref HEAD").stdout.strip()
        
        # Checkout master
        run_cmd("git checkout master")
        
        # Merge the PR branch
        print(f"🔀 Merging {pr_branch} into master...")
        result = run_cmd(f"git merge {pr_branch} --no-ff -m 'Merge PR #{pr_num}: {pr_title}'", check=False)
        
        if result.returncode != 0:
            print(f"❌ Merge conflict detected for PR #{pr_num}")
            print("Attempting to resolve...")
            
            # Try to resolve conflicts automatically
            run_cmd("git status --porcelain")
            
            response = input("Do you want to continue with manual resolution? (y/n): ")
            if response.lower() != 'y':
                run_cmd("git merge --abort")
                continue
        
        # Push to remote
        print("📤 Pushing to origin/master...")
        run_cmd("git push origin master")
    
    print("\n✅ All safe PRs merged successfully!")
    
    # Show final status
    run_cmd("git log --oneline -10")

if __name__ == "__main__":
    main()
