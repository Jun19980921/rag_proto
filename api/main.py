from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import yaml
import os
from dotenv import load_dotenv
import time
import glob
import argparse
import asyncio

from api.schemas import *
from api.auth import verify_token
from api.rate_limit import RateLimiter, rate_limit_dependency, set_rate_limiter
from api.session_logging import SessionLogger
from api.batch import BatchProcessor
from rag.retriever import HybridRetriever
from rag.reranker import CohereReranker
from rag.gating import QualityGating
from rag.generator import LLMGenerator
from parsers.md import MarkdownParser

# 設定読み込み
load_dotenv(".env")

with open("config.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

# コマンドライン引数処理
parser = argparse.ArgumentParser()
parser.add_argument("--store-answer", action="store_true", help="Store full answers in logs")
args, unknown = parser.parse_known_args()

# FastAPIアプリ
app = FastAPI(
    title="RAG Prototype API",
    description="""
    ## 社内規程Q&A向けハイブリッドRAGシステム
    
    ### 主な機能
    - **ハイブリッド検索**: BM25 + ベクトル検索 + Cohere Rerank
    - **品質ゲーティング**: 信頼度・多様性による回答品質管理
    - **バッチ処理**: 最大50件の並列質問処理
    - **詳細ログ**: JSONL + SQLite による実行ログ記録
    
    ### 認証
    全てのエンドポイント（/health除く）でBearer認証が必要です。
    
    ### レート制限
    - `/ask`: 10回/分
    - `/ingest`: 2回/分  
    - `/batch/ask`: 5回/分
    
    ### エラーハンドリング
    - **400**: リクエスト形式エラー
    - **401**: 認証エラー
    - **429**: レート制限超過
    - **500**: サーバー内部エラー
    """,
    version="1.0.0",
    contact={
        "name": "RAG Prototype Support",
        "email": "support@example.com"
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT"
    }
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=config['server']['cors_origins'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# グローバル変数
retriever = None
reranker = None
gating = None
generator = None
indexed_chunks = []
rate_limiter = None
session_logger = None
batch_processor = None

def initialize_rag_components():
    """RAGコンポーネント初期化"""
    global retriever, reranker, gating, generator, rate_limiter, session_logger, batch_processor
    
    retriever = HybridRetriever(config)
    reranker = CohereReranker(config)
    gating = QualityGating(config)
    generator = LLMGenerator(config)
    rate_limiter = RateLimiter(config)
    session_logger = SessionLogger(config, store_answer=args.store_answer)
    batch_processor = BatchProcessor(max_workers=4, timeout_seconds=30)

@app.on_event("startup")
async def startup_event():
    """アプリ起動時の初期化"""
    initialize_rag_components()
    
    # レートリミッターを設定
    set_rate_limiter(rate_limiter)
    
    # 古いログクリーンアップ
    SessionLogger.cleanup_old_logs(retention_days=30)
    
    # 既存インデックスの読み込み試行
    try:
        retriever.load_index("index/main")
        print("Existing index loaded successfully")
    except:
        print("No existing index found")

@app.get("/health", 
         response_model=HealthResponse,
         tags=["System"],
         summary="ヘルスチェック",
         description="システムの稼働状況を確認します")
async def health_check():
    """ヘルスチェック"""
    return HealthResponse(status="ok", timestamp=datetime.now())

@app.post("/ingest", 
          response_model=dict,
          tags=["Document Management"],
          summary="文書インジェスト",
          description="指定ディレクトリの文書を読み込み、検索インデックスを構築します")
async def ingest_documents(request: IngestRequest, 
                          req: Request,
                          token: str = Depends(verify_token),
                          rate_info = Depends(rate_limit_dependency("ingest"))):
    """文書インジェスト"""
    global indexed_chunks
    
    start_time = time.time()
    client_info = f"{req.client.host}:{req.headers.get('user-agent', '')[:50]}"
    
    try:
        # ファイルまたはディレクトリの処理
        if request.file_path.endswith('.md'):
            # 単一ファイルの場合
            if not os.path.exists(request.file_path):
                raise HTTPException(status_code=400, detail=f"File not found: {request.file_path}")
            md_files = [request.file_path]
        else:
            # ディレクトリの場合
            md_files = glob.glob(os.path.join(request.file_path, "*.md"))
            if not md_files:
                raise HTTPException(status_code=400, detail=f"No markdown files found in {request.file_path}")
        
        parser = MarkdownParser(config)
        all_chunks = []
        
        for md_file in md_files:
            chunks = parser.parse_file(md_file)
            all_chunks.extend(chunks)
        
        if not all_chunks:
            raise HTTPException(status_code=400, detail="No content could be extracted from files")
        
        # インデックス構築
        retriever.build_index(all_chunks)
        
        # インデックス保存
        os.makedirs("index", exist_ok=True)
        retriever.save_index("index/main")
        
        indexed_chunks = all_chunks
        processing_time = (time.time() - start_time) * 1000
        
        response_data = {
            "status": "success",
            "processed_files": len(md_files),
            "total_chunks": len(all_chunks),
            "processing_time_ms": processing_time
        }
        
        # ログ記録
        session_logger.log_request("/ingest", request.dict(), response_data, processing_time, client_info)
        
        return response_data
        
    except Exception as e:
        import traceback
        error_detail = f"Ingestion failed: {str(e)}\nTraceback: {traceback.format_exc()}"
        print(f"ERROR in /ingest: {error_detail}")  # デバッグ用ログ
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

@app.post("/ask", 
          response_model=AskResponse,
          tags=["Question Answering"],
          summary="質問応答",
          description="社内規程に関する質問に対して、検索結果を基に回答を生成します")
async def ask_question(request: AskRequest, 
                      req: Request,
                      token: str = Depends(verify_token),
                      rate_info = Depends(rate_limit_dependency("ask"))):
    """質問応答"""
    if not indexed_chunks:
        raise HTTPException(status_code=400, detail="No documents indexed. Please run /ingest first.")
    
    start_time = time.time()
    client_info = f"{req.client.host}:{req.headers.get('user-agent', '')[:50]}"
    response_data = None
    all_timings = {}
    
    try:
        # 1. ハイブリッド検索
        retrieved_chunks, retrieval_timings = retriever.search(
            request.question, 
            config['retrieval']['vector_k'], 
            config['retrieval']['bm25_k']
        )
        all_timings.update(retrieval_timings)
        
        # 2. リランキング
        reranked_chunks, rerank_timings = reranker.rerank(
            request.question, 
            retrieved_chunks, 
            config['retrieval']['rerank_top']
        )
        all_timings.update(rerank_timings)
        
        # 3. ゲーティング評価
        gating_start = time.time()
        gating_passed, gating_metrics, missing_info = gating.evaluate(reranked_chunks)
        all_timings['gating'] = (time.time() - gating_start) * 1000
        
        # 4. 最終チャンク選択
        final_chunks = gating.filter_final_chunks(
            reranked_chunks, 
            config['retrieval']['final_top'],
            config['retrieval']['max_docs_per_source']
        )
        
        # 5. 回答生成
        answer, generation_timings = generator.generate_answer(
            request.question, 
            final_chunks, 
            gating_passed, 
            missing_info
        )
        all_timings.update(generation_timings)
        
        # 6. 出典情報作成
        citations = []
        for chunk in final_chunks:
            metadata = chunk['chunk'].get('metadata', {})
            citations.append(Citation(
                doc_id=metadata.get('doc_id', 'unknown'),
                title=metadata.get('title', 'Unknown Document'),
                section=metadata.get('section', ''),
                url=metadata.get('url'),
                page=metadata.get('page'),
                score_before=chunk.get('vector_score', 0.0) + chunk.get('bm25_score', 0.0),
                score_after=chunk.get('rerank_score', 0.0)
            ))
        
        all_timings['total'] = (time.time() - start_time) * 1000
        
        response_data = AskResponse(
            answer=answer,
            citations=citations,
            used_chunks=len(final_chunks),
            params={
                "gating_passed": gating_passed,
                "gating_metrics": gating_metrics,
                "retrieval_config": config['retrieval']
            },
            timings_ms=all_timings,
            models={
                "embedding": config['models']['embedding'],
                "llm": config['models']['generation'],
                "reranker": config['models']['reranker']
            },
            masking={"enabled": config['masking']['enabled']},
            error=None if gating_passed else "Insufficient information quality"
        )
        
        # ログ記録
        session_logger.log_request("/ask", request.dict(), response_data.dict(), 
                                 all_timings['total'], client_info)
        
        return response_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Question processing failed: {str(e)}")

@app.post("/batch/ask", 
          response_model=BatchAskResponse,
          tags=["Question Answering"],
          summary="バッチ質問応答",
          description="複数の質問を並列処理で一括回答します（最大50件、タイムアウト30秒）")
async def batch_ask_questions(request: BatchAskRequest,
                             req: Request,
                             token: str = Depends(verify_token),
                             rate_info = Depends(rate_limit_dependency("batch_ask"))):
    """バッチ質問応答"""
    if not indexed_chunks:
        raise HTTPException(status_code=400, detail="No documents indexed. Please run /ingest first.")
    
    if len(request.items) > 50:
        raise HTTPException(status_code=400, detail="Batch size cannot exceed 50 items")
    
    start_time = time.time()
    client_info = f"{req.client.host}:{req.headers.get('user-agent', '')[:50]}"
    
    def process_single_ask(ask_req: AskRequest) -> dict:
        """単一質問処理（同期版）"""
        try:
            # 各質問を個別処理
            proc_start = time.time()
            all_timings = {}
            
            # ハイブリッド検索
            retrieved_chunks, retrieval_timings = retriever.search(
                ask_req.question, 
                config['retrieval']['vector_k'], 
                config['retrieval']['bm25_k']
            )
            all_timings.update(retrieval_timings)
            
            # リランキング
            reranked_chunks, rerank_timings = reranker.rerank(
                ask_req.question, 
                retrieved_chunks, 
                config['retrieval']['rerank_top']
            )
            all_timings.update(rerank_timings)
            
            # ゲーティング評価
            gating_start = time.time()
            gating_passed, gating_metrics, missing_info = gating.evaluate(reranked_chunks)
            all_timings['gating'] = (time.time() - gating_start) * 1000
            
            # 最終チャンク選択
            final_chunks = gating.filter_final_chunks(
                reranked_chunks, 
                config['retrieval']['final_top'],
                config['retrieval']['max_docs_per_source']
            )
            
            # 回答生成
            answer, generation_timings = generator.generate_answer(
                ask_req.question, 
                final_chunks, 
                gating_passed, 
                missing_info
            )
            all_timings.update(generation_timings)
            
            # 出典情報作成
            citations = []
            for chunk in final_chunks:
                metadata = chunk['chunk'].get('metadata', {})
                citations.append({
                    'doc_id': metadata.get('doc_id', 'unknown'),
                    'title': metadata.get('title', 'Unknown Document'),
                    'section': metadata.get('section', ''),
                    'url': metadata.get('url'),
                    'page': metadata.get('page'),
                    'score_before': chunk.get('vector_score', 0.0) + chunk.get('bm25_score', 0.0),
                    'score_after': chunk.get('rerank_score', 0.0)
                })
            
            all_timings['total'] = (time.time() - proc_start) * 1000
            
            return {
                "answer": answer,
                "citations": citations,
                "used_chunks": len(final_chunks),
                "params": {
                    "gating_passed": gating_passed,
                    "gating_metrics": gating_metrics,
                    "retrieval_config": config['retrieval']
                },
                "timings_ms": all_timings,
                "models": {
                    "embedding": config['models']['embedding'],
                    "llm": config['models']['generation'],
                    "reranker": config['models']['reranker']
                },
                "masking": {"enabled": config['masking']['enabled']},
                "error": None if gating_passed else "Insufficient information quality"
            }
            
        except Exception as e:
            return {
                "answer": f"処理中にエラーが発生しました: {str(e)}",
                "citations": [],
                "used_chunks": 0,
                "params": {"gating_passed": False, "error": str(e)},
                "timings_ms": {"total": 0.0},
                "models": {},
                "masking": {},
                "error": str(e)
            }
    
    try:
        # バッチ処理実行
        ask_dicts = [item.dict() for item in request.items]
        results = await batch_processor.process_batch_questions(ask_dicts, process_single_ask)
        
        batch_processing_time = (time.time() - start_time) * 1000
        
        response_data = BatchAskResponse(results=results)
        
        # ログ記録
        session_logger.log_request("/batch/ask", request.dict(), response_data.dict(),
                                 batch_processing_time, client_info)
        
        return response_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch processing failed: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config['server']['host'], port=config['server']['port'])
