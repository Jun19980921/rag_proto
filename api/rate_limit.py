from fastapi import HTTPException, Request, Depends
from typing import Dict, Tuple
import time
from collections import defaultdict, deque

class RateLimiter:
    def __init__(self, config: Dict):
        self.limits = {
            'ask': config['rate_limits']['ask_per_minute'],
            'ingest': config['rate_limits']['ingest_per_minute'],
            'batch_ask': config['rate_limits']['batch_ask_per_minute']
        }
        # {endpoint: {client_ip: deque of timestamps}}
        self.requests = defaultdict(lambda: defaultdict(deque))
    
    def _get_client_key(self, request: Request) -> str:
        """クライアント識別子取得（IP + User-Agent）"""
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "")[:50]
        return f"{client_ip}:{hash(user_agent)}"
    
    def _cleanup_old_requests(self, request_times: deque, window_seconds: int = 60):
        """古いリクエスト記録を削除"""
        current_time = time.time()
        while request_times and current_time - request_times[0] > window_seconds:
            request_times.popleft()
    
    def check_rate_limit(self, request: Request, endpoint: str) -> Tuple[bool, Dict]:
        """レート制限チェック"""
        if endpoint not in self.limits:
            return True, {}
        
        client_key = self._get_client_key(request)
        request_times = self.requests[endpoint][client_key]
        
        # 古い記録を削除
        self._cleanup_old_requests(request_times)
        
        # 現在のリクエスト数をチェック
        current_count = len(request_times)
        limit = self.limits[endpoint]
        
        if current_count >= limit:
            return False, {
                'error': 'Rate limit exceeded',
                'limit': limit,
                'current_count': current_count,
                'reset_time': int(request_times[0] + 60) if request_times else int(time.time() + 60)
            }
        
        # リクエストを記録
        request_times.append(time.time())
        
        return True, {
            'limit': limit,
            'remaining': limit - current_count - 1,
            'reset_time': int(time.time() + 60)
        }

# グローバルなレートリミッターインスタンス
_rate_limiter_instance = None

def get_rate_limiter() -> RateLimiter:
    """レートリミッターインスタンスを取得"""
    global _rate_limiter_instance
    if _rate_limiter_instance is None:
        # デフォルト設定で作成（あとでstartupで設定される）
        _rate_limiter_instance = RateLimiter({
            'rate_limits': {
                'ask_per_minute': 60,
                'ingest_per_minute': 10,
                'batch_ask_per_minute': 5
            }
        })
    return _rate_limiter_instance

def set_rate_limiter(limiter: RateLimiter):
    """レートリミッターインスタンスを設定"""
    global _rate_limiter_instance
    _rate_limiter_instance = limiter

def rate_limit_dependency(endpoint: str):
    """レート制限デコレータ生成"""
    def dependency(request: Request, rate_limiter: RateLimiter = Depends(get_rate_limiter)):
        allowed, info = rate_limiter.check_rate_limit(request, endpoint)
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail=info,
                headers={
                    'X-RateLimit-Limit': str(info['limit']),
                    'X-RateLimit-Remaining': '0',
                    'X-RateLimit-Reset': str(info['reset_time'])
                }
            )
        return info
    return dependency
