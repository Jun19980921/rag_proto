import openai
import time
from typing import Dict, Any, Tuple
from rag.templates import PromptTemplate

class LLMGenerator:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = openai.OpenAI()
        self.template = PromptTemplate(config)
    
    def generate_answer(self, question: str, chunks: list, gating_passed: bool, missing_info: list = None) -> Tuple[str, Dict]:
        """回答生成"""
        start_time = time.time()
        timings = {}
        
        if not gating_passed:
            # ゲーティング不通過時は定型回答
            answer = self.template.create_insufficient_info_response(question, missing_info or [])
            timings['generation'] = (time.time() - start_time) * 1000
            return answer, timings
        
        # プロンプト作成
        prompt_start = time.time()
        prompt = self.template.create_rag_prompt(question, chunks)
        timings['prompt_creation'] = (time.time() - prompt_start) * 1000
        
        # LLM呼び出し
        llm_start = time.time()
        try:
            response = self.client.chat.completions.create(
                model=self.config['models']['llm'],
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=self.config['generation']['temperature'],
                max_tokens=self.config['generation']['max_tokens']
            )
            
            answer = response.choices[0].message.content.strip()
            timings['llm_api'] = (time.time() - llm_start) * 1000
            
        except Exception as e:
            print(f"LLM generation failed: {e}")
            answer = self.template.create_insufficient_info_response(
                question, 
                ["システムエラーが発生しました。しばらく時間をおいて再度お試しください。"]
            )
            timings['llm_api'] = (time.time() - llm_start) * 1000
        
        timings['generation'] = (time.time() - start_time) * 1000
        return answer, timings
