# RAG Prototype - 技術仕様詳細

## システムアーキテクチャ

### 全体構成図
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Client        │    │   FastAPI       │    │   RAG Engine    │
│   (HTTP/REST)   │◄──►│   Server        │◄──►│   (Hybrid)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                        ┌───────▼────────┐      ┌────────▼────────┐
                        │   Auth &       │      │   Vector Store  │
                        │   Rate Limit   │      │   (FAISS)       │
                        └────────────────┘      └─────────────────┘
                                │                        │
                        ┌───────▼────────┐      ┌────────▼────────┐
                        │   Session      │      │   BM25 Store    │
                        │   Logging      │      │   (rank-bm25)   │
                        └────────────────┘      └─────────────────┘
                                                         │
                                                ┌────────▼────────┐
                                                │   Cohere        │
                                                │   Reranker      │
                                                └─────────────────┘
                                                         │
                                                ┌────────▼────────┐
                                                │   Quality       │
                                                │   Gating        │
                                                └─────────────────┘
                                                         │
                                                ┌────────▼────────┐
                                                │   OpenAI        │
                                                │   Generator     │
                                                └─────────────────┘
```

## API仕様詳細

### エンドポイント一覧

| エンドポイント | メソッド | 説明 | 認証 | レート制限 |
|---------------|----------|------|------|------------|
| `/health` | GET | ヘルスチェック | 不要 | なし |
| `/ingest` | POST | 文書インデックス作成 | 必要 | 10/分 |
| `/ask` | POST | 単一質問回答 | 必要 | 60/分 |
| `/batch/ask` | POST | バッチ質問処理 | 必要 | 5/分 |
| `/docs` | GET | OpenAPI文書 | 不要 | なし |

### リクエスト/レスポンス詳細

#### `/ingest` - 文書インジェスト
**リクエスト**:
```json
{
  "documents": [
    {
      "id": "doc001",
      "content": "文書内容...",
      "metadata": {
        "title": "文書タイトル",
        "section": "第1章",
        "source": "法令"
      }
    }
  ],
  "index_name": "main_index",
  "overwrite": false,
  "chunk_size": 500,
  "chunk_overlap": 50
}
```

**レスポンス**:
```json
{
  "status": "success",
  "indexed_count": 42,
  "chunks_created": 156,
  "index_name": "main_index",
  "duration_seconds": 15.3,
  "timestamp": "2025-08-28T10:30:00Z"
}
```

#### `/ask` - 質問回答
**リクエスト**:
```json
{
  "question": "労働時間の上限は何時間ですか？",
  "session_id": "user_001_session_01",
  "max_chunks": 10,
  "include_metadata": true
}
```

**レスポンス**:
```json
{
  "status": "success",
  "answer": "労働基準法により、1日の労働時間は8時間、1週間では40時間が上限とされています。",
  "citations": ["doc001_chunk_03", "doc002_chunk_12"],
  "quality_score": 0.87,
  "retrieved_documents": [
    {
      "id": "doc001_chunk_03",
      "content": "第32条 使用者は、労働者に、休憩時間を除き一週間について四十時間を超えて、労働させてはならない。",
      "score": 0.92,
      "rerank_score": 0.88,
      "metadata": {
        "title": "労働基準法",
        "section": "第32条"
      }
    }
  ],
  "processing_time": {
    "retrieval_ms": 234,
    "reranking_ms": 156,
    "generation_ms": 890,
    "total_ms": 1280
  },
  "session_id": "user_001_session_01",
  "timestamp": "2025-08-28T10:35:00Z"
}
```

#### 品質ゲート失敗時のレスポンス
```json
{
  "status": "insufficient_quality",
  "reason": "最上位文書の関連性が低い（スコア: 0.45 < 0.65）",
  "quality_metrics": {
    "top1_score": 0.45,
    "top3_avg_score": 0.38,
    "section_diversity": 1
  },
  "suggestions": [
    "より具体的な質問をお試しください",
    "キーワードを変更してみてください"
  ],
  "session_id": "user_001_session_01"
}
```

#### `/batch/ask` - バッチ処理
**リクエスト**:
```json
{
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
  ],
  "parallel_processing": true,
  "timeout_seconds": 30
}
```

**レスポンス**:
```json
{
  "status": "completed",
  "total_questions": 2,
  "successful": 2,
  "failed": 0,
  "results": [
    {
      "id": "Q001",
      "status": "success",
      "answer": "1日8時間、週40時間が上限です。",
      "quality_score": 0.89,
      "duration_seconds": 1.2
    },
    {
      "id": "Q002",
      "status": "success", 
      "answer": "時間外労働は25%以上の割増賃金が必要です。",
      "quality_score": 0.85,
      "duration_seconds": 1.4
    }
  ],
  "total_duration_seconds": 1.8,
  "timestamp": "2025-08-28T10:40:00Z"
}
```

## RAG処理フロー詳細

### 1. 文書インジェスト処理
```
入力文書 → パース → チャンク分割 → エンベディング → インデックス保存
    │         │         │           │             │
    │         │         │           │             └── FAISS + BM25
    │         │         │           └── OpenAI API call
    │         │         └── 500文字単位、50文字オーバーラップ
    │         └── Markdown構造解析
    └── 複数形式対応（Markdown、プレーンテキスト）
