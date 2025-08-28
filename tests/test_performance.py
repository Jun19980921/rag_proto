"""
パフォーマンステスト
"""
import pytest
import time
import asyncio
from unittest.mock import patch, Mock

class TestPerformance:
    """パフォーマンステスト"""
    
    @pytest.mark.slow
    def test_single_question_response_time(self, test_client):
        """単一質問の応答時間テスト"""
        with patch('api.main.retriever') as mock_retriever, \
             patch('api.main.reranker') as mock_reranker, \
             patch('api.main.gating') as mock_gating, \
             patch('api.main.generator') as mock_generator:
            
            # 高速モックレスポンス設定
            mock_retriever.search.return_value = [{"id": "doc1", "content": "test", "score": 0.8}]
            mock_reranker.rerank.return_value = [{"id": "doc1", "content": "test", "rerank_score": 0.9}]
            mock_gating.should_answer.return_value = (True, "OK")
            mock_generator.generate.return_value = {"answer": "テスト回答", "citations": ["doc1"]}
            
            request_data = {
                "question": "パフォーマンステスト質問",
                "session_id": "perf_test"
            }
            
            start_time = time.time()
            response = test_client.post(
                "/ask",
                json=request_data,
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            end_time = time.time()
            
            duration = end_time - start_time
            
            assert response.status_code == 200
            assert duration < 5.0  # 5秒以内の応答を期待
    
    @pytest.mark.slow
    def test_batch_processing_performance(self, test_client):
        """バッチ処理パフォーマンステスト"""
        with patch('api.main.batch_processor') as mock_batch:
            
            # 10問の結果をモック（各1秒処理と仮定）
            mock_results = [
                {
                    "question": f"質問{i}",
                    "status": "success",
                    "answer": f"回答{i}",
                    "duration_seconds": 1.0
                }
                for i in range(10)
            ]
            mock_batch.process_batch.return_value = mock_results
            
            questions = [
                {"question": f"質問{i}", "session_id": f"batch_{i}"}
                for i in range(10)
            ]
            
            request_data = {"questions": questions}
            
            start_time = time.time()
            response = test_client.post(
                "/batch/ask",
                json=request_data,
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            end_time = time.time()
            
            duration = end_time - start_time
            
            assert response.status_code == 200
            assert duration < 15.0  # 並列処理で15秒以内を期待
    
    @pytest.mark.slow 
    def test_concurrent_requests(self, test_client):
        """同時リクエストテスト"""
        import threading
        
        with patch('api.main.retriever') as mock_retriever, \
             patch('api.main.reranker') as mock_reranker, \
             patch('api.main.gating') as mock_gating, \
             patch('api.main.generator') as mock_generator:
            
            mock_retriever.search.return_value = [{"id": "doc1", "content": "test", "score": 0.8}]
            mock_reranker.rerank.return_value = [{"id": "doc1", "content": "test", "rerank_score": 0.9}]
            mock_gating.should_answer.return_value = (True, "OK")
            mock_generator.generate.return_value = {"answer": "同時テスト回答", "citations": ["doc1"]}
            
            results = []
            
            def make_request(thread_id):
                request_data = {
                    "question": f"同時質問{thread_id}",
                    "session_id": f"concurrent_{thread_id}"
                }
                
                start_time = time.time()
                response = test_client.post(
                    "/ask",
                    json=request_data,
                    headers={"Authorization": "Bearer test-bearer-token"}
                )
                end_time = time.time()
                
                results.append({
                    "thread_id": thread_id,
                    "status_code": response.status_code,
                    "duration": end_time - start_time
                })
            
            # 5つの同時スレッド
            threads = []
            for i in range(5):
                thread = threading.Thread(target=make_request, args=(i,))
                threads.append(thread)
            
            start_time = time.time()
            for thread in threads:
                thread.start()
            
            for thread in threads:
                thread.join()
            end_time = time.time()
            
            total_duration = end_time - start_time
            
            # 全リクエスト成功確認
            assert len(results) == 5
            for result in results:
                assert result["status_code"] == 200
            
            # 並列処理効果確認（シーケンシャルより高速）
            assert total_duration < 10.0
    
    def test_memory_usage_stability(self, test_client):
        """メモリ使用量安定性テスト"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        with patch('api.main.retriever') as mock_retriever, \
             patch('api.main.reranker') as mock_reranker, \
             patch('api.main.gating') as mock_gating, \
             patch('api.main.generator') as mock_generator:
            
            mock_retriever.search.return_value = [{"id": "doc1", "content": "test", "score": 0.8}]
            mock_reranker.rerank.return_value = [{"id": "doc1", "content": "test", "rerank_score": 0.9}]
            mock_gating.should_answer.return_value = (True, "OK")
            mock_generator.generate.return_value = {"answer": "メモリテスト回答", "citations": ["doc1"]}
            
            # 100回のリクエスト実行
            for i in range(100):
                request_data = {
                    "question": f"メモリテスト質問{i}",
                    "session_id": f"memory_test_{i}"
                }
                
                response = test_client.post(
                    "/ask",
                    json=request_data,
                    headers={"Authorization": "Bearer test-bearer-token"}
                )
                assert response.status_code == 200
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # メモリ増加量が合理的範囲内（100MB以下）
        assert memory_increase < 100 * 1024 * 1024  # 100MB
    
    def test_large_document_indexing_performance(self, test_client):
        """大量文書インデックス作成パフォーマンステスト"""
        # 1000個の模擬文書作成
        large_documents = [
            {
                "id": f"large_doc_{i}",
                "content": f"大量テスト文書の内容 {i} " * 100,  # 各文書約1KB
                "metadata": {
                    "title": f"文書{i}",
                    "section": f"セクション{i%10}"
                }
            }
            for i in range(1000)
        ]
        
        with patch('api.main.retriever') as mock_retriever:
            mock_retriever.build_index.return_value = None
            mock_retriever.save_index.return_value = None
            
            request_data = {
                "documents": large_documents,
                "index_name": "large_test_index",
                "overwrite": True
            }
            
            start_time = time.time()
            response = test_client.post(
                "/ingest",
                json=request_data,
                headers={"Authorization": "Bearer test-bearer-token"}
            )
            end_time = time.time()
            
            duration = end_time - start_time
            
            assert response.status_code == 200
            assert duration < 30.0  # 30秒以内でのインデックス作成を期待
