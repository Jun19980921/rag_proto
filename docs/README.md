# RAG Prototype - モジュール構成と操作ガイド

## プロジェクト概要

本プロジェクトは、ハイブリッド検索（ベクトル検索 + BM25）とCohere rerank、品質ゲーティングを組み合わせた高精度RAGシステムのプロトタイプです。

## ディレクトリ構成

```
rag_proto/
├── api/                    # FastAPI Webアプリケーション
│   ├── main.py            # メインAPIサーバー
│   ├── schemas.py         # Pydanticスキーマ定義
│   ├── auth.py           # Bearer認証
│   ├── rate_limit.py     # レート制限
│   ├── session_logging.py # セッションログ機能
│   └── batch.py          # バッチ処理
├── rag/                   # RAGコア機能
│   ├── retriever.py      # ハイブリッド検索
│   ├── reranker.py       # Cohereリランキング
│   ├── gating.py         # 品質ゲーティング
│   ├── generator.py      # LLM応答生成
│   └── templates.py      # プロンプトテンプレート
├── index/                 # インデックス管理
│   ├── faiss_store.py    # FAISSベクトルストア
│   └── bm25_store.py     # BM25キーワードストア
├── parsers/              # ドキュメントパーサー
│   └── md.py            # Markdownパーサー
├── corpus_sample/        # サンプル文書
├── tests/                # テストスイート
├── postman/              # Postmanコレクション
├── logs/                 # ログファイル
├── runs/                 # ベンチマーク結果
└── docs/                 # ドキュメント
    └── specs/           # 仕様書
```

## 各モジュールの詳細説明

### 1. APIレイヤー (`api/`)

#### `api/main.py` - メインAPIサーバー
**役割**: FastAPIアプリケーションのエントリーポイント
**機能**:
- `/health` - サーバーヘルスチェック
- `/ingest` - 文書インデックス作成
- `/ask` - 単一質問回答
- `/batch/ask` - バッチ質問処理

**起動方法**:
```bash
# 仮想環境をactivate
conda activate rag_proto

# サーバー起動
python -m api.main

# または
make run
```

#### `api/schemas.py` - データスキーマ定義
**役割**: リクエスト/レスポンスのPydanticスキーマ定義
**主要スキーマ**:
- `IngestRequest` - 文書インジェストリクエスト
- `AskRequest` - 質問リクエスト
- `AskResponse` - 回答レスポンス
- `BatchAskRequest` - バッチ処理リクエスト

#### `api/auth.py` - 認証機能
**役割**: Bearer token認証
**設定**: `.env`ファイルの`RAG_API_TOKEN`で認証トークンを設定

#### `api/rate_limit.py` - レート制限
**役割**: エンドポイント別のレート制限
**制限値**:
- `/ask`: 60回/分
- `/ingest`: 10回/分
- `/batch/ask`: 5回/分

#### `api/session_logging.py` - ログ機能
**役割**: リクエスト/レスポンスのログ記録
**出力形式**:
- JSONL形式 (`logs/sessions.jsonl`)
- SQLite DB (`logs/sessions.db`)

#### `api/batch.py` - バッチ処理
**役割**: 複数質問の並列処理
**設定**: 最大4ワーカー、30秒タイムアウト

### 2. RAGコア機能 (`rag/`)

#### `rag/retriever.py` - ハイブリッド検索
**役割**: ベクトル検索とBM25の組み合わせ検索
**機能**:
- OpenAI Embeddingsによるベクトル化
- FAISSとBM25の結果統合
- 重み付き結合 (vector: 0.7, BM25: 0.3)

**使用方法**:
```python
retriever = HybridRetriever(config)
retriever.build_index(chunks)  # インデックス構築
results = retriever.search(query, top_k=10)  # 検索実行
```

#### `rag/reranker.py` - Cohereリランキング
**役割**: Cohere Rerank APIによる検索結果の再順序付け
**機能**:
- 検索結果の関連性スコア再計算
- 上位候補の精度向上

#### `rag/gating.py` - 品質ゲーティング
**役割**: 回答品質の事前判定
**判定基準**:
- 最上位スコア ≥ 0.65
- 上位3件平均スコア ≥ 0.55
- セクション多様性 ≥ 2

#### `rag/generator.py` - LLM応答生成
**役割**: GPT-4o-miniによる回答生成
**機能**:
- プロンプトテンプレート適用
- 引用情報付き回答生成

#### `rag/templates.py` - プロンプトテンプレート
**役割**: LLM用のプロンプト管理
**テンプレート種類**:
- 基本回答テンプレート
- 引用付きテンプレート

### 3. インデックス管理 (`index/`)

#### `index/faiss_store.py` - FAISSベクトルストア
**役割**: ベクトル検索用インデックス管理
**機能**:
- FAISS IndexFlatIPによる高速ベクトル検索
- インデックス保存/読み込み

#### `index/bm25_store.py` - BM25キーワードストア
**役割**: キーワード検索用インデックス管理
**機能**:
- rank-bm25による日本語対応キーワード検索
- TinySegmenterによる日本語分かち書き

