#!/usr/bin/env python3
"""
Setup Verification Script

Checks if all credentials and dependencies are properly configured.
"""

import os
import sys
from pathlib import Path

def print_header(text):
    """Print section header"""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def check_dependency(package_name, import_name=None):
    """Check if a Python package is installed"""
    if import_name is None:
        import_name = package_name

    try:
        __import__(import_name)
        print(f"  ✓ {package_name}")
        return True
    except ImportError:
        print(f"  ✗ {package_name} - NOT INSTALLED")
        return False

def check_file(file_path, description):
    """Check if a file exists"""
    if Path(file_path).exists():
        size = Path(file_path).stat().st_size
        print(f"  ✓ {description} ({size} bytes)")
        return True
    else:
        print(f"  ✗ {description} - NOT FOUND")
        return False

def check_env_variable(var_name, is_placeholder_check=True):
    """Check if environment variable is set"""
    value = os.getenv(var_name)

    if not value:
        print(f"  ✗ {var_name} - NOT SET")
        return False

    # Check if it's a placeholder value
    if is_placeholder_check and ("your_" in value or "1234567890" in value or value == "whatsapp:+1234567890"):
        print(f"  ⚠ {var_name} - PLACEHOLDER VALUE: {value}")
        print(f"      ↳ You need to replace this with your real value")
        return False

    # Mask sensitive values
    if "TOKEN" in var_name or "SID" in var_name:
        masked = value[:8] + "..." + value[-4:] if len(value) > 12 else "***"
        print(f"  ✓ {var_name} = {masked}")
    else:
        print(f"  ✓ {var_name} = {value}")

    return True

def main():
    """Run all verification checks"""

    print("\n" + "=" * 70)
    print("  AI EMPLOYEE SYSTEM VERIFICATION")
    print("=" * 70)

    all_good = True

    # Load .env file
    try:
        from dotenv import load_dotenv
        env_path = Path(__file__).parent / '.env'
        load_dotenv(env_path)
        print(f"\n✓ Loaded .env from: {env_path}")
    except ImportError:
        print("\n⚠ python-dotenv not installed - cannot load .env file")
        print("  Install with: pip install python-dotenv")
        all_good = False

    # Check Python Dependencies
    print_header("1. Python Dependencies")
    deps = [
        ("google-auth-oauthlib", "google_auth_oauthlib"),
        ("google-auth-httplib2", "google.auth.transport.requests"),
        ("google-api-python-client", "googleapiclient"),
        ("twilio", "twilio"),
        ("python-dotenv", "dotenv")
    ]

    for package, import_name in deps:
        if not check_dependency(package, import_name):
            all_good = False

    # Check Configuration Files
    print_header("2. Configuration Files")
    files = [
        ("credentials.json", "Gmail OAuth Credentials"),
        ("token.json", "Gmail Auth Token"),
        (".env", "Environment Variables")
    ]

    for file_path, desc in files:
        if not check_file(file_path, desc):
            all_good = False

    # Check Vault Structure
    print_header("3. Vault Structure")
    vault_folders = [
        "AI_Employee_Vault/Inbox",
        "AI_Employee_Vault/Needs_Action",
        "AI_Employee_Vault/Pending_Approval",
        "AI_Employee_Vault/Approved",
        "AI_Employee_Vault/Done"
    ]

    for folder in vault_folders:
        if Path(folder).exists():
            print(f"  ✓ {folder}/")
        else:
            print(f"  ✗ {folder}/ - NOT FOUND")
            all_good = False

    # Check Environment Variables
    print_header("4. Environment Variables (from .env)")
    env_vars = [
        ("TWILIO_ACCOUNT_SID", True),
        ("TWILIO_AUTH_TOKEN", True),
        ("TWILIO_WHATSAPP_FROM", False),
        ("WHATSAPP_TO", True)
    ]

    for var_name, check_placeholder in env_vars:
        if not check_env_variable(var_name, check_placeholder):
            all_good = False

    # Check Python Scripts
    print_header("5. Python Scripts")
    scripts = [
        "gmail_watcher.py",
        "whatsapp_notifier.py",
        "approval_notifier.py",
        "email_sender.py",
        "start_watchers.py"
    ]

    for script in scripts:
        if Path(script).exists():
            print(f"  ✓ {script}")
        else:
            print(f"  ✗ {script} - NOT FOUND")
            all_good = False

    # Final Summary
    print("\n" + "=" * 70)
    if all_good:
        print("  ✓✓✓ ALL CHECKS PASSED - SYSTEM READY TO RUN ✓✓✓")
        print("=" * 70)
        print("\nNext step: Run the system with:")
        print("  python start_watchers.py")
    else:
        print("  ⚠⚠⚠ SOME CHECKS FAILED - SEE ABOVE FOR DETAILS ⚠⚠⚠")
        print("=" * 70)
        print("\nPlease fix the issues above before running the system.")
        print("\nCommon fixes:")
        print("  1. Install dependencies:")
        print("     pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client twilio python-dotenv")
        print("\n  2. Update .env file with real Twilio credentials")
        print("     Edit .env and replace placeholder values")
        print("\n  3. Update WhatsApp number:")
        print("     WHATSAPP_TO=whatsapp:+923147971082")

    print("\n")
    return 0 if all_good else 1

if __name__ == "__main__":
    sys.exit(main())
