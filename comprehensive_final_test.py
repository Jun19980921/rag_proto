#!/usr/bin/env python3
"""
RAGシステムの包括的テストスクリプト
ブラウザでの手動テストをシミュレートし、全エンドポイントをテストします
"""

import requests
import json
import time
from pathlib import Path

BASE_URL = "http://127.0.0.1:8106"
HEADERS = {
    "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
    "Content-Type": "application/json"
}

def test_health():
    """ヘルスチェックエンドポイントをテスト"""
    print("\n=== Health Check Test ===")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Health check passed: {result['status']}")
            return True
        else:
            print(f"❌ Health check failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_ingest():
    """ドキュメント取り込みエンドポイントをテスト"""
    print("\n=== Ingest Test ===")
    
    # テスト用マークダウンファイルを作成
    test_content = """# テストドキュメント

これはRAGシステムのテスト用ドキュメントです。

## 概要
このドキュメントには以下の情報が含まれています：
- 会社の基本情報
- 製品とサービス
- 連絡先情報

## 会社情報
弊社は2020年に設立されたテクノロジー企業です。
主にAI技術の開発と導入支援を行っています。

## 製品・サービス
- RAGシステム開発
- チャットボット構築
- データ分析サービス
- AI コンサルティング

## 連絡先
- 電話: 03-1234-5678
- メール: info@example.com
- 住所: 東京都渋谷区1-2-3
"""
    
    test_file = Path("test_document.md")
    test_file.write_text(test_content, encoding='utf-8')
    
    try:
        data = {"file_path": str(test_file.absolute())}
        response = requests.post(f"{BASE_URL}/ingest", headers=HEADERS, json=data)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Ingest successful: {result['message']}")
            print(f"   Chunks processed: {result['chunks_added']}")
            return True
        else:
            print(f"❌ Ingest failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ingest error: {e}")
        return False
    finally:
        # クリーンアップ
        if test_file.exists():
            test_file.unlink()

def test_ask_endpoint():
    """質問応答エンドポイントをテスト"""
    print("\n=== Ask Endpoint Test ===")
    
    test_questions = [
        "会社はいつ設立されましたか？",
        "どのような製品・サービスを提供していますか？",
        "連絡先を教えてください",
        "この会社の主な事業は何ですか？"
    ]
    
    success_count = 0
    for i, question in enumerate(test_questions, 1):
        print(f"\n--- Question {i}: {question} ---")
        try:
            data = {"question": question}
            response = requests.post(f"{BASE_URL}/ask", headers=HEADERS, json=data)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Answer: {result['answer'][:100]}...")
                print(f"   Citations: {len(result['citations'])}")
                print(f"   Used chunks: {result['used_chunks']}")
                print(f"   Response time: {result['timings_ms']['total']:.1f}ms")
                success_count += 1
            elif response.status_code == 422:
                print(f"❌ Validation error: {response.text}")
                try:
                    error_detail = response.json()
                    print(f"   Error details: {json.dumps(error_detail, indent=2)}")
                except:
                    pass
            else:
                print(f"❌ Request failed: {response.text}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        time.sleep(1)  # レート制限対策
    
    print(f"\n--- Ask Test Summary ---")
    print(f"Success rate: {success_count}/{len(test_questions)} ({success_count/len(test_questions)*100:.1f}%)")
    return success_count == len(test_questions)

def test_batch_ask():
    """バッチ質問応答エンドポイントをテスト"""
    print("\n=== Batch Ask Test ===")
    
    questions = [
        "会社の設立年は？",
        "主なサービスは？",
        "連絡先メールアドレスは？"
    ]
    
    try:
        data = {"questions": questions}
        response = requests.post(f"{BASE_URL}/batch/ask", headers=HEADERS, json=data)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Batch request successful")
            for i, res in enumerate(result['results'], 1):
                print(f"   Answer {i}: {res['answer'][:50]}...")
            return True
        else:
            print(f"❌ Batch request failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Batch request error: {e}")
        return False

def main():
    """メインテスト実行"""
    print("🚀 RAG System Comprehensive Test")
    print("=" * 50)
    
    results = {}
    
    # 1. ヘルスチェック
    results['health'] = test_health()
    
    # 2. ドキュメント取り込み
    results['ingest'] = test_ingest()
    
    # 3. 質問応答
    results['ask'] = test_ask_endpoint()
    
    # 4. バッチ質問応答
    results['batch_ask'] = test_batch_ask()
    
    # 結果サマリー
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 50)
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name.upper()}: {status}")
    
    print(f"\nOverall: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests*100:.1f}%)")
    
    if passed_tests == total_tests:
        print("\n🎉 All tests PASSED! RAG system is working correctly.")
        print("✅ ブラウザでの手動テストと同等の検証が完了しました")
    else:
        print(f"\n⚠️  {total_tests - passed_tests} test(s) FAILED. Please check the logs above.")
    
    return passed_tests == total_tests

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
