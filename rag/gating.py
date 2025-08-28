from typing import List, Dict, Tuple, Any
import re

class QualityGating:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.min_top1_score = config['gating']['min_top1_score']
        self.min_top3_avg_score = config['gating']['min_top3_avg_score'] 
        self.min_section_diversity = config['gating']['min_section_diversity']
    
    def _extract_section_info(self, chunk: Dict[str, Any]) -> str:
        """チャンクから節情報を抽出"""
        metadata = chunk.get('metadata', {})
        
        # 節番号（§1.1, §2.3 など）
        section = metadata.get('section', '')
        if section:
            return section
        
        # チャンクタイトルから節番号を抽出
        title = metadata.get('title', '')
        section_match = re.search(r'§?(\d+\.?\d*)', title)
        if section_match:
            return section_match.group(1)
        
        # フォールバック：文書ID
        return metadata.get('doc_id', 'unknown')
    
    def _calculate_section_diversity(self, chunks: List[Dict[str, Any]]) -> int:
        """節の多様性を計算"""
        sections = set()
        for chunk in chunks:
            section = self._extract_section_info(chunk['chunk'])
            if section and section != 'unknown':
                # 節番号の主要部分を抽出（1.1 → 1, 2.3 → 2）
                main_section = section.split('.')[0] if '.' in section else section
                sections.add(main_section)
        
        return len(sections)
    
    def evaluate(self, reranked_chunks: List[Dict[str, Any]]) -> Tuple[bool, Dict[str, Any], List[str]]:
        """ゲーティング評価"""
        if not reranked_chunks:
            return False, {}, ["検索結果が見つかりませんでした"]
        
        # トップ1スコア
        top1_score = reranked_chunks[0]['rerank_score']
        
        # トップ3平均スコア
        top3_scores = [chunk['rerank_score'] for chunk in reranked_chunks[:3]]
        top3_avg_score = sum(top3_scores) / len(top3_scores)
        
        # 節多様性
        section_diversity = self._calculate_section_diversity(reranked_chunks[:10])
        
        # 評価結果
        metrics = {
            'top1_score': top1_score,
            'top3_avg_score': top3_avg_score,
            'section_diversity': section_diversity,
            'thresholds': {
                'min_top1_score': self.min_top1_score,
                'min_top3_avg_score': self.min_top3_avg_score,
                'min_section_diversity': self.min_section_diversity
            }
        }
        
        # 不足情報の収集
        missing_info = []
        
        if top1_score < self.min_top1_score:
            missing_info.append(f"最も関連性の高い情報の信頼度が不足しています（{top1_score:.3f} < {self.min_top1_score}）")
        
        if top3_avg_score < self.min_top3_avg_score:
            missing_info.append(f"上位候補の平均信頼度が不足しています（{top3_avg_score:.3f} < {self.min_top3_avg_score}）")
        
        if section_diversity < self.min_section_diversity:
            missing_info.append(f"情報源の多様性が不足しています（{section_diversity}節 < {self.min_section_diversity}節）")
        
        # ゲート通過判定
        passed = (
            top1_score >= self.min_top1_score and
            top3_avg_score >= self.min_top3_avg_score and
            section_diversity >= self.min_section_diversity
        )
        
        return passed, metrics, missing_info
    
    def filter_final_chunks(self, reranked_chunks: List[Dict[str, Any]], max_final: int = 10, max_per_doc: int = 3) -> List[Dict[str, Any]]:
        """最終的なチャンク選択（文書あたりの上限適用）"""
        doc_counts = {}
        final_chunks = []
        
        for chunk in reranked_chunks[:max_final * 2]:  # 余裕を持って処理
            doc_id = chunk['chunk'].get('metadata', {}).get('doc_id', 'unknown')
            
            if doc_counts.get(doc_id, 0) < max_per_doc:
                final_chunks.append(chunk)
                doc_counts[doc_id] = doc_counts.get(doc_id, 0) + 1
                
                if len(final_chunks) >= max_final:
                    break
        
        return final_chunks
