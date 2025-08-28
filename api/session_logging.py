import os
import json
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import uuid

class SessionLogger:
    def __init__(self, config: Dict[str, Any], store_answer: bool = False):
        self.config = config
        self.store_answer = store_answer
        self.session_id = str(uuid.uuid4())
        self.log_dir = self._create_session_dir()
        self.db_path = os.path.join(self.log_dir, "session.db")
        self.jsonl_path = os.path.join(self.log_dir, "requests.jsonl")
        self._init_database()
    
    def _create_session_dir(self) -> str:
        """セッションディレクトリ作成"""
        today = datetime.now().strftime("%Y-%m-%d")
        timestamp = datetime.now().strftime("%H%M%S")
        
        session_dir = os.path.join("runs", today, f"session_{timestamp}_{self.session_id[:8]}")
        os.makedirs(session_dir, exist_ok=True)
        
        return session_dir
    
    def _init_database(self):
        """SQLiteデータベース初期化"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS requests (
                    id TEXT PRIMARY KEY,
                    timestamp REAL,
                    endpoint TEXT,
                    question_id TEXT,
                    question TEXT,
                    answer TEXT,
                    response_time_ms REAL,
                    gating_passed BOOLEAN,
                    used_chunks INTEGER,
                    top1_score REAL,
                    top3_avg_score REAL,
                    section_diversity INTEGER,
                    models TEXT,
                    error TEXT,
                    client_info TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS citations (
                    request_id TEXT,
                    doc_id TEXT,
                    title TEXT,
                    section TEXT,
                    url TEXT,
                    score_before REAL,
                    score_after REAL,
                    FOREIGN KEY (request_id) REFERENCES requests (id)
                )
            """)
    
    def log_request(self, 
                   endpoint: str,
                   request_data: Dict[str, Any],
                   response_data: Dict[str, Any],
                   response_time_ms: float,
                   client_info: str = "") -> str:
        """リクエスト記録"""
        
        request_id = str(uuid.uuid4())
        timestamp = time.time()
        
        # JSONL記録
        jsonl_entry = {
            'id': request_id,
            'timestamp': timestamp,
            'datetime': datetime.fromtimestamp(timestamp).isoformat(),
            'endpoint': endpoint,
            'request': request_data,
            'response': response_data if self.store_answer else self._mask_response(response_data),
            'response_time_ms': response_time_ms,
            'client_info': client_info
        }
        
        with open(self.jsonl_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(jsonl_entry, ensure_ascii=False) + '\n')
        
        # SQLite記録（構造化データ）
        if endpoint in ['/ask', '/batch/ask']:
            self._log_to_sqlite(request_id, timestamp, endpoint, request_data, response_data, 
                              response_time_ms, client_info)
        
        return request_id
    
    def _mask_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """回答本文をマスク（メタデータのみ保持）"""
        masked = response.copy()
        if 'answer' in masked:
            masked['answer'] = f"[MASKED - {len(response.get('answer', ''))} chars]"
        return masked
    
    def _log_to_sqlite(self, request_id: str, timestamp: float, endpoint: str,
                      request_data: Dict, response_data: Dict, response_time_ms: float,
                      client_info: str):
        """SQLiteに構造化ログ保存"""
        
        question_id = request_data.get('id', '')
        question = request_data.get('question', '')
        answer = response_data.get('answer', '') if self.store_answer else ''
        
        params = response_data.get('params', {})
        gating_metrics = params.get('gating_metrics', {})
        
        gating_passed = params.get('gating_passed', False)
        used_chunks = response_data.get('used_chunks', 0)
        top1_score = gating_metrics.get('top1_score', 0.0)
        top3_avg_score = gating_metrics.get('top3_avg_score', 0.0)
        section_diversity = gating_metrics.get('section_diversity', 0)
        
        models = json.dumps(response_data.get('models', {}))
        error = response_data.get('error', '')
        
        with sqlite3.connect(self.db_path) as conn:
            # リクエスト記録
            conn.execute("""
                INSERT INTO requests (
                    id, timestamp, endpoint, question_id, question, answer,
                    response_time_ms, gating_passed, used_chunks, top1_score,
                    top3_avg_score, section_diversity, models, error, client_info
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                request_id, timestamp, endpoint, question_id, question, answer,
                response_time_ms, gating_passed, used_chunks, top1_score,
                top3_avg_score, section_diversity, models, error, client_info
            ))
            
            # 出典記録
            citations = response_data.get('citations', [])
            for citation in citations:
                conn.execute("""
                    INSERT INTO citations (
                        request_id, doc_id, title, section, url, score_before, score_after
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    request_id, citation.get('doc_id', ''), citation.get('title', ''),
                    citation.get('section', ''), citation.get('url', ''),
                    citation.get('score_before', 0.0), citation.get('score_after', 0.0)
                ))
    
    @staticmethod
    def cleanup_old_logs(retention_days: int = 30):
        """古いログディレクトリを削除"""
        if not os.path.exists("runs"):
            return
        
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        for date_dir in os.listdir("runs"):
            date_path = os.path.join("runs", date_dir)
            if os.path.isdir(date_path):
                try:
                    dir_date = datetime.strptime(date_dir, "%Y-%m-%d")
                    if dir_date < cutoff_date:
                        import shutil
                        shutil.rmtree(date_path)
                        print(f"Cleaned up old log directory: {date_path}")
                except ValueError:
                    # 日付形式でないディレクトリはスキップ
                    continue
