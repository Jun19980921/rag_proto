.PHONY: init run ingest test bench clean logs help

# 環境初期化
init:
	@echo "Initializing RAG Prototype..."
	pip install -r requirements.txt
	@if not exist .env ( copy configs\.env.example .env && echo Please edit .env with your API keys )
	@if not exist index mkdir index
	@if not exist runs mkdir runs

# サーバー起動
run:
	@echo "Starting RAG server..."
	cd api && python main.py

# サーバー起動（回答ログ保存あり）
run-with-logs:
	@echo "Starting RAG server with answer logging..."
	cd api && python main.py --store-answer

# 文書インジェスト
ingest:
	@echo "Ingesting sample documents..."
	curl -X POST "http://127.0.0.1:8000/ingest" \
		-H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" \
		-H "Content-Type: application/json" \
		-d "{\"src\": \"./corpus_sample\"}"

# 単一質問テスト
test-ask:
	@echo "Testing single question..."
	curl -X POST "http://127.0.0.1:8000/ask" \
		-H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" \
		-H "Content-Type: application/json" \
		-d "{\"id\": \"TEST01\", \"question\": \"労働時間の上限は何時間ですか？\"}"

# バッチテスト
test-batch:
	@echo "Testing batch questions..."
	curl -X POST "http://127.0.0.1:8000/batch/ask" \
		-H "Authorization: Bearer abcd1234efgh5678ijkl9012mnop3456" \
		-H "Content-Type: application/json" \
		-d "{\"items\": [{\"id\": \"B01\", \"question\": \"労働時間の上限は？\"}, {\"id\": \"B02\", \"question\": \"時間外労働の割増賃金は？\"}]}"

# ヘルスチェック
health:
	@echo "Checking server health..."
	curl -X GET "http://127.0.0.1:8000/health"

# テスト関連コマンド
test:
	@echo "Running all tests..."
	python -m pytest tests/ -v

test-unit:
	@echo "Running unit tests..."
	python -m pytest tests/ -v -m "unit"

test-integration:
	@echo "Running integration tests..."
	python -m pytest tests/ -v -m "integration"

test-api:
	@echo "Running API tests..."
	python -m pytest tests/test_api_endpoints.py -v

test-performance:
	@echo "Running performance tests..."
	python -m pytest tests/test_performance.py -v -m "slow"

test-coverage:
	@echo "Running tests with coverage..."
	python -m pytest tests/ --cov=. --cov-report=html --cov-report=term

# ベンチマーク（qset_sample.csv使用）
bench:
	@echo "Running sequential benchmark with sample questions..."
	@echo "Note: Requires server to be running and documents ingested"
	python benchmark.py --questions qsets/qset_sample.csv --mode sequential --output benchmark_sequential.json

# バッチベンチマーク
bench-batch:
	@echo "Running batch benchmark with sample questions..."
	python benchmark.py --questions qsets/qset_sample.csv --mode batch --batch-size 5 --output benchmark_batch.json

# 両方のベンチマーク
bench-all:
	@echo "Running comprehensive benchmark..."
	python benchmark.py --questions qsets/qset_sample.csv --mode both --output benchmark_complete.json

# 単一質問テスト
test-single:
	@echo "Testing single question..."
	python benchmark.py --single "労働時間の上限は何時間ですか？"

# ログ確認
logs:
	@echo "Recent log directories:"
	@if exist runs ( dir runs /ad /b | sort /r | head -5 ) else ( echo No logs found )

# 今日のログ詳細
logs-today:
	@set TODAY=%date:~0,4%-%date:~5,2%-%date:~8,2%
	@if exist runs\%TODAY% ( echo Logs for %TODAY%: && dir runs\%TODAY% ) else ( echo No logs for today )

# クリーンアップ
clean:
	@echo "Cleaning up..."
	@if exist index rmdir /s /q index
	@if exist runs rmdir /s /q runs
	@if exist __pycache__ rmdir /s /q __pycache__
	@echo "Cleanup completed"

# プロジェクト統計
stats:
	@echo "Project Statistics:"
	@echo "Lines of code:"
	@powershell -Command "Get-ChildItem -Recurse -Include *.py | ForEach-Object { Get-Content $_.FullName | Measure-Object -Line } | Measure-Object -Property Lines -Sum | Select-Object Sum"
	@echo "Sample documents:"
	@if exist corpus_sample ( dir corpus_sample\*.md /b | find /c /v "" ) else ( echo 0 )
	@echo "Configuration files:"
	@if exist configs ( dir configs /b | find /c /v "" ) else ( echo 0 )

# ヘルプ
help:
	@echo "Available commands:"
	@echo "  init          - Initialize environment and install dependencies"
	@echo "  run           - Start RAG server"
	@echo "  run-with-logs - Start server with full answer logging"
	@echo "  ingest        - Ingest sample documents"
	@echo "  test-ask      - Test single question"
	@echo "  test-batch    - Test batch questions"
	@echo "  health        - Check server health"
	@echo "  bench         - Run benchmark with sample questions"
	@echo "  logs          - Show recent log directories"
	@echo "  logs-today    - Show today's log details"
	@echo "  clean         - Clean up generated files"
	@echo "  stats         - Show project statistics"
	@echo "  help          - Show this help message"
