"""
auth_youtube.py - One-time YouTube OAuth2 authentication helper
Run this ONCE to authorize your Google account. It saves a token.json
that all future uploads will reuse automatically.
"""
import sys
import webbrowser
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def authenticate():
    secret_file = Path(__file__).parent / "client_secret.json"
    token_file = Path(__file__).parent / "token.json"
    
    if not secret_file.exists():
        print("❌ client_secret.json not found!")
        print("   1. Go to https://console.cloud.google.com/")
        print("   2. Enable YouTube Data API v3")
        print("   3. Create OAuth 2.0 Client ID (Desktop App)")
        print("   4. Download JSON → save as client_secret.json here")
        return
    
    if token_file.exists():
        print("⚠️  token.json already exists. Delete it to re-authenticate.")
        resp = input("Delete and re-auth? (y/N): ")
        if resp.lower() != 'y':
            return
        token_file.unlink()
    
    print("🔐 Starting YouTube OAuth2 flow...")
    print("   A browser window will open. Sign in with your Google account.")
    print("   If you see 'This app isn't verified', click 'Advanced' → 'Go to ... (unsafe)'")
    print("   Then click 'Allow' to grant YouTube upload permission.")
    print()
    
    flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
    
    # Use port 8080 which is common and try to force browser open
    creds = flow.run_local_server(
        port=8080,
        open_browser=True,
        success_message="✅ Authentication complete! You can close this tab."
    )
    
    # Save token
    with open(token_file, "w") as f:
        f.write(creds.to_json())
    
    print()
    print("✅ SUCCESS! Token saved to token.json")
    print("   You can now run: python main.py")
    print("   Future uploads will use this token automatically.")

if __name__ == "__main__":
    authenticate()
