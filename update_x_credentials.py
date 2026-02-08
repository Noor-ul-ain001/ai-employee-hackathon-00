#!/usr/bin/env python3
"""
Script to properly update X/Twitter credentials in .env file
"""
import os
import re

# Define the correct credentials
credentials = {
    'TWITTER_API_KEY': '25lGF8F2yafgf7Of7uHiBwe35',
    'TWITTER_API_SECRET': 'f2V5MYWXF4EuYuJUvG3t46XVkvR0F5nQVUNXJSRELFWL5JKMQE',
    'TWITTER_ACCESS_TOKEN': 'AAAAAAAAAAAAAAAAAAAAAATD7AEAAAAAfH7ecZJtp4rw5MrXy%2BSWpFskEnY',
    'TWITTER_ACCESS_TOKEN_SECRET': 'JO3JJJARkPpYBlC65bIt1gDXx60MwgDix4frytrmzn6deKcUPF',
    'TWITTER_BEARER_TOKEN': 'AAAAAAAAAAAAAAAAAAAAAATD7AEAAAAAfH7ecZJtp4rw5MrXy%2BSWpFskEnY'
}

# Read the .env file
with open('.env', 'r', encoding='utf-8') as f:
    content = f.read()

# Update each credential
for key, value in credentials.items():
    # Use regex to replace the value for each key
    pattern = f'^({key}=).*'
    replacement = f'\\1{value}'
    content = re.sub(pattern, replacement, content, flags=re.MULTILINE)

# Write the updated content back
with open('.env', 'w', encoding='utf-8') as f:
    f.write(content)

print("X/Twitter credentials updated successfully!")
print("Current values:")
for key in credentials.keys():
    print(f"  {key}: {'SET' if credentials[key] else 'NOT SET'}")