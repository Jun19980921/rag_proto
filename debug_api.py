import requests
import json

# APIエンドポイント
base_url = "http://127.0.0.1:8000"
headers = {
    "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
    "Content-Type": "application/json"
}

print("=== Testing /ingest endpoint ===")
ingest_data = {"src": "./corpus_sample/labor_contract_law.md"}
try:
    response = requests.post(f"{base_url}/ingest", headers=headers, json=ingest_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")

print("\n=== Testing /ask endpoint ===")
ask_data = {"id": "test-001", "question": "労働契約について教えてください"}
try:
    response = requests.post(f"{base_url}/ask", headers=headers, json=ask_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
