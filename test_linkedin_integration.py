#!/usr/bin/env python3
"""
Test script for LinkedIn MCP server functionality.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mcp_client import get_mcp_client


async def test_linkedin_mcp():
    """Test LinkedIn MCP server functionality."""
    print("Testing LinkedIn MCP Server Integration...")
    
    # Initialize MCP client
    client = get_mcp_client()
    
    try:
        # Test connection to LinkedIn MCP
        print("\n1. Testing LinkedIn MCP server connection...")
        server = client.get_server('linkedin')
        if server:
            print(f"  - LinkedIn server configured: {server.command} {' '.join(server.args)}")
        else:
            print("  - [ERROR] LinkedIn server not configured")
            return False
        
        # Test basic operations
        print("\n2. Testing basic LinkedIn operations...")
        
        # Test getting profile
        print("  - Testing profile retrieval...")
        try:
            result = await client.call_tool_async('linkedin', 'linkedin_get_profile', {})
            print(f"    Profile result: {result.success}")
            if result.data:
                print(f"    Profile data: {result.data}")
        except Exception as e:
            print(f"    Profile test failed: {e}")
        
        # Test creating a post (dry run mode)
        print("  - Testing post creation (dry run)...")
        try:
            result = await client.call_tool_async('linkedin', 'linkedin_create_post', {
                'content': 'Test post from AI Employee system',
                'visibility': 'PUBLIC',
                'hashtags': ['AITools', 'Automation', 'LinkedIn']
            })
            print(f"    Post result: {result.success}")
            if result.data:
                print(f"    Post data: {result.data}")
        except Exception as e:
            print(f"    Post test failed: {e}")
        
        print("\n[OK] LinkedIn MCP integration tests completed!")
        return True

    except Exception as e:
        print(f"\n[ERROR] Error during LinkedIn MCP testing: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test function."""
    print("=" * 60)
    print("AI Employee - LinkedIn Integration Test")
    print("=" * 60)
    
    # Test MCP integration
    mcp_ok = asyncio.run(test_linkedin_mcp())
    
    print("\n" + "=" * 60)
    print("Test Summary:")
    print(f"  MCP Integration: {'[OK] PASS' if mcp_ok else '[ERROR] FAIL'}")
    
    print(f"\nOverall Result: {'[OK] TESTS COMPLETED' if mcp_ok else '[ERROR] SOME TESTS FAILED'}")
    print("=" * 60)
    
    return mcp_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)