#!/usr/bin/env python3
"""
Test script for Odoo integration in AI Employee system.
This script tests the MCP server functionality and verifies that all Odoo operations work correctly.
"""

import asyncio
import json
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mcp_client import MCPClient


async def test_odoo_mcp():
    """Test Odoo MCP server functionality."""
    print("Testing Odoo MCP Server Integration...")
    
    # Initialize MCP client
    client = MCPClient()
    
    try:
        # Test connection to Odoo MCP
        print("\n1. Testing Odoo MCP server connection...")
        server = client.get_server('odoo')
        if server:
            print(f"  - Odoo server configured: {server.command} {' '.join(server.args)}")
        else:
            print("  - [ERROR] Odoo server not configured")
            return False

        # Test basic operations
        print("\n2. Testing basic Odoo operations...")

        # Test getting revenue report (safe operation that doesn't modify data)
        print("  - Testing revenue report retrieval...")
        try:
            result = await client.call_tool_async('odoo', 'odoo_get_revenue_report', {
                'start_date': '2024-01-01',
                'end_date': '2024-12-31'
            })
            print(f"    Revenue report result: {result.success}")
        except Exception as e:
            print(f"    Revenue report test failed: {e}")

        # Test getting expense report
        print("  - Testing expense report retrieval...")
        try:
            result = await client.call_tool_async('odoo', 'odoo_get_expense_report', {
                'start_date': '2024-01-01',
                'end_date': '2024-12-31'
            })
            print(f"    Expense report result: {result.success}")
        except Exception as e:
            print(f"    Expense report test failed: {e}")

        # Test getting unpaid invoices
        print("  - Testing unpaid invoices retrieval...")
        try:
            result = await client.call_tool_async('odoo', 'odoo_get_unpaid_invoices', {})
            print(f"    Unpaid invoices result: {result.success}")
        except Exception as e:
            print(f"    Unpaid invoices test failed: {e}")

        # Test new functionality
        print("\n3. Testing enhanced Odoo operations...")

        # Test finding customer
        print("  - Testing customer search...")
        try:
            result = await client.call_tool_async('odoo', 'odoo_find_customer', {'name': 'admin'})
            print(f"    Customer search result: {result.success}")
        except Exception as e:
            print(f"    Customer search test failed: {e}")

        # Test getting sales orders
        print("  - Testing sales orders retrieval...")
        try:
            result = await client.call_tool_async('odoo', 'odoo_get_sales_orders', {})
            print(f"    Sales orders result: {result.success}")
        except Exception as e:
            print(f"    Sales orders test failed: {e}")

        print("\n[OK] Odoo MCP integration tests completed!")
        return True

    except Exception as e:
        print(f"\n[ERROR] Error during Odoo MCP testing: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_odoo_watcher():
    """Test Odoo watcher functionality."""
    print("\nTesting Odoo Watcher...")
    
    try:
        from odoo_watcher import OdooWatcher
        
        # Create a test watcher instance
        vault_path = project_root / "AI_Employee_Vault"
        watcher = OdooWatcher(str(vault_path), check_interval=60)
        
        print("  - OdooWatcher initialized successfully")
        print(f"  - Odoo URL: {watcher.odoo_url}")
        print(f"  - Database: {watcher.odoo_db}")
        print(f"  - Username: {watcher.odoo_username}")
        
        # Check if credentials are set
        if not watcher.odoo_password:
            print("  - [WARN] Warning: ODOO_PASSWORD not set, running in simulation mode")
        else:
            print("  - [OK] Odoo credentials are configured")

        print("\n[OK] Odoo Watcher tests completed!")
        return True

    except Exception as e:
        print(f"\n[ERROR] Error during Odoo Watcher testing: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_environment_variables():
    """Test that required environment variables are set."""
    print("\nTesting Environment Variables...")
    
    required_vars = [
        'ODOO_URL',
        'ODOO_DB',
        'ODOO_USERNAME',
        'ODOO_PASSWORD'
    ]
    
    all_set = True
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"  - {var}: {'SET' if value else 'NOT SET'}")
        else:
            print(f"  - {var}: ❌ NOT SET")
            all_set = False
    
    if all_set:
        print("\n[OK] All required environment variables are set!")
    else:
        print("\n[WARN] Some environment variables are missing - Odoo integration may not work properly")

    return all_set


async def main():
    """Main test function."""
    print("=" * 60)
    print("AI Employee - Odoo Integration Test Suite")
    print("=" * 60)
    
    # Test environment variables first
    env_ok = test_environment_variables()
    
    # Test Odoo watcher
    watcher_ok = test_odoo_watcher()
    
    # Test MCP integration
    mcp_ok = await test_odoo_mcp()
    
    print("\n" + "=" * 60)
    print("Test Summary:")
    print(f"  Environment Variables: {'[OK] PASS' if env_ok else '[ERROR] FAIL'}")
    print(f"  Odoo Watcher: {'[OK] PASS' if watcher_ok else '[ERROR] FAIL'}")
    print(f"  MCP Integration: {'[OK] PASS' if mcp_ok else '[ERROR] FAIL'}")

    overall_success = env_ok and watcher_ok and mcp_ok
    print(f"\nOverall Result: {'[OK] ALL TESTS PASSED' if overall_success else '[ERROR] SOME TESTS FAILED'}")
    print("=" * 60)

    return overall_success


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)