import subprocess
import time
import sys
import signal
import os

def start_server():
    """RAGサーバーを開始"""
    print("🚀 Starting RAG server...")
    
    # サーバー起動コマンド（PowerShell経由）
    rag_path = r"c:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto"
    cmd = [
        "powershell", "-Command",
        f"cd '{rag_path}'; " +
        "conda activate rag_proto; " +
        "$env:PYTHONPATH='c:\\Users\\june7\\Documents\\01_Python\\02_Rag_Diagnostic\\rag_proto'; " +
        "uvicorn api.main:app --host 127.0.0.1 --port 8065"
    ]
    
    # 環境変数設定
    env = os.environ.copy()
    # env["PYTHONPATH"] = r"c:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto"
    
    # サーバー起動
    process = subprocess.Popen(
        cmd,
        # cwd=r"c:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto",
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )
    
    print(f"📍 Server started with PID: {process.pid}")
    print("⏳ Waiting for server to be ready...")
    
    # サーバーが起動するまで待機
    for i in range(30):  # 30秒まで待機
        if process.poll() is not None:
            print("❌ Server process terminated early")
            output, _ = process.communicate()
            print(f"Output: {output}")
            return None
        
        # サーバーの応答をチェック
        try:
            import urllib.request
            req = urllib.request.Request("http://127.0.0.1:8065/health")
            with urllib.request.urlopen(req, timeout=2) as response:
                if response.status == 200:
                    print("✅ Server is ready!")
                    return process
        except:
            pass
        
        time.sleep(1)
        print(f"   Waiting... ({i+1}/30)")
    
    print("❌ Server failed to start within 30 seconds")
    process.terminate()
    return None

def run_tests():
    """テストを実行"""
    print("🧪 Running comprehensive tests...")
    
    # テスト実行
    rag_path = r"c:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto"
    result = subprocess.run([
        "powershell", "-Command",
        f"cd '{rag_path}'; " +
        "conda activate rag_proto; " +
        "$env:PYTHONPATH='c:\\Users\\june7\\Documents\\01_Python\\02_Rag_Diagnostic\\rag_proto'; " +
        "python comprehensive_test.py"
    ], 
    # cwd=r"c:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto",
    capture_output=True,
    text=True
    )
    
    print(f"Test exit code: {result.returncode}")
    print(f"Test output:\n{result.stdout}")
    if result.stderr:
        print(f"Test errors:\n{result.stderr}")
    
    return result.returncode == 0

def main():
    """メイン実行"""
    print("=" * 60)
    print("🎯 RAG System Complete Test Runner")
    print("=" * 60)
    
    # サーバー起動
    server_process = start_server()
    if not server_process:
        print("💥 Failed to start server. Exiting.")
        return False
    
    try:
        # テスト実行
        success = run_tests()
        
        if success:
            print("\n🎉 All tests passed!")
        else:
            print("\n💥 Some tests failed!")
        
        return success
        
    finally:
        # サーバー停止
        print("\n🛑 Stopping server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=10)
            print("✅ Server stopped gracefully")
        except subprocess.TimeoutExpired:
            print("⚠️ Force killing server...")
            server_process.kill()
            server_process.wait()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
