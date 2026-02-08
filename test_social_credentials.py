#!/usr/bin/env python3
"""
Social Media Credentials Tester
===============================
Tests Twitter/X and LinkedIn credentials to verify they work.
"""

import os
import sys

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Note: python-dotenv not installed, using system environment")

def test_twitter():
    """Test Twitter/X credentials."""
    print("\n" + "=" * 60)
    print("TWITTER/X CREDENTIALS TEST")
    print("=" * 60)

    api_key = os.getenv('TWITTER_API_KEY')
    api_secret = os.getenv('TWITTER_API_SECRET')
    access_token = os.getenv('TWITTER_ACCESS_TOKEN')
    access_secret = os.getenv('TWITTER_ACCESS_SECRET')

    # Check if credentials exist
    missing = []
    if not api_key: missing.append('TWITTER_API_KEY')
    if not api_secret: missing.append('TWITTER_API_SECRET')
    if not access_token: missing.append('TWITTER_ACCESS_TOKEN')
    if not access_secret: missing.append('TWITTER_ACCESS_SECRET')

    if missing:
        print(f"\n[ERROR] Missing credentials: {', '.join(missing)}")
        return False

    # Check format
    if access_token.startswith('AAAA'):
        print("\n[ERROR] TWITTER_ACCESS_TOKEN appears to be a bearer token!")
        print("        Access tokens should look like: 1234567890-AbCdEfGh...")
        print("        Bearer tokens start with AAAA... and can't post tweets")
        return False

    print(f"\n[OK] API Key: {api_key[:10]}...")
    print(f"[OK] API Secret: {api_secret[:10]}...")
    print(f"[OK] Access Token: {access_token[:25]}...")
    print(f"[OK] Access Secret: {access_secret[:10]}...")

    # Test with Tweepy
    try:
        import tweepy
    except ImportError:
        print("\n[ERROR] Tweepy not installed. Run: pip install tweepy")
        return False

    try:
        import urllib.parse
        access_token = urllib.parse.unquote(access_token)
        access_secret = urllib.parse.unquote(access_secret)

        client = tweepy.Client(
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_secret
        )

        print("\n[TESTING] Authenticating with Twitter...")
        me = client.get_me()

        if me.data:
            print(f"\n[SUCCESS] Authenticated as @{me.data.username}")
            print(f"          User ID: {me.data.id}")
            return True
        else:
            print("\n[ERROR] Could not get user info")
            return False

    except tweepy.errors.Unauthorized as e:
        print(f"\n[ERROR] 401 Unauthorized: {e}")
        print("\nPossible causes:")
        print("1. API Key/Secret don't match the Access Token/Secret")
        print("2. Tokens were regenerated but not all updated")
        print("3. App doesn't have Read+Write permissions")
        print("\nFix: Go to Twitter Developer Portal:")
        print("     1. Select your app -> Keys and tokens")
        print("     2. Regenerate API Key and Secret")
        print("     3. Under 'User authentication settings', set permissions to 'Read and write'")
        print("     4. Regenerate Access Token and Secret")
        print("     5. Update ALL FOUR values in .env")
        return False

    except tweepy.errors.Forbidden as e:
        print(f"\n[ERROR] 403 Forbidden: {e}")
        print("\nYour app doesn't have permission to post tweets.")
        print("Fix: Go to Twitter Developer Portal:")
        print("     1. Select your app -> Settings")
        print("     2. User authentication settings -> Edit")
        print("     3. Set App permissions to 'Read and write'")
        print("     4. Regenerate Access Token and Secret")
        return False

    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}")
        return False


def test_linkedin():
    """Test LinkedIn credentials."""
    print("\n" + "=" * 60)
    print("LINKEDIN CREDENTIALS TEST")
    print("=" * 60)

    access_token = os.getenv('LINKEDIN_ACCESS_TOKEN')
    person_id = os.getenv('LINKEDIN_PERSON_ID')

    if not access_token:
        print("\n[ERROR] LINKEDIN_ACCESS_TOKEN not set")
        return False

    if access_token.startswith('your_') or 'placeholder' in access_token.lower():
        print("\n[ERROR] LINKEDIN_ACCESS_TOKEN is a placeholder value")
        return False

    print(f"\n[OK] Access Token: {access_token[:30]}...")
    print(f"[OK] Person ID: {person_id or 'Not set (will be auto-detected)'}")

    try:
        import requests
    except ImportError:
        print("\n[ERROR] requests not installed. Run: pip install requests")
        return False

    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json',
        'X-Restli-Protocol-Version': '2.0.0',
        'LinkedIn-Version': '202301'
    }

    # Test userinfo endpoint
    print("\n[TESTING] Checking token validity...")

    try:
        r = requests.get('https://api.linkedin.com/v2/userinfo', headers=headers, timeout=10)

        if r.status_code == 200:
            data = r.json()
            print(f"\n[SUCCESS] Token is valid!")
            print(f"          Name: {data.get('name', 'Unknown')}")
            print(f"          User ID: {data.get('sub', 'Unknown')}")

            # Update person ID if different
            user_id = data.get('sub')
            if user_id and user_id != person_id:
                print(f"\n[INFO] Consider updating LINKEDIN_PERSON_ID={user_id} in .env")

            return True

        elif r.status_code == 401:
            print(f"\n[ERROR] 401 Unauthorized - Token is invalid or expired")
            print("\nFix: Generate a new token by running:")
            print("     python get_linkedin_token.py")
            return False

        elif r.status_code == 403:
            error_data = r.json() if r.text else {}
            print(f"\n[ERROR] 403 Forbidden - Token doesn't have required permissions")
            print(f"        Message: {error_data.get('message', r.text[:100])}")
            print("\nRequired scopes: openid, profile, w_member_social")
            print("\nFix: Generate a new token with proper scopes:")
            print("     python get_linkedin_token.py")
            return False

        else:
            print(f"\n[ERROR] HTTP {r.status_code}: {r.text[:200]}")
            return False

    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}")
        return False


def main():
    print("=" * 60)
    print("SOCIAL MEDIA CREDENTIALS TESTER")
    print("=" * 60)

    twitter_ok = test_twitter()
    linkedin_ok = test_linkedin()

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"\nTwitter/X: {'PASS' if twitter_ok else 'FAIL'}")
    print(f"LinkedIn:  {'PASS' if linkedin_ok else 'FAIL'}")

    if not twitter_ok or not linkedin_ok:
        print("\n" + "-" * 60)
        print("QUICK FIX GUIDE")
        print("-" * 60)

        if not twitter_ok:
            print("\nTWITTER FIX:")
            print("1. Go to https://developer.twitter.com/en/portal/dashboard")
            print("2. Select your project/app")
            print("3. Go to 'Keys and tokens'")
            print("4. Under 'Consumer Keys', click 'Regenerate' -> copy API Key & Secret")
            print("5. Under 'Authentication Tokens', click 'Regenerate' Access Token & Secret")
            print("6. Update .env with ALL FOUR new values")
            print("7. Make sure 'User authentication settings' has 'Read and write' permission")

        if not linkedin_ok:
            print("\nLINKEDIN FIX:")
            print("1. Run: python get_linkedin_token.py")
            print("2. Authorize in browser when prompted")
            print("3. Let the script update .env automatically")

    print("\n" + "=" * 60)
    sys.exit(0 if (twitter_ok and linkedin_ok) else 1)


if __name__ == '__main__':
    main()
