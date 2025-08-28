import requests
import json

# APIエンドポイント
base_url = "http://127.0.0.1:8000"
headers = {
    "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
    "Content-Type": "application/json"
}

print("=== Testing /ingest endpoint ===")
ingest_data = {"src": "./corpus_sample"}
try:
    response = requests.post(f"{base_url}/ingest", headers=headers, json=ingest_data, timeout=30)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 500:
        print("500 Internal Server Error")
        print(f"Response Headers: {dict(response.headers)}")
        try:
            error_detail = response.json()
            print(f"Error Detail: {json.dumps(error_detail, indent=2, ensure_ascii=False)}")
        except:
            print(f"Raw Response: {response.text}")
    else:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