```

### 2. 質問回答処理
```
質問入力 → エンベディング → ハイブリッド検索 → リランク → 品質ゲート → 回答生成
    │          │              │            │         │           │
    │          │              │            │         │           └── GPT-4o-mini
    │          │              │            │         └── 3つの品質基準
    │          │              │            └── Cohere Rerank
    │          │              └── Vector (0.7) + BM25 (0.3)
    │          └── text-embedding-3-small
    └── 前処理・正規化
```

### 3. 品質ゲーティング詳細

#### 品質判定基準
1. **最上位スコア基準**: `top1_score >= 0.65`
2. **平均スコア基準**: `top3_avg_score >= 0.55`  
3. **多様性基準**: `section_diversity >= 2`

#### セクション多様性計算
```python
def calculate_section_diversity(documents):
    sections = set()
    for doc in documents:
        # メタデータからセクション抽出
        section = doc.get('metadata', {}).get('section')
        if section:
            sections.add(section)
        else:
            # 正規表現パターンでセクション検出
            for pattern in SECTION_PATTERNS:
                if re.search(pattern, doc['content']):
                    sections.add(pattern)
    return len(sections)
```

## パフォーマンス仕様

### 応答時間目標
- **単一質問**: < 5秒 (95%tile)
- **バッチ処理**: < 2秒/質問 (並列処理時)
- **インジェスト**: < 100ms/文書

### スループット目標
- **同時接続**: 最大50接続
- **RPS**: 10 requests/second
- **バッチサイズ**: 最大50質問

### リソース使用量
- **メモリ**: 2-4GB (インデックスサイズ依存)
- **CPU**: 2-4コア推奨
- **ストレージ**: 1-10GB (文書量依存)

## 設定パラメータ詳細

### config.yaml 完全版
```yaml
# サーバー設定
server:
  host: "0.0.0.0"
  port: 8000
  cors_origins: ["*"]
  workers: 1

# OpenAI設定
openai:
  model: "gpt-4o-mini"
  embedding_model: "text-embedding-3-small"
  max_tokens: 1000
  temperature: 0.1
  max_retries: 3
  timeout_seconds: 30

# 生成設定
generation:
  output_length_range:
    min: 100
    max: 800
  constraints:
    max_response_chars: 1000
    require_citations: true
    include_confidence: true

# Cohere設定
cohere:
  model: "rerank-multilingual-v3.0"
  top_k: 10
  max_retries: 3
  timeout_seconds: 15

# 検索設定
search:
  vector_weight: 0.7
  bm25_weight: 0.3
  max_candidates: 50
  top_k: 10
  embedding_cache_size: 10000

