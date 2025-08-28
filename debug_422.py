#!/usr/bin/env python3
"""
422エラー詳細調査スクリプト
"""

import json
import urllib.request
import urllib.error

def test_ingest():
    """インジェストエンドポイントテスト"""
    
    # テストデータ
    data = {"file_path": "corpus_sample/labor_contract_law.md"}
    headers = {
        "Authorization": "Bearer abcd1234efgh5678ijkl9012mnop3456",
        "Content-Type": "application/json"
    }
    
    # JSONエンコード
    json_data = json.dumps(data).encode('utf-8')
    
    # リクエスト作成
    req = urllib.request.Request(
        "http://127.0.0.1:8014/ingest", 
        data=json_data, 
        headers=headers, 
        method='POST'
    )
    
    try:
        print("📤 送信データ:", data)
        print("📤 送信ヘッダー:", headers)
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            print("✅ 成功:", result)
            return True
            
    except urllib.error.HTTPError as e:
        print(f"❌ HTTPエラー {e.code}: {e.reason}")
        try:
            error_body = e.read().decode('utf-8')
            print("📄 エラー詳細:", error_body)
        except:
            print("📄 エラー詳細取得失敗")
        return False
        
    except Exception as e:
        print(f"❌ その他エラー: {e}")
        return False

if __name__ == "__main__":
    print("🔍 422エラー詳細調査")
    print("=" * 40)
    test_ingest()
