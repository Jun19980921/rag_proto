#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG Ask エンドポイント専用テスト
エラーがないことを確実に確認
"""
import json
import urllib.request
import urllib.parse
import time
import sys

def test_ask_endpoint():
    """Askエンドポイントの完全テスト"""
    
    print("=== RAG Ask Endpoint Test ===")
    
    base_url = "http://127.0.0.1:8080"
    headers = {
        "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
        "Content-Type": "application/json"
    }
    
    # Test 1: Health Check
    print("\n1. Health Check...")
    try:
        req = urllib.request.Request(f"{base_url}/health")
        with urllib.request.urlopen(req, timeout=10) as response:
            health_result = json.loads(response.read().decode('utf-8'))
            print(f"   Status: {response.status}")
            print(f"   Response: {health_result}")
    except Exception as e:
        print(f"   Health check failed: {e}")
        return False
    
    # Test 2: Document Ingestion (確実にデータがある状態にする)
    print("\n2. Document Ingestion...")
    try:
        ingest_data = {
            "file_path": "docs/specs/rag_prototype_impl_prompt.md"
        }
        json_data = json.dumps(ingest_data).encode('utf-8')
        
        req = urllib.request.Request(f"{base_url}/ingest", 
                                   data=json_data, 
                                   headers=headers, 
                                   method='POST')
        
        print("   Processing document...")
        with urllib.request.urlopen(req, timeout=120) as response:
            ingest_result = json.loads(response.read().decode('utf-8'))
            print(f"   Status: {response.status}")
            print(f"   Result: {ingest_result}")
            
    except Exception as e:
        print(f"   Ingestion failed: {e}")
        return False
    
    # 少し待機してインデックスが確実に更新されるまで待つ
    print("\n   Waiting 5 seconds for index update...")
    time.sleep(5)
    
    # Test 3: Ask Endpoint - 複数の質問でテスト
    print("\n3. Ask Endpoint Tests...")
    
    test_questions = [
        "RAGシステムとは何ですか？",
        "ベクトル検索について説明してください",
        "ハイブリッド検索の利点は何ですか？",
        "文書の前処理手順を教えてください",
        "リランキングの目的は何ですか？"
    ]
    
    success_count = 0
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n   Question {i}: {question}")
        try:
            ask_data = {"question": question}
            json_data = json.dumps(ask_data).encode('utf-8')
            
            req = urllib.request.Request(f"{base_url}/ask", 
                                       data=json_data, 
                                       headers=headers, 
                                       method='POST')
            
            with urllib.request.urlopen(req, timeout=60) as response:
                if response.status == 200:
                    ask_result = json.loads(response.read().decode('utf-8'))
                    print(f"   Status: {response.status} - SUCCESS")
                    
                    answer = ask_result.get('answer', '')
                    retrieved_docs = ask_result.get('retrieved_docs', [])
                    confidence = ask_result.get('confidence_score', 'N/A')
                    
                    print(f"   Answer length: {len(answer)} characters")
                    print(f"   Answer preview: {answer[:100]}{'...' if len(answer) > 100 else ''}")
                    print(f"   Retrieved docs: {len(retrieved_docs)}")
                    print(f"   Confidence: {confidence}")
                    
                    success_count += 1
                else:
                    print(f"   Status: {response.status} - FAILED")
                    error_content = response.read().decode('utf-8')
                    print(f"   Error: {error_content}")
                
        except urllib.error.HTTPError as e:
            print(f"   HTTP Error {e.code}: {e.reason}")
            error_content = e.read().decode('utf-8')
            print(f"   Error details: {error_content}")
        except Exception as e:
            print(f"   Exception: {e}")
    
    # 結果判定
    print(f"\n=== Test Results ===")
    print(f"Total questions: {len(test_questions)}")
    print(f"Successful answers: {success_count}")
    print(f"Success rate: {success_count/len(test_questions)*100:.1f}%")
    
    if success_count == len(test_questions):
        print("\nALL TESTS PASSED! Ask endpoint is working correctly.")
        return True
    else:
        print(f"\nSOME TESTS FAILED! {len(test_questions) - success_count} out of {len(test_questions)} failed.")
        return False

if __name__ == "__main__":
    print("Starting Ask endpoint test in 3 seconds...")
    time.sleep(3)
    
    success = test_ask_endpoint()
    
    if success:
        print("\nFinal Result: SUCCESS - Ask endpoint is fully functional")
        sys.exit(0)
    else:
        print("\nFinal Result: FAILURE - Ask endpoint has issues")
        sys.exit(1)
