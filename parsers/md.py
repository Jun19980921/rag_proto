import os
import re
from typing import List, Dict, Any
from markdown_it import MarkdownIt

class MarkdownParser:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.chunk_size = config['chunking']['size']
        self.chunk_overlap = config['chunking']['overlap']
        self.md = MarkdownIt()
    
    def parse_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Markdownファイルをパース"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # メタデータ抽出（ファイル先頭のコメント形式想定）
        metadata = self._extract_metadata(content, file_path)
        
        # 見出し構造でセクション分割
        sections = self._split_by_headers(content)
        
        # チャンク生成
        chunks = []
        for i, section in enumerate(sections):
            section_chunks = self._create_chunks(section, metadata, i)
            chunks.extend(section_chunks)
        
        return chunks
    
    def _extract_metadata(self, content: str, file_path: str) -> Dict[str, Any]:
        """ファイルからメタデータ抽出"""
        filename = os.path.basename(file_path)
        doc_id = filename.replace('.md', '')
        
        metadata = {
            'doc_id': doc_id,
            'title': filename,
            'file_path': file_path,
            'url': None,
            'license': None,
            'updated_date': None
        }
        
        # 先頭コメントからメタデータ抽出
        lines = content.split('\n')[:10]  # 最初の10行をチェック
        for line in lines:
            if '出典:' in line or 'source:' in line.lower():
                metadata['title'] = line.split(':', 1)[1].strip()
            elif 'url:' in line.lower():
                metadata['url'] = line.split(':', 1)[1].strip()
            elif 'ライセンス:' in line or 'license:' in line.lower():
                metadata['license'] = line.split(':', 1)[1].strip()
            elif '更新日:' in line or 'updated:' in line.lower():
                metadata['updated_date'] = line.split(':', 1)[1].strip()
        
        return metadata
    
    def _split_by_headers(self, content: str) -> List[Dict[str, Any]]:
        """見出しでセクション分割"""
        sections = []
        current_section = {
            'header': '',
            'level': 0,
            'content': '',
            'section_number': ''
        }
        
        lines = content.split('\n')
        for line in lines:
            # Markdown見出し検出
            header_match = re.match(r'^(#{1,6})\s+(.+)', line)
            if header_match:
                # 前のセクションを保存
                if current_section['content'].strip():
                    sections.append(current_section.copy())
                
                # 新しいセクションを開始
                level = len(header_match.group(1))
                header_text = header_match.group(2)
                
                # 節番号抽出
                section_number = ''
                section_match = re.search(r'§?(\d+\.?\d*)', header_text)
                if section_match:
                    section_number = section_match.group(1)
                
                current_section = {
                    'header': header_text,
                    'level': level,
                    'content': line + '\n',
                    'section_number': section_number
                }
            else:
                current_section['content'] += line + '\n'
        
        # 最後のセクションを追加
        if current_section['content'].strip():
            sections.append(current_section)
        
        return sections
    
    def _create_chunks(self, section: Dict[str, Any], base_metadata: Dict[str, Any], section_idx: int) -> List[Dict[str, Any]]:
        """セクションからチャンク作成"""
        content = section['content'].strip()
        if not content:
            return []
        
        chunks = []
        
        # 短いセクションはそのまま1チャンク
        if len(content) <= self.chunk_size:
            chunk_metadata = base_metadata.copy()
            chunk_metadata.update({
                'section': section['section_number'] or f"section_{section_idx}",
                'header': section['header'],
                'section_level': section['level']
            })
            
            chunks.append({
                'id': f"{base_metadata['doc_id']}_{section_idx}_0",
                'content': content,
                'metadata': chunk_metadata
            })
        else:
            # 長いセクションは分割
            chunk_count = 0
            start = 0
            
            while start < len(content):
                end = start + self.chunk_size
                
                # 次のチャンクとの重複を考慮
                if end < len(content):
                    # 適切な区切り位置を探す（文末、改行等）
                    for delimiter in ['\n\n', '。', '\n', ' ']:
                        last_delim = content.rfind(delimiter, start, end)
                        if last_delim > start:
                            end = last_delim + len(delimiter)
                            break
                
                chunk_content = content[start:end].strip()
                if chunk_content:
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata.update({
                        'section': section['section_number'] or f"section_{section_idx}",
                        'header': section['header'],
                        'section_level': section['level'],
                        'chunk_index': chunk_count
                    })
                    
                    chunks.append({
                        'id': f"{base_metadata['doc_id']}_{section_idx}_{chunk_count}",
                        'content': chunk_content,
                        'metadata': chunk_metadata
                    })
                    
                    chunk_count += 1
                
                # 次の開始位置（オーバーラップ考慮）
                start = max(start + 1, end - self.chunk_overlap)
        
        return chunks
