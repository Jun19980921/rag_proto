# OpenAI APIテスト用スクリプト
import os
from dotenv import load_dotenv
import openai

load_dotenv('.env')

print("OPENAI_API_KEY exists:", bool(os.getenv('OPENAI_API_KEY')))
print("API Key prefix:", os.getenv('OPENAI_API_KEY', '')[:20] + '...')

try:
    client = openai.OpenAI()
    # 最小限のテスト
    response = client.models.list()
    print("✅ OpenAI API connection successful")
    
    # Embedding API テスト
    response = client.embeddings.create(
        model='text-embedding-3-small',
        input='test'
    )
    print("✅ OpenAI Embedding API working")
    print(f"Embedding dimension: {len(response.data[0].embedding)}")
    
except openai.AuthenticationError as e:
    print("❌ Authentication Error:", e)
    print("APIキーが無効または期限切れです")
except openai.RateLimitError as e:
    print("❌ Rate Limit Error:", e)
    print("APIの利用制限に達しています")
except openai.APIError as e:
    print("❌ API Error:", e)
except Exception as e:
    print("❌ Unknown Error:", e)
