#!/usr/bin/env python3
"""
LinkedIn OAuth Token Generator
==============================
Run this script to get a LinkedIn access token for posting.

Steps:
1. Run this script
2. Open the URL in your browser
3. Authorize the app
4. Copy the access token and add to .env
"""

import os
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import requests

# Load environment
try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass

# LinkedIn OAuth settings
CLIENT_ID = os.getenv('LINKEDIN_CLIENT_ID', '77jwvf4x9tob6v')
CLIENT_SECRET = os.getenv('LINKEDIN_CLIENT_SECRET', 'YOUR_LINKEDIN_CLIENT_SECRET')
REDIRECT_URI = 'http://localhost:8585/callback'
SCOPES = 'openid profile w_member_social'

# Store the auth code
auth_code = None

class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code

        query = urlparse(self.path).query
        params = parse_qs(query)

        if 'code' in params:
            auth_code = params['code'][0]
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b'''
                <html>
                <body style="font-family: Arial; text-align: center; padding: 50px;">
                    <h1>Authorization Successful!</h1>
                    <p>You can close this window and return to the terminal.</p>
                </body>
                </html>
            ''')
        else:
            error = params.get('error', ['Unknown error'])[0]
            self.send_response(400)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(f'<html><body><h1>Error: {error}</h1></body></html>'.encode())

    def log_message(self, format, *args):
        pass  # Suppress logging

def get_access_token(code):
    """Exchange authorization code for access token."""
    token_url = 'https://www.linkedin.com/oauth/v2/accessToken'

    data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': REDIRECT_URI,
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET
    }

    response = requests.post(token_url, data=data)

    if response.status_code == 200:
        return response.json()
    else:
        print(f"Error getting token: {response.status_code}")
        print(response.text)
        return None

def main():
    global auth_code

    print("=" * 60)
    print("LinkedIn OAuth Token Generator")
    print("=" * 60)
    print(f"\nClient ID: {CLIENT_ID}")
    print(f"Redirect URI: {REDIRECT_URI}")
    print(f"Scopes: {SCOPES}")

    # Build authorization URL
    auth_url = (
        f"https://www.linkedin.com/oauth/v2/authorization?"
        f"response_type=code&"
        f"client_id={CLIENT_ID}&"
        f"redirect_uri={REDIRECT_URI}&"
        f"scope={SCOPES.replace(' ', '%20')}"
    )

    print(f"\n1. Opening browser for authorization...")
    print(f"\nIf browser doesn't open, visit this URL:")
    print(f"{auth_url}\n")

    # Open browser
    webbrowser.open(auth_url)

    # Start local server to catch callback
    print("2. Waiting for authorization callback...")
    server = HTTPServer(('localhost', 8585), CallbackHandler)

    while auth_code is None:
        server.handle_request()

    print(f"\n3. Got authorization code: {auth_code[:20]}...")

    # Exchange code for token
    print("\n4. Exchanging code for access token...")
    token_data = get_access_token(auth_code)

    if token_data:
        access_token = token_data.get('access_token')
        expires_in = token_data.get('expires_in', 0)
        granted_scope = token_data.get('scope', 'not returned')

        print("\n" + "=" * 60)
        print("SUCCESS! Here's your access token:")
        print("=" * 60)
        print(f"\n{access_token}\n")
        print("=" * 60)
        print(f"\nExpires in: {expires_in // 86400} days")
        print(f"Granted scopes: {granted_scope}")

        # Check if we got the required scopes
        if 'openid' not in str(granted_scope):
            print("\n⚠️  WARNING: 'openid' scope was NOT granted!")
            print("   This means we cannot get your member ID.")
            print("   Make sure 'Sign In with LinkedIn using OpenID Connect' product is ADDED to your app.")

        # Get member ID from userinfo endpoint
        member_id = None
        print("\n5. Fetching member ID...")
        try:
            headers = {'Authorization': f'Bearer {access_token}'}
            r = requests.get('https://api.linkedin.com/v2/userinfo', headers=headers, timeout=10)
            if r.ok:
                user_data = r.json()
                member_id = user_data.get('sub')
                name = user_data.get('name', 'Unknown')
                print(f"   Name: {name}")
                print(f"   Member ID: {member_id}")
            else:
                print(f"   Could not get member ID: {r.status_code}")
                # Try /v2/me as fallback
                r2 = requests.get('https://api.linkedin.com/v2/me', headers=headers, timeout=10)
                if r2.ok:
                    member_id = r2.json().get('id')
                    print(f"   Member ID (from /me): {member_id}")
        except Exception as e:
            print(f"   Error getting member ID: {e}")

        print("\nAdd this to your .env file:")
        print(f"LINKEDIN_ACCESS_TOKEN={access_token}")
        if member_id:
            print(f"LINKEDIN_PERSON_ID={member_id}")
        print("\n" + "=" * 60)

        # Offer to update .env automatically
        update = input("\nUpdate .env automatically? (y/n): ").strip().lower()
        if update == 'y':
            env_path = os.path.join(os.path.dirname(__file__), '.env')
            with open(env_path, 'r') as f:
                content = f.read()

            # Replace the token
            import re
            new_content = re.sub(
                r'LINKEDIN_ACCESS_TOKEN=.*',
                f'LINKEDIN_ACCESS_TOKEN={access_token}',
                content
            )

            # Replace person ID if we got one
            if member_id:
                new_content = re.sub(
                    r'LINKEDIN_PERSON_ID=.*',
                    f'LINKEDIN_PERSON_ID={member_id}',
                    new_content
                )

            with open(env_path, 'w') as f:
                f.write(new_content)

            print("\n.env updated successfully!")
    else:
        print("\nFailed to get access token. Check your client credentials.")

if __name__ == '__main__':
    main()
