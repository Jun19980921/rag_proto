#!/usr/bin/env python3
"""
/askエンドポイントの422エラーをデバッグするためのスクリプト
"""

import requests
import json
from pprint import pprint

def test_ask_endpoint():
    """
    /askエンドポイントをテストし、詳細なエラー情報を取得
    """
    url = "http://127.0.0.1:8102/ask"
    headers = {
        "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
        "Content-Type": "application/json"
    }
    
    # 様々なリクエスト形式をテスト
    test_cases = [
        {
            "name": "Standard request",
            "data": {"question": "これは何についてのドキュメントですか？"}
        },
        {
            "name": "Empty question",
            "data": {"question": ""}
        },
        {
            "name": "Very simple question",
            "data": {"question": "hello"}
        }
    ]
    
    for test_case in test_cases:
        print(f"\n=== {test_case['name']} ===")
        print(f"Request data: {json.dumps(test_case['data'], ensure_ascii=False)}")
        
        try:
            response = requests.post(url, headers=headers, json=test_case['data'])
            print(f"Status code: {response.status_code}")
            
            if response.status_code == 422:
                print("422 Error details:")
                try:
                    error_detail = response.json()
                    pprint(error_detail)
                except:
                    print("Raw response:")
                    print(response.text)
            elif response.status_code == 200:
                print("Success! Response:")
                try:
                    result = response.json()
                    print(f"Answer: {result.get('answer', 'No answer')}")
                    print(f"Citations count: {len(result.get('citations', []))}")
                except:
                    print("Raw response:")
                    print(response.text)
            else:
                print(f"Other status code: {response.status_code}")
                print("Response:", response.text)
                
        except Exception as e:
            print(f"Request failed: {e}")

if __name__ == "__main__":
    print("Testing /ask endpoint to debug 422 errors...")
    test_ask_endpoint()
