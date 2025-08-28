#!/usr/bin/env python3
"""
Simple test script to debug 422 errors
"""

def test_config_access():
    """設定ファイルから値を正しく読み取れるかテスト"""
    import yaml
    
    with open('config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    print("Config structure:")
    print(f"models.embedding: {config['models']['embedding']}")
    print(f"models.generation: {config['models']['generation']}")
    print(f"models.reranker: {config['models']['reranker']}")
    
    # main.pyで参照している値をチェック
    try:
        llm_model = config['models']['generation']  # 修正後
        print(f"✅ LLM model access successful: {llm_model}")
    except KeyError as e:
        print(f"❌ LLM model access failed: {e}")
    
    try:
        masking_enabled = config['masking']['enabled']
        print(f"✅ Masking config access successful: {masking_enabled}")
    except KeyError as e:
        print(f"❌ Masking config access failed: {e}")

def test_schema_validation():
    """スキーマが正しく定義されているかテスト"""
    from api.schemas import AskRequest, AskResponse
    from pydantic import ValidationError
    
    # AskRequestのテスト
    try:
        request = AskRequest(question="テスト質問")
        print(f"✅ AskRequest validation successful: {request}")
    except ValidationError as e:
        print(f"❌ AskRequest validation failed: {e}")
    
    # AskResponseのテスト
    try:
        response = AskResponse(
            answer="テスト回答",
            citations=[],
            used_chunks=1,
            params={"test": "value"},
            timings_ms={"total": 100.0},
            models={"embedding": "test", "llm": "test", "reranker": "test"},
            masking={"enabled": False},
            error=None
        )
        print(f"✅ AskResponse validation successful")
    except ValidationError as e:
        print(f"❌ AskResponse validation failed: {e}")

if __name__ == "__main__":
    print("=== Configuration Test ===")
    test_config_access()
    
    print("\n=== Schema Validation Test ===")
    test_schema_validation()
