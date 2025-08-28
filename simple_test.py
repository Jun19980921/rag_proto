import requests
import json

# APIエンドポイント
base_url = "http://127.0.0.1:8000"
headers = {
    "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
    "Content-Type": "application/json"
}

print("Testing /ingest endpoint with minimal data...")
ingest_data = {"src": "./corpus_sample"}

try:
    response = requests.post(f"{base_url}/ingest", headers=headers, json=ingest_data, timeout=60)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 500:
        print("500 Internal Server Error occurred")
        try:
            error_data = response.json()
            print(f"Error Detail: {error_data}")
        except:
            print(f"Raw Response: {response.text}")
    else:
        print(f"Success Response: {response.json()}")
        
except requests.exceptions.Timeout:
    print("Request timed out")
except Exception as e:
    print(f"Request failed: {e}")
