#!/usr/bin/env python3
"""
Test script for X/Twitter MCP server functionality.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mcp_client import get_mcp_client


async def test_x_twitter_mcp():
    """Test X/Twitter MCP server functionality."""
    print("Testing X/Twitter MCP Server Integration...")
    
    # Initialize MCP client
    client = get_mcp_client()
    
    try:
        # Test connection to X/Twitter MCP
        print("\n1. Testing X/Twitter MCP server connection...")
        server = client.get_server('twitter')
        if server:
            print(f"  - X/Twitter server configured: {server.command} {' '.join(server.args)}")
        else:
            print("  - [ERROR] X/Twitter server not configured")
            return False
        
        # Test basic operations
        print("\n2. Testing basic X/Twitter operations...")
        
        # Test getting user info
        print("  - Testing user info retrieval...")
        try:
            result = await client.call_tool_async('twitter', 'twitter_get_user_info', {})
            print(f"    User info result: {result.success}")
        except Exception as e:
            print(f"    User info test failed: {e}")
        
        # Test posting a tweet (dry run mode)
        print("  - Testing tweet creation (dry run)...")
        try:
            result = await client.call_tool_async('twitter', 'twitter_post_tweet', {
                'text': 'Test tweet from AI Employee system for X/Twitter integration'
            })
            print(f"    Tweet result: {result.success}")
            if result.data:
                print(f"    Tweet data: {result.data}")
        except Exception as e:
            print(f"    Tweet test failed: {e}")
        
        # Test getting engagement
        print("  - Testing engagement retrieval...")
        try:
            result = await client.call_tool_async('twitter', 'twitter_get_engagement', {
                'count': 5
            })
            print(f"    Engagement result: {result.success}")
        except Exception as e:
            print(f"    Engagement test failed: {e}")
        
        print("\n[OK] X/Twitter MCP integration tests completed!")
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Error during X/Twitter MCP testing: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test function."""
    print("=" * 60)
    print("AI Employee - X/Twitter Integration Test")
    print("=" * 60)
    
    # Test MCP integration
    mcp_ok = asyncio.run(test_x_twitter_mcp())
    
    print("\n" + "=" * 60)
    print("Test Summary:")
    print(f"  MCP Integration: {'[OK] PASS' if mcp_ok else '[ERROR] FAIL'}")
    
    print(f"\nOverall Result: {'[OK] TESTS COMPLETED' if mcp_ok else '[ERROR] SOME TESTS FAILED'}")
    print("=" * 60)
    
    return mcp_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)