import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://127.0.0.1:8000"
API_KEY = os.getenv("API_KEY", "")


def _auth_headers():
    return {"X-API-Key": API_KEY} if API_KEY else {}


# Create a shortened URL
def create_short_url(original_url, custom_code=None, expires_at=None):
    endpoint = f"{BASE_URL}/shorten"
    payload = {"original_url": original_url}
    if custom_code:
        payload["custom_code"] = custom_code
    if expires_at:
        payload["expires_at"] = expires_at

    try:
        response = requests.post(
            endpoint, json=payload, headers=_auth_headers(), timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        return None


# Get URL details
def get_url_details(short_code):
    endpoint = f"{BASE_URL}/urls/{short_code}"
    try:
        response = requests.get(endpoint, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        return None


# Visit shortened URL (test redirection)
def visit_short_url(short_code):
    endpoint = f"{BASE_URL}/{short_code}"
    try:
        response = requests.get(endpoint, allow_redirects=False, timeout=10)
        print("\n--- REDIRECT RESPONSE ---")
        print("Status Code:", response.status_code)
        print("Redirect Location:", response.headers.get("Location"))
        return response
    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        return None


# Get all shortened URLs
def get_all_urls():
    endpoint = f"{BASE_URL}/urls"
    try:
        response = requests.get(endpoint, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        return None


# Get analytics
def get_analytics():
    endpoint = f"{BASE_URL}/analytics"
    try:
        response = requests.get(endpoint, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        return None


# Delete a shortened URL
def delete_url(short_code):
    endpoint = f"{BASE_URL}/urls/{short_code}"
    try:
        response = requests.delete(endpoint, headers=_auth_headers(), timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        return None


if __name__ == "__main__":
    print("\n========== URL SHORTENER CLIENT ==========\n")

    original_url = input("Enter original URL: ")
    custom_code = input("Enter custom short code (leave blank for random): ").strip() or None
    result = create_short_url(original_url, custom_code=custom_code)

    if result:
        short_code = result["short_code"]
        print("\n--- CREATED URL ---")
        print("Original URL:", result["original_url"])
        print("Short Code:", short_code)
        print("Short URL:", result["short_url"])

        print("\n--- URL DETAILS ---")
        print(get_url_details(short_code))

        visit_short_url(short_code)

    print("\n--- ANALYTICS ---")
    print(get_analytics())

    print("\n--- ALL SHORTENED URLS ---")
    urls = get_all_urls()
    if urls:
        for url in urls:
            print(url)
    else:
        print("No URLs found.")
