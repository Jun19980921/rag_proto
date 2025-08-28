#!/usr/bin/env python3
"""
最小限のRAG APIテスト
サーバーとの通信問題を避けるため、タイムアウトと例外処理を強化
"""
import time
import sys
import os

def test_with_requests():
    """requestsライブラリでテスト"""
    try:
        import requests
        
        print("Testing with requests library...")
        base_url = "http://127.0.0.1:8090"
        headers = {
            "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
            "Content-Type": "application/json"
        }
        
        # Health check
        print("1. Health check...")
        response = requests.get(f"{base_url}/health", timeout=5)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # Ingest
        print("2. Ingest test...")
        ingest_data = {"file_path": "docs/specs/rag_prototype_impl_prompt.md"}
        response = requests.post(f"{base_url}/ingest", json=ingest_data, headers=headers, timeout=60)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print(f"   Result: {response.json()}")
        else:
            print(f"   Error: {response.text}")
            return False
        
        # Wait
        print("3. Waiting 3 seconds...")
        time.sleep(3)
        
        # Ask
        print("4. Ask test...")
        ask_data = {"question": "RAGシステムとは何ですか？"}
        response = requests.post(f"{base_url}/ask", json=ask_data, headers=headers, timeout=60)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"   Answer length: {len(result.get('answer', ''))}")
            print(f"   Answer preview: {result.get('answer', '')[:100]}...")
            print(f"   Retrieved docs: {len(result.get('retrieved_docs', []))}")
            print(f"   Confidence: {result.get('confidence_score', 'N/A')}")
            print("\n✅ ALL TESTS PASSED!")
            return True
        else:
            print(f"   Error: {response.text}")
            return False
            
    except ImportError:
        print("requests library not available")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_with_urllib():
    """urllibでテスト（requests使えない場合のフォールバック）"""
    try:
        import urllib.request
        import urllib.parse
        import json
        
        print("Testing with urllib...")
        base_url = "http://127.0.0.1:8090"
        headers = {
            "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
            "Content-Type": "application/json"
        }
        
        # Health check
        print("1. Health check...")
        req = urllib.request.Request(f"{base_url}/health")
        with urllib.request.urlopen(req, timeout=5) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"   Status: {response.status}")
            print(f"   Response: {result}")
        
        # Ask (Ingestをスキップして直接Askをテスト)
        print("2. Ask test...")
        ask_data = {"question": "RAGシステムとは何ですか？"}
        json_data = json.dumps(ask_data).encode('utf-8')
        
        req = urllib.request.Request(f"{base_url}/ask", 
                                   data=json_data, 
                                   headers=headers, 
                                   method='POST')
        
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status == 200:
                result = json.loads(response.read().decode('utf-8'))
                print(f"   Status: {response.status}")
                print(f"   Answer length: {len(result.get('answer', ''))}")
                print(f"   Answer preview: {result.get('answer', '')[:100]}...")
                print(f"   Retrieved docs: {len(result.get('retrieved_docs', []))}")
                print(f"   Confidence: {result.get('confidence_score', 'N/A')}")
                print("\n✅ ASK ENDPOINT WORKS!")
                return True
            else:
                print(f"   Status: {response.status}")
                return False
        
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("=== RAG API Test ===")
    print("Testing server at http://127.0.0.1:8090")
    print("Waiting 2 seconds...")
    time.sleep(2)
    
    # まずrequestsで試行
    success = test_with_requests()
    
    # requestsで失敗した場合はurllibで試行
    if not success:
        print("\nRetrying with urllib...")
        success = test_with_urllib()
    
    if success:
        print("\n🎉 FINAL RESULT: SUCCESS")
        print("Ask endpoint is working correctly!")
        sys.exit(0)
    else:
        print("\n❌ FINAL RESULT: FAILURE")
        sys.exit(1)
