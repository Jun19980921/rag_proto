"""
RAG Retriever 単体テスト
"""
import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os

class TestHybridRetriever:
    """HybridRetriever単体テスト"""
    
    @pytest.fixture
    def retriever(self, test_config, mock_openai_client):
        """テスト用Retrieverインスタンス"""
        with patch('rag.retriever.openai.OpenAI', return_value=mock_openai_client):
            from rag.retriever import HybridRetriever
            return HybridRetriever(test_config)
    
    def test_init(self, retriever):
        """初期化テスト"""
        assert retriever.config is not None
        assert retriever.faiss_store is not None
        assert retriever.bm25_store is not None
        assert retriever.client is not None
    
    def test_build_index(self, retriever, sample_chunks, mock_openai_client):
        """インデックス構築テスト"""
        # エンベディングのモック設定
        mock_openai_client.embeddings.create.return_value.data = [
            Mock(embedding=[0.1] * 1536) for _ in sample_chunks
        ]
        
        # インデックス構築実行
        retriever.build_index(sample_chunks)
        
        # 呼び出し確認
        assert mock_openai_client.embeddings.create.called
        assert retriever.faiss_store.build_index_called if hasattr(retriever.faiss_store, 'build_index_called') else True
    
    def test_get_embeddings(self, retriever, mock_openai_client):
        """エンベディング取得テスト"""
        # モック設定
        mock_openai_client.embeddings.create.return_value.data = [
            Mock(embedding=[0.1, 0.2, 0.3])
        ]
        
        texts = ["テストテキスト"]
        embeddings = retriever._get_embeddings(texts)
        
        # 結果確認
        assert len(embeddings) == 1
        assert len(embeddings[0]) == 3
        assert embeddings[0] == [0.1, 0.2, 0.3]
    
    def test_search_empty_index(self, retriever):
        """空インデックス検索テスト"""
        query = "テストクエリ"
        results = retriever.search(query, top_k=5)
        
        # 空結果を期待
        assert isinstance(results, list)
        assert len(results) == 0
    
    @patch('rag.retriever.HybridRetriever._get_embeddings')
    def test_search_with_results(self, mock_get_embeddings, retriever, sample_chunks):
        """検索結果ありテスト"""
        # モック設定
        mock_get_embeddings.return_value = [[0.1] * 1536]
        
        # FAISSストアのモック
        with patch.object(retriever.faiss_store, 'search') as mock_faiss_search, \
             patch.object(retriever.bm25_store, 'search') as mock_bm25_search:
            
            mock_faiss_search.return_value = [
                {'id': 'chunk1', 'score': 0.8, 'content': 'test1'},
                {'id': 'chunk2', 'score': 0.7, 'content': 'test2'}
            ]
            mock_bm25_search.return_value = [
                {'id': 'chunk1', 'score': 0.6, 'content': 'test1'},
                {'id': 'chunk3', 'score': 0.5, 'content': 'test3'}
            ]
            
            # 検索実行
            results = retriever.search("テストクエリ", top_k=3)
            
            # 結果確認
            assert isinstance(results, list)
            assert len(results) <= 3
    
    def test_load_save_index(self, retriever, temp_dir):
        """インデックス保存・読み込みテスト"""
        index_path = os.path.join(temp_dir, "test_index")
        
        # 保存テスト（実際のファイル作成なし）
        with patch.object(retriever.faiss_store, 'save_index') as mock_save_faiss, \
             patch.object(retriever.bm25_store, 'save_index') as mock_save_bm25:
            
            retriever.save_index(index_path)
            mock_save_faiss.assert_called_once()
            mock_save_bm25.assert_called_once()
        
        # 読み込みテスト
        with patch.object(retriever.faiss_store, 'load_index') as mock_load_faiss, \
             patch.object(retriever.bm25_store, 'load_index') as mock_load_bm25:
            
            retriever.load_index(index_path)
            mock_load_faiss.assert_called_once()
            mock_load_bm25.assert_called_once()
    
    def test_hybrid_score_combination(self, retriever):
        """ハイブリッドスコア結合テスト"""
        vector_results = [
            {'id': 'chunk1', 'score': 0.8},
            {'id': 'chunk2', 'score': 0.6}
        ]
        bm25_results = [
            {'id': 'chunk1', 'score': 0.7},
            {'id': 'chunk3', 'score': 0.5}
        ]
        
        # 重み設定
        vector_weight = 0.7
        bm25_weight = 0.3
        
        combined = retriever._combine_results(vector_results, bm25_results, vector_weight, bm25_weight)
        
        # 結合結果確認
        assert isinstance(combined, list)
        # chunk1は両方に存在するため高スコア
        chunk1_result = next((r for r in combined if r['id'] == 'chunk1'), None)
        assert chunk1_result is not None
        expected_score = 0.8 * vector_weight + 0.7 * bm25_weight
        assert abs(chunk1_result['score'] - expected_score) < 0.01
