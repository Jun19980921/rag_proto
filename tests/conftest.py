"""
テスト用の共通フィクスチャーと設定
"""
import pytest
import asyncio
import os
import tempfile
import shutil
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import yaml
from dotenv import load_dotenv

# テスト用環境変数設定
os.environ["OPENAI_API_KEY"] = "test-openai-key"
os.environ["CO_API_KEY"] = "test-cohere-key"
os.environ["RAG_API_TOKEN"] = "test-bearer-token"

@pytest.fixture(scope="session")
def test_config():
    """テスト用設定"""
    return {
        "server": {
            "host": "127.0.0.1",
            "port": 8000,
            "cors_origins": ["*"]
        },
        "openai": {
            "model": "gpt-4o-mini",
            "embedding_model": "text-embedding-3-small",
            "max_tokens": 1000,
            "temperature": 0.1
        },
        "generation": {
            "output_length_range": {
                "min": 100,
                "max": 800
            },
            "constraints": {
                "max_response_chars": 1000,
                "require_citations": True
            }
        },
        "cohere": {
            "model": "rerank-multilingual-v3.0",
            "top_k": 10
        },
        "search": {
            "vector_weight": 0.7,
            "bm25_weight": 0.3,
            "max_candidates": 50,
            "top_k": 10
        },
        "gating": {
            "min_top1_score": 0.65,
            "min_top3_avg_score": 0.55,
            "min_section_diversity": 2,
            "section_patterns": [
                "第\\\\d+条",
                "条文\\\\d+",
                "第\\\\d+章",
                "\\\\d+\\\\.",
                "項目\\\\d+"
            ]
        },
        "rate_limits": {
            "ask_per_minute": 60,
            "ingest_per_minute": 10,
            "batch_ask_per_minute": 5
        },
        "logging": {
            "retention_days": 30,
            "log_dir": "logs",
            "enable_jsonl": True,
            "enable_sqlite": True
        },
        "index": {
            "save_dir": "test_index",
            "embedding_cache_size": 1000,
            "auto_save": False
        },
        "batch": {
            "max_workers": 2,
            "timeout_seconds": 10,
            "max_batch_size": 10
        }
    }

@pytest.fixture(scope="session")
def temp_dir():
    """テスト用一時ディレクトリ"""
    temp_path = tempfile.mkdtemp(prefix="rag_test_")
    yield temp_path
    # クリーンアップ
    shutil.rmtree(temp_path, ignore_errors=True)

@pytest.fixture
def mock_openai_client():
    """OpenAI クライアントのモック"""
    with patch('openai.OpenAI') as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        
        # エンベディング応答のモック
        mock_instance.embeddings.create.return_value.data = [
            Mock(embedding=[0.1] * 1536)
        ]
        
        # チャット完了応答のモック
        mock_instance.chat.completions.create.return_value.choices = [
            Mock(message=Mock(content="テスト回答です。"))
        ]
        
        yield mock_instance

@pytest.fixture
def mock_cohere_client():
    """Cohere クライアントのモック"""
    with patch('cohere.Client') as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        
        # リランク応答のモック
        mock_instance.rerank.return_value.results = [
            Mock(index=0, relevance_score=0.8),
            Mock(index=1, relevance_score=0.7),
            Mock(index=2, relevance_score=0.6)
        ]
        
        yield mock_instance

@pytest.fixture
def sample_documents():
    """テスト用サンプルドキュメント"""
    return [
        {
            "id": "doc1",
            "content": "第1条 労働者の権利について定める。労働者は安全な環境で働く権利を有する。",
            "metadata": {
                "title": "労働基準法",
                "section": "第1条",
                "source": "法令"
            }
        },
        {
            "id": "doc2", 
            "content": "第2条 使用者の義務について。使用者は労働者の安全を確保する義務がある。",
            "metadata": {
                "title": "労働基準法",
                "section": "第2条",
                "source": "法令"
            }
        },
        {
            "id": "doc3",
            "content": "労働安全衛生法により、職場の安全管理が義務付けられている。",
            "metadata": {
                "title": "労働安全衛生法",
                "section": "概要",
                "source": "法令"
            }
        }
    ]

@pytest.fixture
def sample_chunks():
    """テスト用チャンク"""
    return [
        {
            "id": "chunk1",
            "content": "第1条 労働者の権利について定める。",
            "metadata": {
                "document_id": "doc1",
                "chunk_index": 0,
                "section": "第1条"
            }
        },
        {
            "id": "chunk2",
            "content": "労働者は安全な環境で働く権利を有する。",
            "metadata": {
                "document_id": "doc1", 
                "chunk_index": 1,
                "section": "第1条"
            }
        },
        {
            "id": "chunk3",
            "content": "第2条 使用者の義務について。",
            "metadata": {
                "document_id": "doc2",
                "chunk_index": 0,
                "section": "第2条"
            }
        }
    ]

@pytest.fixture
def test_client(test_config, mock_openai_client, mock_cohere_client):
    """テスト用FastAPIクライアント"""
    # モックパッチを適用してアプリをインポート
    with patch.dict(os.environ, {
        "OPENAI_API_KEY": "test-openai-key",
        "CO_API_KEY": "test-cohere-key", 
        "RAG_API_TOKEN": "test-bearer-token"
    }):
        from api.main import app
        client = TestClient(app)
        yield client
