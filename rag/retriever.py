import openai
import numpy as np
from typing import List, Dict, Tuple, Any
from index.faiss_store import FAISSStore
from index.bm25_store import BM25Store
import time

class HybridRetriever:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.faiss_store = FAISSStore()
        self.bm25_store = BM25Store()
        self.client = openai.OpenAI()
        
    def build_index(self, chunks: List[Dict[str, Any]]):
        """チャンクからインデックス構築"""
        # テキストとIDを分離
        texts = [chunk['content'] for chunk in chunks]
        doc_ids = [chunk['id'] for chunk in chunks]
        
        # 埋め込み生成
        embeddings = self._get_embeddings(texts)
        
        # インデックス構築
        self.faiss_store.add_vectors(np.array(embeddings), doc_ids)
        self.bm25_store.add_documents(texts, doc_ids)
        
        # チャンクデータを保存（検索結果で使用）
        self.chunks = {chunk['id']: chunk for chunk in chunks}
    
    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """OpenAI埋め込み取得（キャッシュ付き）"""
        embeddings = []
        uncached_texts = []
        uncached_indices = []
        
        # キャッシュチェック
        for i, text in enumerate(texts):
            cached = self.faiss_store._get_cached_embedding(text)
            if cached is not None:
                embeddings.append(cached.tolist())
            else:
                embeddings.append(None)
                uncached_texts.append(text)
                uncached_indices.append(i)
        
        # 未キャッシュ分をバッチ処理
        if uncached_texts:
            response = self.client.embeddings.create(
                model=self.config['models']['embedding'],
                input=uncached_texts
            )
            
            for i, embedding_data in enumerate(response.data):
                original_idx = uncached_indices[i]
                embedding = embedding_data.embedding
                embeddings[original_idx] = embedding
                
                # キャッシュ保存
                self.faiss_store._cache_embedding(uncached_texts[i], np.array(embedding))
        
        return embeddings
    
    def search(self, query: str, k_vector: int = 20, k_bm25: int = 20) -> Tuple[List[Dict], Dict]:
        """ハイブリッド検索"""
        start_time = time.time()
        timings = {}
        
        # ベクトル検索
        vector_start = time.time()
        query_embedding = self._get_embeddings([query])[0]
        vector_scores, vector_indices = self.faiss_store.search(np.array(query_embedding), k_vector)
        timings['vector_search'] = (time.time() - vector_start) * 1000
        
        # BM25検索
        bm25_start = time.time()
        bm25_scores, bm25_indices = self.bm25_store.search(query, k_bm25)
        timings['bm25_search'] = (time.time() - bm25_start) * 1000
        
        # 結果統合（重複除去）
        merge_start = time.time()
        combined_results = {}
        
        # ベクトル検索結果
        for i, idx in enumerate(vector_indices):
            if idx < len(self.faiss_store.doc_ids):
                doc_id = self.faiss_store.doc_ids[idx]
                combined_results[doc_id] = {
                    'chunk': self.chunks[doc_id],
                    'vector_score': vector_scores[i],
                    'bm25_score': 0.0,
                    'vector_rank': i + 1,
                    'bm25_rank': None
                }
        
        # BM25検索結果（既存のものは統合）
        for i, idx in enumerate(bm25_indices):
            if idx < len(self.bm25_store.doc_ids):
                doc_id = self.bm25_store.doc_ids[idx]
                if doc_id in combined_results:
                    combined_results[doc_id]['bm25_score'] = bm25_scores[i]
                    combined_results[doc_id]['bm25_rank'] = i + 1
                else:
                    combined_results[doc_id] = {
                        'chunk': self.chunks[doc_id],
                        'vector_score': 0.0,
                        'bm25_score': bm25_scores[i],
                        'vector_rank': None,
                        'bm25_rank': i + 1
                    }
        
        timings['merge'] = (time.time() - merge_start) * 1000
        timings['total'] = (time.time() - start_time) * 1000
        
        return list(combined_results.values()), timings
    
    def save_index(self, path_prefix: str):
        """インデックス保存"""
        self.faiss_store.save(f"{path_prefix}_faiss")
        self.bm25_store.save(f"{path_prefix}_bm25")
    
    def load_index(self, path_prefix: str):
        """インデックス読み込み"""
        self.faiss_store.load(f"{path_prefix}_faiss")
        self.bm25_store.load(f"{path_prefix}_bm25")
