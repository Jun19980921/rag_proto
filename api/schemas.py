from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class IngestRequest(BaseModel):
    file_path: str  # より直感的な名前に変更

class AskRequest(BaseModel):
    question: str  # idフィールドを削除（不要）

class BatchAskRequest(BaseModel):
    items: List[AskRequest]

class Citation(BaseModel):
    doc_id: str
    title: str
    section: str
    url: Optional[str] = None
    page: Optional[int] = None
    score_before: float
    score_after: float

class AskResponse(BaseModel):
    answer: str
    citations: List[Citation]
    used_chunks: int
    params: Dict[str, Any]
    timings_ms: Dict[str, float]
    models: Dict[str, str]
    masking: Dict[str, Any]
    error: Optional[str] = None

class BatchAskResponse(BaseModel):
    results: List[AskResponse]
    
class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
