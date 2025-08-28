# RAG Prototype - 社内規程Q&Aシステム

ハイブリッドRAG（BM25 + Vector + Rerank）による日本語文書検索・回答システム

## クイックスタート

### 1. 環境準備
```bash
# 依存パッケージインストール
make init

# 環境変数設定（.envファイルを編集）
# OPENAI_API_KEY と COHERE_API_KEY を設定
```

### 2. サーバー起動
```bash
make run
# または回答ログ保存あり: make run-with-logs
```

### 3. 文書インジェスト
```bash
make ingest
```

### 4. 質問テスト
```bash
# 単一質問
make test-ask

# バッチ質問
make test-batch

# ベンチマーク（全サンプル質問）
make bench
```

## API仕様

- `POST /ingest` - 文書インジェスト
- `POST /ask` - 質問応答  
- `POST /batch/ask` - バッチ質問応答（最大50件）
- `GET /health` - ヘルスチェック
- `GET /docs` - OpenAPI仕様（Swagger UI）

### レート制限
- `/ask`: 10回/分
- `/ingest`: 2回/分  
- `/batch/ask`: 5回/分

### ログ機能
- **保存場所**: `runs/<YYYY-MM-DD>/session_<HHMMSS>_<session_id>/`
- **形式**: JSONL（全リクエスト）+ SQLite（構造化メタデータ）
- **回答本文**: 既定では保存しない（`--store-answer`で有効化）
- **保持期間**: 30日（自動削除）

## 設定

### .env (必須項目)
- `OPENAI_API_KEY` - OpenAI APIキー
- `COHERE_API_KEY` - Cohere APIキー  
- `RAG_API_TOKEN` - Bearer認証トークン

### config.yaml (主要設定)
- `retrieval.final_top` - 最終選択チャンク数（既定10）
- `gating.min_top1_score` - top1スコア閾値（既定0.65）
- `generation.temperature` - LLM温度（既定0.2）
- `rate_limits.*_per_minute` - レート制限設定

## アーキテクチャ

1. **ハイブリッド検索**: BM25(k=20) + Vector(k=20) → 重複除去
2. **リランキング**: Cohere Rerank → top50
3. **ゲーティング**: 品質判定（スコア・多様性）
4. **生成**: GPT-4o-mini → 構造化回答（要点・注意・出典）
5. **ログ**: JSONL + SQLite、30日ローテーション

## よくあるエラーと対処

### APIキー未設定
```
Error: API token not configured
```
→ `.env`ファイルに正しいAPIキーを設定してください

### レート制限（429エラー）
```
Rate limit exceeded
```
→ 時間をおいて再試行するか、設定ファイルで制限値を調整してください

### リランキング失敗
リランキングが失敗した場合、自動的にフォールバック（BM25+Vectorスコア）を使用します

## ログとプライバシー

### マスキング対象（既定設定）
- 個人名: `[PERSON]`
- 電話番号: `[PHONE]`  
- メールアドレス: `[MAIL]`
- 社員ID: `[ID]`
- 社名: `[ORG]`（公開文書は除外）

### ログポリシー
- **質問と回答**: 既定では回答本文は保存されません
- **メタデータ**: タイミング、スコア、出典情報は保存されます
- **保持期間**: 30日間（自動削除）

## ライセンスと出典

### サンプル文書
`corpus_sample/`の文書は公的資料（厚生労働省等）から抜粋し、パブリックドメインまたは適切なライセンスで提供されています。各ファイルの冒頭に出典・ライセンス情報を記載しています。

### 本システム
MITライセンス（詳細は LICENSE ファイルを参照）

## プロジェクト管理

### Make コマンド
- `make help` - 利用可能なコマンド一覧
- `make logs` - 最近のログディレクトリ表示
- `make clean` - 生成ファイル削除
- `make stats` - プロジェクト統計

## Step2 完了

✅ **バッチ処理**: `/batch/ask`（最大50件、並列w=4、タイムアウト30s）  
✅ **詳細ログ**: JSONL + SQLite、30日ローテーション  
✅ **レート制限**: エンドポイント別制限、429エラー対応  
✅ **CORS強化**: オリジン指定、認証ヘッダー対応  
✅ **プロジェクト管理**: Makefileによる統合コマンド  
✅ **サンプル**: 10問のQ&Aセット、HTTPテストファイル  

**次のステップ**: Postmanコレクション、OpenAPI拡張、Standardテスト実装