# 品質ゲーティング設定
gating:
  min_top1_score: 0.65
  min_top3_avg_score: 0.55
  min_section_diversity: 2
  section_patterns:
    - "第\\d+条"
    - "条文\\d+"
    - "第\\d+章"
    - "\\d+\\."
    - "項目\\d+"
  strict_mode: false

# レート制限設定
rate_limits:
  ask_per_minute: 60
  ingest_per_minute: 10
  batch_ask_per_minute: 5
  window_seconds: 60

# ログ設定
logging:
  retention_days: 30
  log_dir: "logs"
  enable_jsonl: true
  enable_sqlite: true
  log_level: "INFO"
  max_file_size_mb: 100

# インデックス設定
index:
  save_dir: "index"
  embedding_cache_size: 10000
  auto_save: true
  compression: true
  backup_count: 3

# バッチ処理設定
batch:
  max_workers: 4
  timeout_seconds: 30
  max_batch_size: 50
  chunk_size: 10

# チャンク分割設定
chunking:
  default_size: 500
  default_overlap: 50
  min_chunk_size: 100
  max_chunk_size: 1500
  sentence_boundary: true

# セキュリティ設定
security:
  enable_auth: true
  token_header: "Authorization"
  cors_max_age: 86400
  trusted_hosts: ["localhost", "127.0.0.1"]
```

## エラーハンドリング

### エラーコード一覧
| コード | 説明 | 対応方法 |
|--------|------|----------|
| 400 | リクエスト形式エラー | リクエスト内容を確認 |
| 401 | 認証エラー | Bearer tokenを確認 |
| 429 | レート制限超過 | 時間をおいて再実行 |
| 500 | サーバー内部エラー | ログを確認し再起動 |
| 503 | サービス利用不可 | 外部API状況を確認 |

### 典型的なエラーと対応

#### OpenAI API エラー
```json
{
  "error": "OpenAI API error",
  "details": "Rate limit exceeded",
  "retry_after": 60,
  "suggestion": "OpenAI APIの利用制限を確認してください"
}
```

#### Cohere API エラー
```json
{
  "error": "Cohere API error", 
  "details": "Invalid API key",
  "suggestion": "CO_API_KEYを確認してください"
}
```

#### インデックスエラー
```json
{
  "error": "Index not found",
  "details": "No index exists for search",
  "suggestion": "先に/ingestで文書をインデックスしてください"
}
```

## セキュリティ仕様

### 認証・認可
- **Bearer Token認証**: 全APIエンドポイント (除: /health, /docs)
- **トークン設定**: 環境変数 `RAG_API_TOKEN`
- **トークン長**: 32文字以上推奨

### CORS設定
- **Origin制限**: 設定可能 (デフォルト: *)
- **Methods**: GET, POST, OPTIONS
- **Headers**: Authorization, Content-Type

### データ保護
- **ログ暗号化**: 本番環境では実装推奨
- **APIキー保護**: 環境変数での管理必須
- **セッションデータ**: 30日後自動削除

## 運用・監視

### ログ出力
- **アクセスログ**: requests.log
- **エラーログ**: errors.log  
- **セッションログ**: sessions.jsonl
- **パフォーマンスログ**: performance.log

### メトリクス
- **応答時間**: P50, P95, P99
- **スループット**: RPS, 並行数
- **エラー率**: 4xx, 5xx比率
- **品質ゲート**: 通過率、失敗理由

### アラート設定推奨
- 応答時間 > 10秒
- エラー率 > 5%
- メモリ使用量 > 80%
- ディスク使用量 > 90%

## スケーリング考慮事項

### 水平スケーリング
- **ロードバランサー**: nginx推奨
- **セッション管理**: Redis等外部ストア
- **インデックス共有**: 共有ストレージまたはレプリケーション

### 垂直スケーリング
- **CPU**: エンベディング処理負荷
- **メモリ**: インデックスサイズ依存
- **ストレージ**: SSD推奨、インデックス高速アクセス

この技術仕様書により、システムの詳細な理解と適切な運用が可能になります。
