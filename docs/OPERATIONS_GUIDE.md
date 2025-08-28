# RAG Prototype - 操作手順書

## クイックスタートガイド

### 前提条件
- Python 3.10以上
- Anaconda/Miniconda
- OpenAI APIキー
- Cohere APIキー (オプション)

### 1. 環境セットアップ

#### Step 1: プロジェクトディレクトリに移動
```powershell
cd C:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto
```

#### Step 2: 仮想環境の確認・Activate
```powershell
# 仮想環境の存在確認
conda info --envs

# rag_proto環境をactivate
conda activate rag_proto

# Pythonパスの確認
python -c "import sys; print(sys.executable)"
# 出力例: C:\Users\june7\Anaconda3\envs\rag_proto\python.exe
```

#### Step 3: 依存関係の確認
```powershell
# 必要パッケージの確認
pip list | findstr -i "fastapi openai cohere"

# 不足している場合は再インストール
pip install -r requirements.txt
```

#### Step 4: 設定ファイルの準備
```powershell
# .envファイルの確認
type .env

# APIキーが設定されているかチェック
# OPENAI_API_KEY=sk-...
# CO_API_KEY=...
# RAG_API_TOKEN=...
```

### 2. サーバー起動

#### 推奨方法: 直接Python実行
```powershell
# 仮想環境のPythonを直接使用
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m api.main
```

#### 成功時の出力例
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
Existing index loaded successfully
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

#### 失敗時のトラブルシューティング

**Case 1: ModuleNotFoundError: No module named 'fastapi'**
```powershell
# 仮想環境が正しくactivateされていない
conda activate rag_proto
pip install fastapi uvicorn
```

**Case 2: OpenAI API Key Error**
```powershell
# .envファイルの確認と修正
notepad .env

# 環境変数の再読み込み
# サーバーを再起動
```

**Case 3: Cohere API Key Error**
```powershell
# CO_API_KEYの設定確認
echo $env:CO_API_KEY

# .envファイルでCO_API_KEYを設定
```

### 3. 動作確認

#### Step 1: ヘルスチェック
```powershell
# 新しいPowerShellウィンドウで実行
curl -X GET "http://localhost:8000/health"
```

**期待される応答:**
```json
{
  "status": "healthy",
  "timestamp": "2025-08-28T10:30:00Z",
  "version": "1.0.0"
}
```

#### Step 2: OpenAPI ドキュメント確認
ブラウザで以下にアクセス:
```
http://localhost:8000/docs
```

### 4. 文書インジェスト

#### サンプル文書のインジェスト
```powershell
curl -X POST "http://localhost:8000/ingest" `
  -H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" `
  -H "Content-Type: application/json" `
  -d '{
    "documents": [
      {
        "id": "test_doc_001",
        "content": "労働基準法第32条では、使用者は労働者に対し、休憩時間を除き1週間について40時間を超えて労働させてはならないと定めています。",
        "metadata": {
          "title": "労働基準法",
          "section": "第32条",
          "source": "法令"
        }
      }
    ],
    "index_name": "test_index",
    "overwrite": true
  }'
```

#### ディレクトリからの一括インジェスト
```powershell
curl -X POST "http://localhost:8000/ingest" `
  -H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" `
  -H "Content-Type: application/json" `
  -d '{"src": "./corpus_sample"}'
```

### 5. 質問回答テスト

#### 単一質問テスト
```powershell
curl -X POST "http://localhost:8000/ask" `
  -H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" `
  -H "Content-Type: application/json" `
  -d '{
    "question": "労働時間の上限は何時間ですか？",
    "session_id": "test_session_001"
  }'
```

#### バッチ質問テスト
```powershell
curl -X POST "http://localhost:8000/batch/ask" `
  -H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" `
  -H "Content-Type: application/json" `
  -d '{
    "questions": [
      {
        "id": "Q001",
        "question": "労働時間の上限は？",
        "session_id": "batch_001"
      },
      {
        "id": "Q002",
        "question": "時間外労働の割増賃金は？",
        "session_id": "batch_002"
      }
    ]
  }'
```

### 6. ログの確認

#### セッションログの確認
```powershell
# JSON Lines形式のログ
Get-Content logs\sessions.jsonl | Select-Object -Last 5

# SQLiteデータベース（SQLite CLIが必要）
sqlite3 logs\sessions.db "SELECT * FROM sessions ORDER BY timestamp DESC LIMIT 5;"
```

#### リアルタイムログ監視
```powershell
# PowerShellでのリアルタイムログ監視
Get-Content logs\sessions.jsonl -Wait
```

## 高度な操作

### 1. カスタム設定での起動

#### 設定ファイルの変更
```powershell
# config.yamlを編集
notepad config.yaml

# 主要な設定項目:
# - search.vector_weight: ベクトル検索重み
# - search.bm25_weight: BM25検索重み  
# - gating.min_top1_score: 品質ゲート閾値
# - rate_limits.*: レート制限値
```

#### 回答ログ保存モードでの起動
```powershell
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m api.main --store-answer
```

### 2. ベンチマークテスト

#### ベンチマーク実行
```powershell
# サンプル質問セットでベンチマーク
python benchmark.py --questions qset_sample.csv --output runs\benchmark_001.json

# 結果確認
type runs\benchmark_001.json
```

#### カスタム質問セットでのベンチマーク
```powershell
# CSV形式: question,expected_answer,category
echo "労働時間の上限は？,8時間/日,labor_law" > custom_questions.csv
echo "有給休暇の付与日数は？,年10日以上,leave_policy" >> custom_questions.csv

python benchmark.py --questions custom_questions.csv --output runs\custom_benchmark.json
```

### 3. テスト実行

