#!/usr/bin/env python3
"""
最終RAGシステムテスト
PowerShellの問題を避けてPythonで直接テスト
"""

import sys
import time
import json

# urllib.requestを使用（外部ライブラリを避ける）
import urllib.request
import urllib.parse

def test_endpoint(url, data, headers):
    """HTTPリクエストを送信"""
    try:
        # データをJSONにエンコード
        json_data = json.dumps(data).encode('utf-8')
        
        # リクエスト作成
        req = urllib.request.Request(url, data=json_data, headers=headers, method='POST')
        
        # リクエスト送信
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            return response.status, result
            
    except Exception as e:
        return None, str(e)

def main():
    """メインテスト"""
    print("🚀 RAG システム最終テスト")
    print("=" * 50)
    
    BASE_URL = "http://127.0.0.1:8035"
    HEADERS = {
        "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
        "Content-Type": "application/json"
    }
    
    # 1. /ingest テスト
    print("\n📥 /ingest エンドポイントテスト")
    ingest_data = {"file_path": "docs/specs/rag_prototype_impl_prompt.md"}
    
    status, result = test_endpoint(f"{BASE_URL}/ingest", ingest_data, HEADERS)
    
    if status == 200:
        print(f"✅ /ingest 成功 (Status: {status})")
        print(f"📊 処理チャンク数: {result.get('chunks_processed', 'N/A')}")
        print(f"📄 追加文書数: {result.get('documents_added', 'N/A')}")
    else:
        print(f"❌ /ingest 失敗: {result}")
        return
    
    # 少し待機
    print("\n⏳ 3秒待機...")
    time.sleep(3)
    
    # 2. /ask テスト
    print("\n❓ /ask エンドポイントテスト")
    ask_data = {"question": "RAGシステムの主要なコンポーネントは何ですか？"}
    
    status, result = test_endpoint(f"{BASE_URL}/ask", ask_data, HEADERS)
    
    if status == 200:
        print(f"✅ /ask 成功 (Status: {status})")
        answer = result.get('answer', '')
        print(f"💭 回答: {answer[:200]}...")
        print(f"🔍 取得文書数: {len(result.get('retrieved_docs', []))}")
        print(f"📈 信頼度: {result.get('confidence_score', 'N/A')}")
    else:
        print(f"❌ /ask 失敗: {result}")
        return
    
    print("\n🎉 全テスト成功！RAGシステムが正常に動作しています！")

if __name__ == "__main__":
    print("サーバーが http://127.0.0.1:8035 で起動していることを確認してください...")
    print("開始まで3秒待機...")
    time.sleep(3)
    main()
