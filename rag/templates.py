from typing import List, Dict, Any

class PromptTemplate:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.output_length_range = config['generation']['output_length_range']
    
    def create_rag_prompt(self, question: str, chunks: List[Dict[str, Any]]) -> str:
        """RAG用プロンプト生成"""
        
        # コンテキスト作成
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            metadata = chunk['chunk'].get('metadata', {})
            doc_title = metadata.get('title', '不明')
            section = metadata.get('section', '')
            url = metadata.get('url', '')
            
            # 出典情報
            source_info = f"出典{i}: {doc_title}"
            if section:
                source_info += f" §{section}"
            if url:
                source_info += f" ({url})"
            
            context_parts.append(f"{source_info}\n{chunk['chunk']['content']}\n")
        
        context = "\n".join(context_parts)
        
        # プロンプト構築
        prompt = f"""以下は社内規程に関する質問への回答タスクです。提供されたコンテキストを基に、正確で簡潔な回答を作成してください。

【質問】
{question}

【コンテキスト】
{context}

【回答指示】
1. **要点を3つ**：最も重要なポイントを3つに絞って説明してください
2. **注意事項**：特に注意すべき点や例外があれば記載してください  
3. **出典明記**：必ず「出典：文書名 §X.Y / 節名（URL）」の形式で出典を明記してください
4. **文字数**：{self.output_length_range[0]}〜{self.output_length_range[1]}字で回答してください
5. **文体**：です・ます調の丁寧語で記載してください

【回答が困難な場合】
コンテキストに十分な情報がない場合は、「申し訳ございませんが、提供された情報では十分な回答ができません」と前置きし、不足している情報を具体的に箇条書きで示してください。

【回答】"""

        return prompt
    
    def create_insufficient_info_response(self, question: str, missing_info: List[str]) -> str:
        """情報不足時の回答生成"""
        response = "申し訳ございませんが、お尋ねの件について十分な情報を見つけることができませんでした。\n\n"
        response += "より正確な回答のために、以下の情報が不足している可能性があります：\n\n"
        
        for i, info in enumerate(missing_info, 1):
            response += f"{i}. {info}\n"
        
        response += "\nより具体的な質問や、関連する規程名・条項番号を含めて再度お尋ねいただけますでしょうか。"
        
        return response
