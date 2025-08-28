"""
Quality Gating 単体テスト
"""
import pytest
from unittest.mock import Mock

class TestQualityGating:
    """QualityGating単体テスト"""
    
    @pytest.fixture
    def gating(self, test_config):
        """テスト用Gatingインスタンス"""
        from rag.gating import QualityGating
        return QualityGating(test_config)
    
    def test_init(self, gating, test_config):
        """初期化テスト"""
        assert gating.config is not None
        assert gating.min_top1_score == test_config['gating']['min_top1_score']
        assert gating.min_top3_avg_score == test_config['gating']['min_top3_avg_score']
        assert gating.min_section_diversity == test_config['gating']['min_section_diversity']
    
    def test_should_answer_high_quality(self, gating):
        """高品質結果での回答許可テスト"""
        documents = [
            {
                "id": "doc1",
                "content": "第1条 労働者の権利について",
                "rerank_score": 0.9,
                "metadata": {"section": "第1条"}
            },
            {
                "id": "doc2", 
                "content": "第2条 使用者の義務について",
                "rerank_score": 0.8,
                "metadata": {"section": "第2条"}
            },
            {
                "id": "doc3",
                "content": "第3条 労働時間について",
                "rerank_score": 0.7,
                "metadata": {"section": "第3条"}
            }
        ]
        
        should_answer, quality_info, reasons = gating.evaluate(documents)
        
        assert should_answer is True
        assert quality_info["top1_score"] == 0.9
    
    def test_should_not_answer_low_top1_score(self, gating):
        """top1スコア低下での回答拒否テスト"""
        documents = [
            {
                "id": "doc1",
                "content": "あいまいな内容",
                "rerank_score": 0.5,  # しきい値0.65未満
                "metadata": {"section": "不明"}
            }
        ]
        
        should_answer, reason = gating.should_answer(documents)
        
        assert should_answer is False
        assert "最上位文書の関連性が低い" in reason
    
    def test_should_not_answer_low_avg_score(self, gating):
        """平均スコア低下での回答拒否テスト"""
        documents = [
            {
                "id": "doc1",
                "content": "内容1",
                "rerank_score": 0.7,  # top1は基準クリア
                "metadata": {"section": "第1条"}
            },
            {
                "id": "doc2",
                "content": "内容2", 
                "rerank_score": 0.4,  # 平均を下げる
                "metadata": {"section": "第2条"}
            },
            {
                "id": "doc3",
                "content": "内容3",
                "rerank_score": 0.3,  # 平均を下げる
                "metadata": {"section": "第3条"}
            }
        ]
        
        should_answer, reason = gating.should_answer(documents)
        
        assert should_answer is False
        assert "上位文書群の平均関連性が低い" in reason
    
    def test_should_not_answer_low_diversity(self, gating):
        """多様性不足での回答拒否テスト"""
        documents = [
            {
                "id": "doc1",
                "content": "第1条 内容A",
                "rerank_score": 0.9,
                "metadata": {"section": "第1条"}
            },
            {
                "id": "doc2",
                "content": "第1条 内容B",
                "rerank_score": 0.8,
                "metadata": {"section": "第1条"}  # 同じセクション
            },
            {
                "id": "doc3",
                "content": "第1条 内容C", 
                "rerank_score": 0.7,
                "metadata": {"section": "第1条"}  # 同じセクション
            }
        ]
        
        should_answer, reason = gating.should_answer(documents)
        
        assert should_answer is False
        assert "文書の多様性が不足" in reason
    
    def test_calculate_section_diversity(self, gating):
        """セクション多様性計算テスト"""
        documents = [
            {"metadata": {"section": "第1条"}},
            {"metadata": {"section": "第2条"}},
            {"metadata": {"section": "第1条"}},  # 重複
            {"metadata": {"section": "第3条"}},
        ]
        
        diversity = gating._calculate_section_diversity(documents)
        
        # ユニークセクション数: 第1条、第2条、第3条 = 3
        assert diversity == 3
    
    def test_calculate_section_diversity_with_patterns(self, gating):
        """パターンマッチング多様性計算テスト"""
        documents = [
            {"content": "第1条について説明", "metadata": {}},
            {"content": "第2条について説明", "metadata": {}},
            {"content": "項目1.1の詳細", "metadata": {}},
            {"content": "項目1.2の詳細", "metadata": {}},
        ]
        
        diversity = gating._calculate_section_diversity(documents)
        
        # 第1条、第2条、1.1、1.2 のパターンがマッチ
        assert diversity >= 2  # 少なくとも2つの異なるパターン
    
    def test_empty_documents(self, gating):
        """空文書での処理テスト"""
        documents = []
        
        should_answer, reason = gating.should_answer(documents)
        
        assert should_answer is False
        assert "文書が見つからない" in reason
    
    def test_single_document_high_quality(self, gating):
        """単一高品質文書テスト"""
        documents = [
            {
                "id": "doc1",
                "content": "第1条 明確な回答内容",
                "rerank_score": 0.95,
                "metadata": {"section": "第1条"}
            }
        ]
        
        should_answer, reason = gating.should_answer(documents)
        
        # 1つでも高品質なら多様性要件を緩和
        assert should_answer is True