#### 全テストの実行
```powershell
# 全テストスイート実行
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m pytest tests\ -v

# 特定テストのみ実行
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m pytest tests\test_retriever.py -v

# APIテストのみ実行
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m pytest tests\test_api_endpoints.py -v
```

#### カバレッジ付きテスト
```powershell
# カバレッジレポート生成
pip install pytest-cov
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m pytest tests\ --cov=. --cov-report=html

# カバレッジレポート確認
start htmlcov\index.html
```

### 4. インデックス管理

#### インデックスのバックアップ
```powershell
# インデックスディレクトリのバックアップ
xcopy index backup_index\ /E /H /K

# 日付付きバックアップ
$date = Get-Date -Format "yyyyMMdd_HHmmss"
xcopy index "backup_index_$date\" /E /H /K
```

#### インデックスの再構築
```powershell
# 既存インデックスの削除
Remove-Item index\* -Recurse -Force

# 文書の再インジェスト
curl -X POST "http://localhost:8000/ingest" `
  -H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" `
  -H "Content-Type: application/json" `
  -d '{"src": "./corpus_sample", "overwrite": true}'
```

### 5. パフォーマンス監視

#### リソース監視
```powershell
# Pythonプロセスの確認
Get-Process python

# メモリ使用量確認
Get-Process python | Select-Object ProcessName, Id, WorkingSet

# CPU使用率確認
Get-Counter "\Process(python)\% Processor Time"
```

#### 応答時間測定
```powershell
# PowerShellでの簡易応答時間測定
$start = Get-Date
curl -X POST "http://localhost:8000/ask" `
  -H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" `
  -H "Content-Type: application/json" `
  -d '{"question": "テスト質問", "session_id": "perf_test"}' | Out-Null
$end = Get-Date
$duration = $end - $start
Write-Host "Response time: $($duration.TotalMilliseconds) ms"
```

## トラブルシューティング

### よくある問題と解決手順

#### 問題1: サーバーが起動しない
```powershell
# 1. 仮想環境の確認
conda activate rag_proto
python -c "import fastapi; print('FastAPI OK')"

# 2. ポートの確認
netstat -an | findstr :8000

# 3. 設定ファイルの確認
python -c "import yaml; print(yaml.safe_load(open('config.yaml')))"

# 4. 環境変数の確認
python -c "import os; print(f'OPENAI_API_KEY: {bool(os.getenv(\"OPENAI_API_KEY\"))}')"
```

#### 問題2: API呼び出しがエラーになる
```powershell
# 1. サーバーステータス確認
curl -X GET "http://localhost:8000/health"

# 2. 認証トークン確認
echo $env:RAG_API_TOKEN

# 3. リクエスト形式確認
# JSONが正しい形式かチェック
```

#### 問題3: 質問に回答されない
```powershell
# 1. インデックス存在確認
ls index\

# 2. 品質ゲート設定確認
python -c "import yaml; config=yaml.safe_load(open('config.yaml')); print(config['gating'])"

# 3. ログ確認
Get-Content logs\sessions.jsonl | Select-Object -Last 1 | ConvertFrom-Json
```

#### 問題4: パフォーマンスが悪い
```powershell
# 1. リソース使用量確認
Get-Process python | Select-Object ProcessName, Id, WorkingSet, CPU

# 2. インデックスサイズ確認
Get-ChildItem index\ -Recurse | Measure-Object -Property Length -Sum

# 3. 設定最適化
# config.yamlで以下を調整:
# - search.max_candidates: 削減
# - batch.max_workers: CPU数に調整
# - index.embedding_cache_size: メモリに応じて調整
```

### ログレベル設定
```powershell
# デバッグログ有効化
$env:LOG_LEVEL = "DEBUG"
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m api.main

# ログファイル確認
Get-Content logs\debug.log -Wait
```

## メンテナンス作業

### 定期メンテナンス

#### 1. ログローテーション
```powershell
# 古いログの圧縮・削除
$date = (Get-Date).AddDays(-30)
Get-ChildItem logs\ -Filter "*.log" | Where-Object {$_.LastWriteTime -lt $date} | Remove-Item

# ログサイズ確認
Get-ChildItem logs\ | Measure-Object -Property Length -Sum
```

#### 2. インデックス最適化
```powershell
# インデックスサイズ確認
Get-ChildItem index\ -Recurse | Measure-Object -Property Length -Sum

# 必要に応じて再構築
# curl -X POST "http://localhost:8000/ingest" ...
```

#### 3. パフォーマンス統計
```powershell
# セッションログからパフォーマンス統計取得
Get-Content logs\sessions.jsonl | 
  ConvertFrom-Json | 
  Measure-Object -Property duration_seconds -Average -Maximum -Minimum
```

### バックアップ・復旧

#### フルバックアップ
```powershell
$date = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = "backup_$date"

mkdir $backupDir
xcopy index "$backupDir\index\" /E /H /K
xcopy logs "$backupDir\logs\" /E /H /K  
xcopy config.yaml "$backupDir\"
xcopy .env "$backupDir\"

echo "Backup completed: $backupDir"
```

#### 復旧手順
```powershell
# 1. サーバー停止
# Ctrl+C または プロセス終了

# 2. バックアップからの復旧
$backupDir = "backup_20250828_103000"  # 復旧したいバックアップを指定
xcopy "$backupDir\index\" index\ /E /H /K /Y
xcopy "$backupDir\logs\" logs\ /E /H /K /Y
xcopy "$backupDir\config.yaml" . /Y

# 3. サーバー再起動
C:\Users\june7\Anaconda3\envs\rag_proto\python.exe -m api.main
```

この操作手順書により、RAGプロトタイプシステムの日常的な運用と管理が可能になります。
