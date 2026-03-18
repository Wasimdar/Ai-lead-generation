import os
import requests
import json

# Use API_BASE_URL or API_BASE_URL env (e.g. from .env); default for local dev.
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/") + "/api/settings"


def test_settings_api():
    print("Testing Settings API...")
    
    # 1. Get initial settings
    print("\n1. Fetching current settings...")
    try:
        response = requests.get(BASE_URL)
        response.raise_for_status()
        initial_settings = response.json()
        print(f"Success! Current settings: {json.dumps(initial_settings, indent=2)}")
    except Exception as e:
        print(f"Failed to fetch settings: {e}")
        return

    # 2. Update settings
    print("\n2. Updating settings...")
    update_payload = {
        "only_verified_sources": False,
        "linkedin_api_key": "test_key_123"
    }
    try:
        response = requests.post(BASE_URL, json=update_payload)
        response.raise_for_status()
        updated_settings = response.json()
        print(f"Success! Updated settings: {json.dumps(updated_settings, indent=2)}")
        
        # Verify changes
        assert updated_settings["only_verified_sources"] == False
        assert updated_settings["linkedin_api_key"] == "test_key_123"
        print("Verification successful!")
    except Exception as e:
        print(f"Failed to update settings: {e}")
        return

    # 3. Restore settings (optional but good for clean test)
    print("\n3. Restoring original settings...")
    try:
        # Default settings or original settings
        response = requests.post(BASE_URL, json=initial_settings)
        response.raise_for_status()
        print("Settings restored.")
    except Exception as e:
        print(f"Failed to restore settings: {e}")

if __name__ == "__main__":
    test_settings_api()