### 4. パーサー (`parsers/`)

#### `parsers/md.py` - Markdownパーサー
**役割**: Markdownファイルの構造化パース
**機能**:
- 見出し構造の解析
- メタデータ抽出
- チャンク分割

### 5. テストスイート (`tests/`)

#### テスト構成
- `test_retriever.py` - 検索機能テスト
- `test_reranker.py` - リランク機能テスト
- `test_gating.py` - 品質ゲーティングテスト
- `test_api_endpoints.py` - APIエンドポイントテスト
- `test_performance.py` - パフォーマンステスト

**テスト実行**:
```bash
# 全テスト実行
make test

# 単体テストのみ
make test-unit

# APIテストのみ
make test-api

# パフォーマンステスト
make test-performance
```

## 設定ファイル

### `.env` - 環境変数設定
```env
OPENAI_API_KEY=your_openai_api_key_here
CO_API_KEY=your_cohere_api_key_here
RAG_API_TOKEN=your_bearer_token_here
```

### `config.yaml` - システム設定
主要設定項目:
- OpenAI/Cohereモデル設定
- 検索重みパラメータ
- 品質ゲーティング閾値
- レート制限値

## 基本操作フロー

### 1. 環境セットアップ
```bash
# 仮想環境作成・activate
conda activate rag_proto

# 依存関係インストール
pip install -r requirements.txt

# 設定ファイル編集
# .env にAPIキーを設定
```

### 2. サーバー起動
```bash
# サーバー起動
python -m api.main

# バックグラウンド起動
nohup python -m api.main &
```

### 3. 文書インジェスト
```bash
# サンプル文書のインジェスト
make ingest

# または直接API呼び出し
curl -X POST "http://localhost:8000/ingest" \
  -H "Authorization: Bearer your_token" \
  -H "Content-Type: application/json" \
  -d '{"src": "./corpus_sample"}'
```

### 4. 質問回答テスト
```bash
# 単一質問テスト
make test-ask

# バッチ質問テスト
make test-batch

# 直接API呼び出し
curl -X POST "http://localhost:8000/ask" \
  -H "Authorization: Bearer your_token" \
  -H "Content-Type: application/json" \
  -d '{"question": "労働時間の上限は？", "session_id": "test01"}'
```

### 5. ベンチマーク実行
```bash
# ベンチマーク実行
python benchmark.py --questions qset_sample.csv --output runs/benchmark_001.json

# 結果確認
cat runs/benchmark_001.json
```

## トラブルシューティング

### よくある問題と解決方法

1. **サーバー起動エラー**
   ```bash
   # 仮想環境の確認
   conda activate rag_proto
   python -c "import fastapi; print('OK')"
   
   # 必要パッケージの再インストール
   pip install -r requirements.txt
   ```

2. **APIキーエラー**
   ```bash
   # .envファイルの確認
   cat .env
   
   # 環境変数の確認
   echo $OPENAI_API_KEY
   ```

3. **インデックスエラー**
   ```bash
   # インデックスディレクトリの確認
   ls -la index/
   
   # インデックス再構築
   rm -rf index/*
   make ingest
   ```

4. **メモリ不足**
   ```bash
   # Pythonプロセスの確認
   ps aux | grep python
   
   # メモリ使用量確認
   free -h
   ```

## 開発・拡張ガイド

### 新機能追加手順

1. **新エンドポイント追加**
   - `api/main.py`にルート追加
   - `api/schemas.py`にスキーマ定義
   - テストを`tests/`に追加

2. **新RAG機能追加**
   - `rag/`下に新モジュール作成
   - `api/main.py`で統合
   - 設定を`config.yaml`に追加

3. **新パーサー追加**
   - `parsers/`下に新パーサー作成
   - ドキュメント形式対応拡張

### デバッグ方法

1. **ログ確認**
   ```bash
   # セッションログ確認
   tail -f logs/sessions.jsonl
   
   # サーバーログ確認
   tail -f logs/server.log
   ```

2. **APIテスト**
   ```bash
   # Swagger UI
   open http://localhost:8000/docs
   
   # 直接テスト
   curl -X GET "http://localhost:8000/health"
   ```

3. **コンポーネント個別テスト**
   ```bash
   # 検索テスト
   python -m pytest tests/test_retriever.py -v
   
   # API テスト
   python -m pytest tests/test_api_endpoints.py -v
   ```

## パフォーマンス最適化

### 推奨設定

1. **インデックスサイズ**: 10,000文書以下推奨
2. **並列処理**: 4ワーカー（CPUコア数に応じて調整）
3. **メモリ**: 最低8GB推奨
4. **ストレージ**: SSD推奨（インデックス読み込み高速化）

### モニタリング

- **応答時間**: 単一質問 < 5秒
- **スループット**: 10req/sec推奨
- **メモリ使用量**: < 4GB
- **品質ゲート通過率**: > 80%

これで本RAGプロトタイプシステムの完全な操作ガイドとモジュール説明が完成しました。
