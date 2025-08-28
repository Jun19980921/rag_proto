import cohere
import sqlite3
import pickle
import hashlib
import os
import time
from typing import List, Dict, Any, Tuple

class CohereReranker:
    def __init__(self, config: Dict[str, Any], cache_path: str = "index/caches/rerank.sqlite"):
        self.config = config
        self.client = cohere.Client()
        self.cache_path = cache_path
        self._init_cache()
    
    def _init_cache(self):
        os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
        with sqlite3.connect(self.cache_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS rerank_cache (
                    query_docs_hash TEXT PRIMARY KEY,
                    results BLOB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
    
    def _get_cache_key(self, query: str, documents: List[str]) -> str:
        """クエリと文書のハッシュキー生成"""
        content = query + "|".join(documents)
        return hashlib.md5(content.encode()).hexdigest()
    
    def _get_cached_results(self, cache_key: str) -> List[Dict]:
        """キャッシュから結果取得"""
        with sqlite3.connect(self.cache_path) as conn:
            cursor = conn.execute("SELECT results FROM rerank_cache WHERE query_docs_hash = ?", (cache_key,))
            row = cursor.fetchone()
            if row:
                return pickle.loads(row[0])
        return None
    
    def _cache_results(self, cache_key: str, results: List[Dict]):
        """結果をキャッシュ"""
        with sqlite3.connect(self.cache_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO rerank_cache (query_docs_hash, results) VALUES (?, ?)",
                (cache_key, pickle.dumps(results))
            )
    
    def rerank(self, query: str, retrieved_chunks: List[Dict], top_k: int = 50) -> Tuple[List[Dict], Dict]:
        """Cohereリランキング"""
        start_time = time.time()
        timings = {}
        
        if not retrieved_chunks:
            return [], {'rerank': 0.0}
        
        # 文書テキスト抽出
        documents = [chunk['chunk']['content'] for chunk in retrieved_chunks]
        
        # キャッシュチェック
        cache_key = self._get_cache_key(query, documents)
        cached_results = self._get_cached_results(cache_key)
        
        if cached_results:
            timings['rerank'] = (time.time() - start_time) * 1000
            # キャッシュされた結果を元の形式に復元
            reranked = []
            for result in cached_results[:top_k]:
                original_chunk = retrieved_chunks[result['index']]
                original_chunk['rerank_score'] = result['relevance_score']
                reranked.append(original_chunk)
            return reranked, timings
        
        try:
            # Cohereリランキング実行
            rerank_start = time.time()
            response = self.client.rerank(
                model=self.config['models']['reranker'],
                query=query,
                documents=documents,
                k=min(top_k, len(documents))
            )
            timings['rerank_api'] = (time.time() - rerank_start) * 1000
            
            # 結果をキャッシュ
            cache_results = [
                {'index': result.index, 'relevance_score': result.relevance_score}
                for result in response.results
            ]
            self._cache_results(cache_key, cache_results)
            
            # リランク結果を整形
            reranked = []
            for result in response.results:
                original_chunk = retrieved_chunks[result.index]
                original_chunk['rerank_score'] = result.relevance_score
                reranked.append(original_chunk)
            
            timings['rerank'] = (time.time() - start_time) * 1000
            return reranked, timings
            
        except Exception as e:
            # リランキング失敗時はフォールバック（元の順序を維持）
            print(f"Reranking failed: {e}. Using original order.")
            for chunk in retrieved_chunks:
                chunk['rerank_score'] = chunk.get('vector_score', 0.0) + chunk.get('bm25_score', 0.0)
            
            # スコア順でソート
            fallback_results = sorted(retrieved_chunks, key=lambda x: x['rerank_score'], reverse=True)[:top_k]
            timings['rerank'] = (time.time() - start_time) * 1000
            return fallback_results, timings
