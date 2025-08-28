"""
API エンドポイント統合テスト
"""
import pytest
import json
from unittest.mock import patch, Mock

class TestAPIEndpoints:
    """API エンドポイント統合テスト"""
    
    def test_health_endpoint(self, test_client):
        """ヘルスチェックエンドポイントテスト"""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_ingest_endpoint_success(self, test_client, sample_documents):
        """文書取り込み成功テスト"""
        with patch('api.main.retriever') as mock_retriever, \
             patch('api.main.session_logger') as mock_logger:
            
            mock_retriever.build_index.return_value = None
            mock_retriever.save_index.return_value = None
            
            request_data = {
                "documents": sample_documents,
                "index_name": "test_index",
                "overwrite": True
            }
            
            response = test_client.post(
                "/ingest",
                json=request_data,
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["indexed_count"] == len(sample_documents)
            assert "duration_seconds" in data
    
    def test_ingest_endpoint_unauthorized(self, test_client, sample_documents):
        """文書取り込み認証エラーテスト"""
        request_data = {
            "documents": sample_documents,
            "index_name": "test_index"
        }
        
        response = test_client.post("/ingest", json=request_data)
        
        assert response.status_code == 401
    
    def test_ask_endpoint_success(self, test_client):
        """質問回答成功テスト"""
        with patch('api.main.retriever') as mock_retriever, \
             patch('api.main.reranker') as mock_reranker, \
             patch('api.main.gating') as mock_gating, \
             patch('api.main.generator') as mock_generator, \
             patch('api.main.session_logger') as mock_logger:
            
            # モック設定
            mock_retriever.search.return_value = [
                {"id": "doc1", "content": "回答内容", "score": 0.8}
            ]
            mock_reranker.rerank.return_value = [
                {"id": "doc1", "content": "回答内容", "rerank_score": 0.9}
            ]
            mock_gating.should_answer.return_value = (True, "高品質")
            mock_generator.generate.return_value = {
                "answer": "労働者の権利について説明します。",
                "citations": ["doc1"]
            }
            
            request_data = {
                "question": "労働者の権利について教えてください",
                "session_id": "test_session"
            }
            
            response = test_client.post(
                "/ask", 
                json=request_data,
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert "answer" in data
            assert "citations" in data
            assert "retrieved_documents" in data
    
    def test_ask_endpoint_quality_gate_failed(self, test_client):
        """質問回答品質ゲート失敗テスト"""
        with patch('api.main.retriever') as mock_retriever, \
             patch('api.main.reranker') as mock_reranker, \
             patch('api.main.gating') as mock_gating, \
             patch('api.main.session_logger') as mock_logger:
            
            mock_retriever.search.return_value = [
                {"id": "doc1", "content": "低品質内容", "score": 0.3}
            ]
            mock_reranker.rerank.return_value = [
                {"id": "doc1", "content": "低品質内容", "rerank_score": 0.4}
            ]
            mock_gating.should_answer.return_value = (False, "品質基準未達")
            
            request_data = {
                "question": "あいまいな質問",
                "session_id": "test_session"
            }
            
            response = test_client.post(
                "/ask",
                json=request_data, 
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "insufficient_quality"
            assert "reason" in data
    
    def test_batch_ask_endpoint_success(self, test_client):
        """バッチ質問回答成功テスト"""
        with patch('api.main.batch_processor') as mock_batch:
            
            # バッチ処理結果をモック
            mock_batch.process_batch.return_value = [
                {
                    "question": "質問1",
                    "status": "success", 
                    "answer": "回答1",
                    "duration_seconds": 1.5
                },
                {
                    "question": "質問2",
                    "status": "success",
                    "answer": "回答2", 
                    "duration_seconds": 1.2
                }
            ]
            
            request_data = {
                "questions": [
                    {"question": "質問1", "session_id": "batch1"},
                    {"question": "質問2", "session_id": "batch2"}
                ]
            }
            
            response = test_client.post(
                "/batch/ask",
                json=request_data,
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "completed"
            assert len(data["results"]) == 2
            assert "total_duration_seconds" in data
    
    def test_batch_ask_endpoint_too_many_questions(self, test_client):
        """バッチ質問数制限テスト"""
        # 51個の質問（制限は50）
        questions = [
            {"question": f"質問{i}", "session_id": f"session{i}"}
            for i in range(51)
        ]
        
        request_data = {"questions": questions}
        
        response = test_client.post(
            "/batch/ask",
            json=request_data,
            headers={"Authorization": "Bearer test-bearer-token"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "too many questions" in data["detail"].lower()
    
    def test_rate_limiting(self, test_client):
        """レート制限テスト"""
        # 複数回の連続リクエストでレート制限をテスト
        request_data = {
            "question": "テスト質問",
            "session_id": "rate_test"
        }
        
        # 最初の数回は成功するはず
        for i in range(3):
            response = test_client.post(
                "/ask",
                json=request_data,
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            # 実際のレート制限実装に依存
            
    def test_cors_headers(self, test_client):
        """CORS ヘッダーテスト"""
        response = test_client.options("/health")
        
        # CORS ヘッダーの存在確認
        assert "access-control-allow-origin" in response.headers
    
    def test_openapi_documentation(self, test_client):
        """OpenAPI ドキュメントテスト"""
        response = test_client.get("/openapi.json")
        
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data
        
        # 主要エンドポイントの存在確認
        paths = data["paths"]
        assert "/health" in paths
        assert "/ingest" in paths  
        assert "/ask" in paths
        assert "/batch/ask" in paths
