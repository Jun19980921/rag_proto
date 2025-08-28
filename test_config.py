#!/usr/bin/env python3
"""
設定ファイルテスト
"""

import yaml
import os

def test_config():
    print("🔍 設定ファイルテスト開始")
    
    # 現在のディレクトリ確認
    print(f"📁 現在のディレクトリ: {os.getcwd()}")
    
    # config.yamlの存在確認
    if os.path.exists("config.yaml"):
        print("✅ config.yaml が見つかりました")
    else:
        print("❌ config.yaml が見つかりません")
        return
    
    # 設定ファイル読み込みテスト
    try:
        with open("config.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        print("✅ config.yaml 読み込み成功")
        
        # chunking設定の確認
        if 'chunking' in config:
            print(f"✅ chunking設定あり: {config['chunking']}")
        else:
            print("❌ chunking設定なし")
            
        # MarkdownParserテスト
        print("\n📝 MarkdownParserテスト")
        from parsers.md import MarkdownParser
        parser = MarkdownParser(config)
        print(f"✅ MarkdownParser初期化成功: chunk_size={parser.chunk_size}")
        
    except Exception as e:
        print(f"❌ エラー: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_config()
