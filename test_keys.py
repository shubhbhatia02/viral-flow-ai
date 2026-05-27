import os
import anthropic
from apify_client import ApifyClient
from dotenv import load_dotenv

load_dotenv()

apify_token = os.getenv("APIFY_TOKEN")
anthropic_key = os.getenv("ANTHROPIC_API_KEY")

print("--- Testing API Keys ---")

# Test Apify using native client instead of requests
if not apify_token or apify_token.startswith("YOUR_"):
    print("[Error] Apify token is missing or not set properly.")
else:
    print("\nTesting Apify Token...")
    try:
        client = ApifyClient(apify_token)
        # Just grab the user info to test auth
        user = client.user().get()
        print(f"[SUCCESS] Apify token is valid! Logged in as: {user['id']}")
    except Exception as e:
        print(f"[FAIL] Apify rejected the token. Error: {str(e)}")

# Test Anthropic
if not anthropic_key or anthropic_key.startswith("YOUR_"):
    print("\n[Error] Anthropic API key is missing or not set properly.")
else:
    print("\nTesting Anthropic Key...")
    try:
        client = anthropic.Anthropic(api_key=anthropic_key)
        client.messages.create(
            max_tokens=10,
            messages=[{"role": "user", "content": "Hello"}],
            model=os.getenv("DEFAULT_MODEL", "claude-sonnet-4-6"),
        )
        print("[SUCCESS] Anthropic API key is valid and has model access!")
    except anthropic.NotFoundError as e:
        print("[FAIL] Anthropic Error 404: Your API Key is valid, but your account does not have access to this specific model yet. You must add the $5 minimum credits in your Anthropic Console (console.anthropic.com/settings/billing) to unlock the Sonnet models via API.")
    except Exception as e:
        print(f"[FAIL] Anthropic rejected the token. Error: {str(e)}")
