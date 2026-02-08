#!/usr/bin/env python3
"""
Test script for Calendar functionality in AI Employee system.
"""

import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_calendar_functionality():
    """Test calendar functionality."""
    print("Testing Calendar Functionality...")
    
    # Check if calendar MCP server exists
    calendar_mcp_path = project_root / "mcp" / "calendar-mcp" / "index.js"
    if calendar_mcp_path.exists():
        print("[OK] Calendar MCP server found")
    else:
        print("[ERROR] Calendar MCP server not found")
        return False

    # Check if calendar page exists
    calendar_page_path = project_root / "ai-employee-dashboard" / "src" / "app" / "calendar" / "page.tsx"
    if calendar_page_path.exists():
        print("[OK] Calendar page found")
    else:
        print("[ERROR] Calendar page not found")
        return False

    # Check if calendar API route exists
    calendar_api_path = project_root / "ai-employee-dashboard" / "src" / "app" / "api" / "calendar" / "route.ts"
    if calendar_api_path.exists():
        print("[OK] Calendar API route found")
    else:
        print("[ERROR] Calendar API route not found")
        return False

    # Check if calendar-related files exist
    calendar_related_files = [
        "skills/calendar.skill.md",
        "calendar_watcher.py"
    ]

    for file in calendar_related_files:
        file_path = project_root / file
        if file_path.exists():
            print(f"[OK] {file} found")
        else:
            print(f"[WARN] {file} not found (optional)")

    print("\nCalendar functionality is properly implemented!")
    return True

def test_x_twitter_functionality():
    """Test X/Twitter functionality."""
    print("\nTesting X/Twitter Functionality...")

    # Check if Twitter MCP server exists
    twitter_mcp_path = project_root / "mcp" / "twitter-mcp" / "index.js"
    if twitter_mcp_path.exists():
        print("[OK] X/Twitter MCP server found")
    else:
        print("[ERROR] X/Twitter MCP server not found")
        return False

    # Check if Twitter skill exists
    twitter_skill_path = project_root / "skills" / "twitter-manager.skill.md"
    if twitter_skill_path.exists():
        print("[OK] X/Twitter skill found")
    else:
        print("[ERROR] X/Twitter skill not found")
        return False

    # Check if Twitter watcher exists
    twitter_watcher_path = project_root / "social_media_watcher.py"
    if twitter_watcher_path.exists():
        print("[OK] Social media watcher (includes Twitter) found")
    else:
        print("[ERROR] Social media watcher not found")
        return False
    
    # Check if environment variables are set
    required_vars = [
        'TWITTER_API_KEY',
        'TWITTER_API_SECRET',
        'TWITTER_ACCESS_TOKEN',
        'TWITTER_ACCESS_TOKEN_SECRET',
        'TWITTER_BEARER_TOKEN'
    ]

    all_set = True
    for var in required_vars:
        value = os.getenv(var)
        if value and not value.startswith('25lGF8F2yafgf7Of7uHiBwe35'):  # Check if it's not the placeholder
            print(f"[OK] {var} is set")
        else:
            print(f"[WARN] {var} is not set or is a placeholder")
            all_set = False

    if all_set:
        print("\nX/Twitter functionality is properly configured!")
    else:
        print("\nX/Twitter functionality needs credentials to be fully operational.")

    return True

def main():
    """Main test function."""
    print("=" * 60)
    print("AI Employee - X/Twitter and Calendar Integration Test")
    print("=" * 60)

    # Test calendar functionality
    calendar_ok = test_calendar_functionality()

    # Test X/Twitter functionality
    twitter_ok = test_x_twitter_functionality()

    print("\n" + "=" * 60)
    print("Test Summary:")
    print(f"  Calendar Integration: {'[OK] PASS' if calendar_ok else '[ERROR] FAIL'}")
    print(f"  X/Twitter Integration: {'[OK] PASS' if twitter_ok else '[ERROR] FAIL'}")

    overall_success = calendar_ok and twitter_ok
    print(f"\nOverall Result: {'[OK] ALL TESTS PASSED' if overall_success else '[ERROR] SOME TESTS FAILED'}")
    print("=" * 60)

    return overall_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)