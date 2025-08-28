import asyncio
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor
import time

class BatchProcessor:
    def __init__(self, max_workers: int = 4, timeout_seconds: int = 30):
        self.max_workers = max_workers
        self.timeout_seconds = timeout_seconds
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
    
    async def process_batch_questions(self, 
                                    ask_requests: List[Dict[str, str]], 
                                    ask_function) -> List[Dict[str, Any]]:
        """バッチ質問処理"""
        
        if len(ask_requests) > 50:
            raise ValueError("Batch size cannot exceed 50 items")
        
        # 各質問を並列処理
        tasks = []
        for request in ask_requests:
            task = asyncio.create_task(
                self._process_single_question(request, ask_function)
            )
            tasks.append(task)
        
        # タイムアウト付きで全タスク完了を待機
        try:
            results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=self.timeout_seconds
            )
            
            # 例外処理
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    error_response = self._create_error_response(
                        ask_requests[i], str(result)
                    )
                    processed_results.append(error_response)
                else:
                    processed_results.append(result)
            
            return processed_results
            
        except asyncio.TimeoutError:
            # タイムアウト時はエラーレスポンス返却
            return [
                self._create_error_response(req, "Batch processing timeout")
                for req in ask_requests
            ]
    
    async def _process_single_question(self, request: Dict[str, str], ask_function) -> Dict[str, Any]:
        """単一質問の非同期処理"""
        try:
            # 同期関数を非同期で実行
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor, 
                ask_function, 
                request
            )
            return result
        except Exception as e:
            return self._create_error_response(request, str(e))
    
    def _create_error_response(self, request: Dict[str, str], error_message: str) -> Dict[str, Any]:
        """エラーレスポンス作成"""
        return {
            "answer": f"処理中にエラーが発生しました: {error_message}",
            "citations": [],
            "used_chunks": 0,
            "params": {"gating_passed": False, "error": error_message},
            "timings_ms": {"total": 0.0},
            "models": {},
            "masking": {},
            "error": error_message
        }
