#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAGシステム完全テスト
サーバーが別プロセスで起動していることを前提
"""
import json
import urllib.request
import time
import sys
import os

# Windowsでの文字化け対策
if os.name == 'nt':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer)
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer)

def test_rag_system():
    """RAGシステムの完全テスト"""
    
    print("RAG System Comprehensive Test")
    print("=" * 50)
    
    base_url = "http://127.0.0.1:8075"
    headers = {
        "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
        "Content-Type": "application/json"
    }
    
    # Test 1: Health Check
    print("\n1. Health Check")
    try:
        req = urllib.request.Request(f"{base_url}/health")
        with urllib.request.urlopen(req, timeout=10) as response:
            health_result = json.loads(response.read().decode('utf-8'))
            print(f"   Status: {response.status}")
            print(f"   Response: {health_result}")
    except Exception as e:
        print(f"   Health check failed: {e}")
        print("   Make sure server is running on port 8075")
        return False
    
    # Test 2: Document Ingestion
    print("\n2. Document Ingestion")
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
            print(f"   Chunks processed: {ingest_result.get('chunks_processed', 'N/A')}")
            print(f"   Documents added: {ingest_result.get('documents_added', 'N/A')}")
            print(f"   Index saved: {ingest_result.get('index_saved', 'N/A')}")
            
    except Exception as e:
        print(f"   Ingestion failed: {e}")
        return False
    
    # Wait for processing
    print("\n   Waiting 3 seconds for index update...")
    time.sleep(3)
    
    # Test 3: Question Answering
    print("\n3. Question Answering")
    
    questions = [
        "RAGシステムの主要コンポーネントは何ですか？",
        "ベクトル検索とはどのような技術ですか？",
        "文書の前処理にはどのような手順が含まれますか？"
    ]
    
    for i, question in enumerate(questions, 1):
        print(f"\n   Question {i}: {question}")
        try:
            ask_data = {"question": question}
            json_data = json.dumps(ask_data).encode('utf-8')
            
            req = urllib.request.Request(f"{base_url}/ask", 
                                       data=json_data, 
                                       headers=headers, 
                                       method='POST')
            
            with urllib.request.urlopen(req, timeout=60) as response:
                ask_result = json.loads(response.read().decode('utf-8'))
                print(f"   Status: {response.status}")
                
                answer = ask_result.get('answer', '')
                print(f"   Answer ({len(answer)} chars):")
                print(f"      {answer[:200]}{'...' if len(answer) > 200 else ''}")
                
                retrieved_docs = ask_result.get('retrieved_docs', [])
                print(f"   Retrieved documents: {len(retrieved_docs)}")
                
                confidence = ask_result.get('confidence_score', 'N/A')
                print(f"   Confidence score: {confidence}")
                
        except Exception as e:
            print(f"   Question {i} failed: {e}")
            return False
    
    # Summary
    print("\n" + "=" * 50)
    print("All tests completed successfully!")
    print("RAG system is fully operational")
    print("Available endpoints:")
    print(f"   - Health: GET {base_url}/health")
    print(f"   - Ingest: POST {base_url}/ingest")
    print(f"   - Ask: POST {base_url}/ask")
    print("Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456")
    
    return True

if __name__ == "__main__":
    print("Starting in 2 seconds...")
    time.sleep(2)
    
    success = test_rag_system()
    
    if success:
        print("\nTest Result: SUCCESS")
        sys.exit(0)
    else:
        print("\nTest Result: FAILURE")
        sys.exit(1)
