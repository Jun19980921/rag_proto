# RAG要件・技術マッピングまとめ（ポータブル版）
**Spec-Version:** 0.1  
**Updated:** 2025-08-28  
**用途:** 社内規程Q&A（人事・総務向け、事実系）  
**KPI:** 正答≥60% / 出典提示率≥80% / p50≤3秒  
**言語:** 日本語中心＋一部英語  
**運用方針:** ローカル中心＋一部API（開発速度優先・機微は最小限マスク）

---

## 0) 全体像（アーキ図）
```
[コーパス] → [コネクタ層] → [パーサ] → [チャンク/メタ付与]
                     │
                     ├── [BM25] ─┐
                     └── [Embedding→FAISS] ─┤→ [統合/去重] → [再ランク] → [ゲート] → [LLM生成(テンプレ)] → [回答+出典]
                                                           ↑
                                                       [キャッシュ]
```
- 実装基盤: Python 3.11 / **FastAPI** / Uvicorn /（内部配線補助に **LangChain**）  
- 配布/運用: Makefile, Postman/.http, OpenAPI(/docs), 標準テスト, サンプル同梱

---

## 1) データ取り込み（Ingestion）
- **コネクタ層**: `LocalFSConnector`（将来 `GoogleDriveConnector` 追加前提で抽象化）  
- **パーサ（D案）**: PDF=PyMuPDF / DOCX=python-docx / HTML=readability-lxml+BS / MD=markdown-it-py  
- **メタ**: `title, source_url, publisher, updated, license, doc_id`（YAMLフロントマター/sidecar）  
- **差分更新**: `sha1(path+mtime)` で変更検出。`/ingest` または CLI で再取り込み。

## 2) 前処理・分割（Chunking）
- **チャンク**: **800字**、**オーバーラップ120字**（章・節見出しを優先境界に）  
- 正規化: 全角/半角・数値・句読点ゆれ統一（BM25用は原文重視）  
- メタ: `doc_id, section_id(§X.Y), section_path, page, updated, source_url`。

## 3) 検索（Retrieval）
- **Embedding**: OpenAI `text-embedding-3-small`（**キャッシュ有**）  
- **ベクタDB**: **FAISS**（IndexFlatIP, cosine）。ID↔メタはSQLite/JSONで管理。  
- **BM25**: `rank-bm25`（k=20）  
- **ハイブリッド**: BM25 k=20 + ベクター k=20 → **重複排除**  
- **再ランク**: **Cohere Rerank**（候補最大50 → 上位10採用、1文書3件上限）  
- **ゲーティング**: top1≥0.65 & top3平均≥0.55 & **節多様性≥2** を満たさない場合は「わかりません＋必要情報」。

## 4) 生成（LLM + テンプレ）
- **LLM**: OpenAI **gpt-4o-mini**, `temperature=0.2`, `max_output_tokens=600`。  
- **テンプレ**: **要点3つ → 注意点 → 出典**（**300–600字／ですます調**）。  
- **出典書式**: `出典：文書名 §X.Y / 節名（URL）`（章・節は必須）。

## 5) セキュリティ/プライバシ
- **マスキングA（最小限）**: 氏名/メール/電話/社員ID/社名 → `[PERSON]/[MAIL]/[PHONE]/[ID]/[ORG]`。  
  - 公開文書（政府/IPA等）はマスク除外。SOP等の内部想定データは対象。  
- **設定管理**: `.env`（OpenAI/Cohere/RAG_API_TOKEN）＋ `config.yaml`（機能設定）。  
- **API保護**: Bearer固定トークン / CORS許可リスト / レート制限 `/ask 10/min`, `/ingest 2/min`。

## 6) API設計（HTTP REST）
- **エンドポイント**  
  - `POST /ingest` … `{"src":"./corpus_sample"}` で取り込み・索引化  
  - `POST /ask` … `{"id":"Q01","question":"..."}`  
  - `POST /batch/ask` … `{"items":[{"id":"...","question":"..."}, ...]}`（最大50件、w=4並列）  
  - `GET /health` … 200  
