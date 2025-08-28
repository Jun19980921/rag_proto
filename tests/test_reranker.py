"""
Cohere Reranker 単体テスト
"""
import pytest
from unittest.mock import Mock, patch

class TestCohereReranker:
    """CohereReranker単体テスト"""
    
    @pytest.fixture
    def reranker(self, test_config, mock_cohere_client):
        """テスト用Rerankerインスタンス"""
        with patch('cohere.Client', return_value=mock_cohere_client):
            from rag.reranker import CohereReranker
            return CohereReranker(test_config)
    
    def test_init(self, reranker, test_config):
        """初期化テスト"""
        assert reranker.config is not None
        assert reranker.model == test_config['cohere']['model']
        assert reranker.top_k == test_config['cohere']['top_k']
        assert reranker.client is not None
    
    def test_rerank_documents(self, reranker, mock_cohere_client):
        """ドキュメントリランクテスト"""
        query = "労働者の権利について"
        documents = [
            {"id": "doc1", "content": "第1条 労働者の権利について定める", "score": 0.8},
            {"id": "doc2", "content": "第2条 使用者の義務について", "score": 0.7},
            {"id": "doc3", "content": "労働安全衛生について", "score": 0.6}
        ]
        
        # Cohereレスポンスのモック
        mock_cohere_client.rerank.return_value.results = [
            Mock(index=0, relevance_score=0.9),
            Mock(index=2, relevance_score=0.8),
            Mock(index=1, relevance_score=0.5)
        ]
        
        # リランク実行
        reranked = reranker.rerank(query, documents, top_k=3)
        
        # 結果確認
        assert len(reranked) == 3
        assert reranked[0]['id'] == 'doc1'  # 最高スコア
        assert reranked[0]['rerank_score'] == 0.9
        assert reranked[1]['id'] == 'doc3'  # 2番目
        assert reranked[2]['id'] == 'doc2'  # 3番目
        
        # Cohere API呼び出し確認
        mock_cohere_client.rerank.assert_called_once()
    
    def test_rerank_empty_documents(self, reranker):
        """空ドキュメントリランクテスト"""
        query = "テストクエリ"
        documents = []
        
        reranked = reranker.rerank(query, documents, top_k=5)
        
        assert isinstance(reranked, list)
        assert len(reranked) == 0
    
    def test_rerank_with_top_k_limit(self, reranker, mock_cohere_client):
        """top_k制限テスト"""
        query = "テスト"
        documents = [
            {"id": f"doc{i}", "content": f"content{i}", "score": 0.5}
            for i in range(10)
        ]
        
        # 5件のリランク結果をモック
        mock_cohere_client.rerank.return_value.results = [
            Mock(index=i, relevance_score=0.9 - i*0.1)
            for i in range(5)
        ]
        
        # top_k=3で実行
        reranked = reranker.rerank(query, documents, top_k=3)
        
        # 3件に制限されることを確認
        assert len(reranked) == 3
    
    def test_rerank_preserves_metadata(self, reranker, mock_cohere_client):
        """メタデータ保持テスト"""
        query = "テスト"
        documents = [
            {
                "id": "doc1",
                "content": "テスト内容1",
                "score": 0.8,
                "metadata": {"title": "文書1", "section": "第1章"}
            },
            {
                "id": "doc2", 
                "content": "テスト内容2",
                "score": 0.7,
                "metadata": {"title": "文書2", "section": "第2章"}
            }
        ]
        
        mock_cohere_client.rerank.return_value.results = [
            Mock(index=1, relevance_score=0.9),
            Mock(index=0, relevance_score=0.8)
        ]
        
        reranked = reranker.rerank(query, documents, top_k=2)
        
        # メタデータが保持されることを確認
        assert len(reranked) == 2
        assert reranked[0]['metadata']['title'] == '文書2'
        assert reranked[1]['metadata']['title'] == '文書1'
    
    def test_rerank_api_error_handling(self, reranker, mock_cohere_client):
        """API エラーハンドリングテスト"""
        query = "テスト"
        documents = [{"id": "doc1", "content": "content", "score": 0.5}]
        
        # API エラーをシミュレート
        mock_cohere_client.rerank.side_effect = Exception("API Error")
        
        # エラー時は元の順序を返すことを確認
        reranked = reranker.rerank(query, documents, top_k=5)
        
        assert len(reranked) == 1
        assert reranked[0]['id'] == 'doc1'
        assert 'rerank_score' not in reranked[0]  # リランクスコアなし
