import subprocess
import time
import json

# 簡単なHTTPリクエストテスト
def test_with_subprocess():
    """subprocessを使用してcurlでテスト"""
    
    print("🚀 RAG システムテスト開始")
    print("=" * 40)
    
    # まずサーバーに接続テスト
    try:
        result = subprocess.run([
            "powershell", "-Command",
            "try { Invoke-WebRequest -Uri 'http://localhost:8000/docs' -UseBasicParsing } catch { Write-Host 'Server not running' }"
        ], capture_output=True, text=True, timeout=10)
        
        if "200" in result.stdout or "OK" in result.stdout:
            print("✅ サーバー接続確認")
        else:
            print("❌ サーバー接続失敗")
            return
            
    except Exception as e:
        print(f"❌ サーバーテストエラー: {e}")
        return
    
    print("\n📥 /ingest エンドポイントテスト")
    
    # /ingest テスト
    powershell_cmd = '''
$headers = @{
    "Authorization" = "Bearer abcd1234efgh5678ijkl9012mnop3456"
    "Content-Type" = "application/json"
}
$body = '{"file_path": "corpus_sample/labor_contract_law.md"}'

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/ingest" -Method POST -Headers $headers -Body $body -UseBasicParsing
    Write-Host "✅ Status: $($response.StatusCode)"
    Write-Host "📄 Response: $($response.Content)"
} catch {
    Write-Host "❌ Error: $($_.Exception.Message)"
}
'''
    
    try:
        result = subprocess.run([
            "powershell", "-Command", powershell_cmd
        ], capture_output=True, text=True, timeout=30)
        
        print("📤 /ingest 結果:")
        print(result.stdout)
        
        if result.stderr:
            print("⚠️ エラー出力:")
            print(result.stderr)
            
    except Exception as e:
        print(f"❌ /ingest テストエラー: {e}")
    
    # 少し待機
    print("\n⏳ 3秒待機...")
    time.sleep(3)
    
    print("\n❓ /ask エンドポイントテスト")
    
    # /ask テスト
    ask_cmd = '''
$headers = @{
    "Authorization" = "Bearer abcd1234efgh5678ijkl9012mnop3456"
    "Content-Type" = "application/json"
}
$body = '{"question": "労働契約の期間について教えてください"}'

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/ask" -Method POST -Headers $headers -Body $body -UseBasicParsing
    Write-Host "✅ Status: $($response.StatusCode)"
    Write-Host "💭 Response: $($response.Content)"
} catch {
    Write-Host "❌ Error: $($_.Exception.Message)"
}
'''
    
    try:
        result = subprocess.run([
            "powershell", "-Command", ask_cmd
        ], capture_output=True, text=True, timeout=30)
        
        print("📤 /ask 結果:")
        print(result.stdout)
        
        if result.stderr:
            print("⚠️ エラー出力:")
            print(result.stderr)
            
    except Exception as e:
        print(f"❌ /ask テストエラー: {e}")
    
    print("\n🎉 テスト完了！")

if __name__ == "__main__":
    test_with_subprocess()