- **応答スキーマ（/ask）**  
```json
{
  "answer": "・・・（要点3→注意→出典）",
  "citations": [
    {"doc_id":"...", "title":"...", "section":"§X.Y", "url":"...", "page":12,
     "score_before":0.42, "score_after":0.83}
  ],
  "used_chunks": 10,
  "params": {"bm25_k":20, "vector_k":20, "rerank_topN":50, "context_topN":10, "template_id":"A"},
  "timings_ms": {"retrieve_bm25":120, "retrieve_vector":140, "merge":5, "rerank":210, "build_context":12, "llm_generate":860, "total":1350},
  "models": {"embedding":"openai:text-embedding-3-small", "reranker":"cohere:v3", "llm":"openai:gpt-4o-mini"},
  "masking": {"policy":"minimal", "applied":true},
  "error": null
}
```

## 7) ログ・計測・キャッシュ
- **ログ**: `runs/<YYYYMMDD>/session_<ts>/` に **JSONL＋SQLite**（30日ローテ）。  
  - 記録: params/models、**timings分解**、used_chunks（before/afterスコア）、トークン/概算コスト。  
  - 既定: **回答本文は保存しない**（フラグでON）。
- **キャッシュ**: **埋め込み＋再ランク**（SQLiteキー）。※LLM応答はキャッシュしない。

## 8) 評価・ベンチ（RAG診断との接続）
- **Qセット**: 10問（手順×3／期限×2／数値×2／窓口×1／定義×1／範囲外×1）。`must_include` 1–3語。  
- **ゴールド**: 1–2文＋根拠（文書名 §X.Y / 節名（URL））。  
- **ベンチ**: 10問×2周で、**出典率/Hitの差分**を比較（テンプレorパラメタ“一手”の効果検証）。

## 9) テスト・配布・サンプル
- **標準テスト**: chunker決定性／masking判定／BM25/FAISS簡易R@5／テンプレ3セク必須／E2E(/ingest→/ask)／ゲート動作／/batch/ask／429。  
- **配布**: Makefile（init/run/ingest/bench/test…）、Postmanコレクション＋VS Code `.http`、OpenAPI(/docs)。  
- **サンプル同梱**: `corpus_sample/`（公的資料の抜粋MD 10–20本：各MD冒頭に出典/URL/更新日/ライセンス）＋ `qsets/qset_sample.csv`。

---

## 10) スキル ↔ 採用技術（対応表）
| 領域 | 必要スキル | 採用技術（今回） | 代替/将来 |
|---|---|---|---|
| IR/NLP（検索） | ベクター/距離・BM25・再ランク | OpenAI Emb / **FAISS** / **rank-bm25** / **Cohere Rerank** | Qdrant/pgvector、bge/e5（ローカルEmb）、Jina/BGE Reranker |
| LLM生成 | デコーディング・テンプレ設計 | **OpenAI gpt-4o-mini**, temp=0.2, 300–600字テンプレ | Claude/Gemini、Guardrails |
| 前処理/分割 | 正規化・節抽出 | 800/120、章節優先区切り | 600/100 or 1000/150 |
| パーサ | PDF/DOCX/HTML/MD 抽出 | PyMuPDF / python-docx / readability-lxml+BS / markdown-it-py | pdfplumber（表）/ trafilatura |
| API/サーバ | スキーマ・認証・CORS | **FastAPI** / Uvicorn / Bearer / RateLimit / CORS | Flask/Quart、OAuth2 |
| ログ/評価 | 観測・再現性 | JSONL＋SQLite、timings分解 | Prometheus/Grafana、LangSmith |
| セキュリティ | PIIマスク・鍵管理 | マスキングA、`.env` + `config.yaml` | DLP、Secrets Manager |
| オーケストレーション | 連結・抽象化 | **LangChain（補助）**＋自作配線 | LlamaIndex/Haystack |

---

## 11) 他チャットで使う「キックオフ・プロンプト」例
> このファイルをリポの **docs/specs/rag_requirements_summary.md** に置き、下記を新しいチャットへ送ると迷わず開始できます。

```
あなたは本リポの実装担当です。**docs/specs/rag_requirements_summary.md** を唯一の仕様として扱い、実装を開始してください。

最初に：要点3行・不明点（最大5つ）・実装計画（ステップ順）・ファイル構成ツリーを提示。
Step1：/ingest と /ask を最短で動かす最小コードを出力（パス付き）。依存と起動手順も併記。
仕様優先度：① docs/specs/rag_requirements_summary.md ＞ ② このメッセージ ＞ ③ それ以外。
```

---

## 12) Next 3 Steps（60分）
1. このMDを **docs/specs/** に保存（Spec-Version明記）。  
2. `qset_v1_template.csv` に10問を埋めてベースライン実行。  
3. 回答テンプレを“出典必須”に一手変更 → **差分**（Hit/Citation）を確認。
