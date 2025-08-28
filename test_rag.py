#!/usr/bin/env python3
"""
RAG システム完全テストスクリプト
すべてのエンドポイントを自動でテストします
"""

import requests
import json
import time
import sys

# 設定
BASE_URL = "http://localhost:8000"
AUTH_TOKEN = "abcd1234efgh5678ijkl9012mnop3456"
HEADERS = {
    "Authorization": f"Bearer {AUTH_TOKEN}",
    "Content-Type": "application/json"
}

def test_server_health():
    """サーバーヘルスチェック"""
    try:
        response = requests.get(f"{BASE_URL}/docs")
        print(f"🔍 サーバーヘルスチェック: {response.status_code}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ サーバー接続エラー: {e}")
        return False

def test_ingest():
    """文書取り込みテスト"""
    print("\n📥 === /ingest エンドポイントテスト ===")
    
    # テストファイル一覧
    test_files = [
        "corpus_sample/labor_contract_law.md",
        "corpus_sample/labor_standards_basic.md", 
        "corpus_sample/paid_leave_system.md"
    ]
    
    for file_path in test_files:
        print(f"\n📄 ファイル: {file_path}")
        
        payload = {"file_path": file_path}
        
        try:
            response = requests.post(
                f"{BASE_URL}/ingest", 
                headers=HEADERS,
                json=payload,
                timeout=30
            )
            
            print(f"  ✅ ステータス: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"  📊 処理済みチャンク数: {result.get('chunks_processed', 'N/A')}")
                print(f"  💾 追加されたドキュメント: {result.get('documents_added', 'N/A')}")
            else:
                print(f"  ❌ エラー: {response.text}")
                
        except Exception as e:
            print(f"  ❌ 例外エラー: {e}")

def test_ask():
    """質問回答テスト"""
    print("\n❓ === /ask エンドポイントテスト ===")
    
    # テスト質問一覧
    test_questions = [
        "労働契約の期間について教えてください",
        "有給休暇の取得条件は何ですか？",
        "労働時間の上限規制について説明してください"
    ]
    
    for question in test_questions:
        print(f"\n🤔 質問: {question}")
        
        payload = {"question": question}
        
        try:
            response = requests.post(
                f"{BASE_URL}/ask",
                headers=HEADERS, 
                json=payload,
                timeout=30
            )
            
            print(f"  ✅ ステータス: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"  💭 回答: {result.get('answer', 'N/A')[:200]}...")
                print(f"  🔍 使用された文書数: {len(result.get('retrieved_docs', []))}")
                print(f"  📈 信頼度スコア: {result.get('confidence_score', 'N/A')}")
            else:
                print(f"  ❌ エラー: {response.text}")
                
        except Exception as e:
            print(f"  ❌ 例外エラー: {e}")

def main():
    """メインテスト実行"""
    print("🚀 RAG システム 完全テスト開始")
    print("=" * 50)
    
    # サーバーヘルスチェック
    if not test_server_health():
        print("❌ サーバーに接続できません。サーバーが起動していることを確認してください。")
        sys.exit(1)
    
    # 文書取り込みテスト
    test_ingest()
    
    # 少し待機（インデックス更新のため）
    print("\n⏳ インデックス更新を待機中...")
    time.sleep(3)
    
    # 質問回答テスト
    test_ask()
    
    print("\n🎉 テスト完了！")

if __name__ == "__main__":
    main()
