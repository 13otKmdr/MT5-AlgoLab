#!/usr/bin/env python3
"""
Script to review all open PRs and identify comments needing attention
"""
import subprocess
import json

# List of open PRs
prs = [71, 70, 69, 68, 67, 66, 65, 60]

print("=" * 80)
print("PULL REQUEST REVIEW SUMMARY")
print("=" * 80)

for pr in prs:
    print(f"\n{'=' * 80}")
    print(f"PR #{pr}")
    print('=' * 80)
    
    # Get PR details
    result = subprocess.run(
        ['gh', 'pr', 'view', str(pr), '--json', 'title,state,reviewDecision'],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"Error fetching PR #{pr}: {result.stderr}")
        continue
        
    pr_data = json.loads(result.stdout)
    print(f"Title: {pr_data['title']}")
    print(f"State: {pr_data['state']}")
    print(f"Review Decision: {pr_data.get('reviewDecision', 'None')}")
    
    # Get PR comments
    result = subprocess.run(
        ['gh', 'pr', 'view', str(pr), '--json', 'comments,body'],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        comments_data = json.loads(result.stdout)
        comments = comments_data.get('comments', [])
        
        # Filter out bot comments
        user_comments = [c for c in comments if c['author']['login'] not in 
                        ['google-labs-jules', 'gemini-code-assist']]
        
        if user_comments:
            print(f"\nUser Comments ({len(user_comments)}):")
            for i, comment in enumerate(user_comments, 1):
                author = comment['author']['login']
                body = comment['body'][:200]  # Truncate long comments
                print(f"  {i}. [{author}]: {body}...")
        else:
            print("\nNo user comments (bot comments filtered out)")
    
    # Get reviews
    result = subprocess.run(
        ['gh', 'pr', 'view', str(pr), '--json', 'reviews'],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        reviews_data = json.loads(result.stdout)
        reviews = reviews_data.get('reviews', [])
        
        # Filter out bot reviews
        user_reviews = [r for r in reviews if r['author']['login'] not in 
                       ['google-labs-jules', 'gemini-code-assist']]
        
        if user_reviews:
            print(f"\nUser Reviews ({len(user_reviews)}):")
            for i, review in enumerate(user_reviews, 1):
                author = review['author']['login']
                state = review['state']
                body = review.get('body', '')[:200]
                print(f"  {i}. [{author}] - {state}")
                if body:
                    print(f"     {body}...")
        else:
            print("\nNo user reviews (bot reviews filtered out)")
    
    print()

print("\n" + "=" * 80)
print("END OF REVIEW")
print("=" * 80)
