# RAGプロトタイプ実装依頼プロンプト（Claude Sonnet 4 用）
**使い方**：このコードブロックを **そのまま** Claude Sonnet 4 に貼り付けてください。

---

```text
あなたはシニアエンジニアです。以下の要件で RAG プロトタイプをゼロから実装してください。
目的：社内規程Q&A向けのハイブリッドRAG（評価用）。日本語中心＋一部英語。

【固定方針（重要）】
- Embedding: OpenAI（text-embedding-3-small）→ FAISS(IndexFlatIP, cosine)＋キャッシュ
- BM25: rank-bm25（k=20）
- Hybrid: BM25 k=20 + Vector k=20 → 去重 → Cohere Rerank(top50) → 上位10を文脈、1文書3件上限
- Chunk: 800/120、章・節優先区切り。Parserは PDF(PyMuPDF)/DOCX(python-docx)/HTML(readability-lxml+BS)/MD(markdown-it-py)
- Gating: 厳しめ（top1≥0.65 & top3平均≥0.55 & 節多様性≥2）満たせなければ「わかりません」（不足情報を列挙）
- Generation: OpenAI gpt-4o-mini, temperature 0.2, 出力テンプレ＝要点3→注意→出典（300–600字）
  出典書式：「出典：文書名 §X.Y / 節名（URL）」必須。日本語・ですます調。曖昧なら不足情報を箇条書き。
- Masking: 最小限（個人名/電話/メール/社員ID/社名は [PERSON]/[PHONE]/[MAIL]/[ID]/[ORG] に置換。公開文書は除外）
- API: FastAPI
  - POST /ingest   … `{"src":"./corpus_sample"}` を読み込み、索引を作成
  - POST /ask      … `{"id":"Q01","question":"..."}`
  - POST /batch/ask… `{"items":[{"id":"...","question":"..."}, ...]}` (最大50件)
  - GET  /health   … 200
  応答スキーマ：answer, citations[{doc_id,title,section,url,page,score_before,score_after}], used_chunks, params, timings_ms, models, masking, error
- Auth/CORS/Rate: Bearer固定トークン（32桁ランダム既定）, CORS許可リスト, /ask 10/min・/ingest 2/min
- Config: `.env`(OPENAI_API_KEY, COHERE_API_KEY, RAG_API_TOKEN) + `config.yaml`(k, chunk, models, thresholds, server 等)。環境変数で上書き可。
- Logging: runs/<date>/session_<ts>/ に JSONL + SQLite。30日ローテ。既定で回答本文は保存しない（--store-answer でON）。
- Cache: embeddings.sqlite / rerank.sqlite（LLM応答はキャッシュしない）
- Tests(Standard): chunker決定性・masking・BM25/FAISS簡易R@5・テンプレ3セク必須・E2E(/ingest→/ask)・ゲート・/batch/ask・429
- 配布：Makefile（init/run/ingest/bench/test 等）、Postmanコレクションと .http、OpenAPI(/docs)
- サンプル同梱：corpus_sample/（公的資料の抜粋MD 10–20本・各MD冒頭に出典/URL/更新日/ライセンス記載）、qsets/qset_sample.csv（10問）

【設計・構成（抽象化ポイント）】
- Connector層を分離：`Connector` 抽象 → `LocalFSConnector`（後で `GoogleDriveConnector(folder_id)` を追加可能）
- パイプライン：connector → parser(形式別) → chunker → indexer(FAISS/BM25, cache) → hybrid retrieve → rerank(Cohere) → gating → prompt/LLM → formatter
- /batch/ask はサーバ側で w=4 並列（上限）・タイムアウト30s。クライアントCLIでの並列ベンチも用意。

【ディレクトリ案】
project/
  api/                # FastAPI endpoints, auth, CORS, rate-limit, schemas
  rag/                # retriever, reranker, generator, gating, templates, utils
  connectors/         # LocalFSConnector（抽象含む）
  parsers/            # pdf.py, docx.py, html.py, md.py
  index/              # faiss_store, bm25_store, caches/
  configs/            # .env.example, config.yaml
  corpus_sample/      # 公的資料抜粋MD（出典メタ付）
  qsets/              # qset_sample.csv
  runs/               # (gitignore) JSONL + SQLite
  tests/              # 標準テスト一式
  Makefile, README.md, postman_collection.json, requests.http

【実装手順（順番厳守）】
1) 設計サマリとファイル構成ツリーを出力
2) /ingest と /ask を最短で動かす（FAISS, BM25, Rerank, LLM, テンプレ, ゲーティング）
3) /batch/ask と Logging(JSONL+SQLite)、レート制限・CORS・Bearer認証
4) サンプル同梱（corpus_sample/ と qset_sample.csv）・Makefile・Postman/.http・README・OpenAPI(/docs)
5) Standardテストを追加（chunker決定性、masking、R@5、E2E、ゲート、batch、429）

【READMEに必ず含める項目】
- Quickstart（3手順：init → ingest → ask）
- `.env` と `config.yaml` の項目表
- マスキング/ログポリシー（PIIや本文保存の既定）
- よくあるエラーと対処（APIキー未設定、429、再ランク失敗時のフォールバック など）
- ライセンスと出典表記（公的資料の扱い）

不明点は最小限の質問のみ。まずは /ingest と /ask を最短で動かし、その後 /batch/ask とログ・テストを追加してください。
```
