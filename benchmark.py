#!/usr/bin/env python3
"""
RAG Prototype CLI Benchmark Tool

Usage:
    python benchmark.py --questions qsets/qset_sample.csv --output benchmark_results.json
    python benchmark.py --single "労働時間の上限は何時間ですか？"
"""

import argparse
import asyncio
import csv
import json
import time
import aiohttp
import statistics
from typing import List, Dict, Any
from datetime import datetime

class RAGBenchmark:
    def __init__(self, base_url: str = "http://127.0.0.1:8000", 
                 auth_token: str = "abcd1234efgh5678ijkl9012mnop3456"):
        self.base_url = base_url
        self.auth_token = auth_token
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers={"Authorization": f"Bearer {self.auth_token}"}
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def health_check(self) -> bool:
        """ヘルスチェック"""
        try:
            async with self.session.get(f"{self.base_url}/health") as response:
                return response.status == 200
        except Exception as e:
            print(f"Health check failed: {e}")
            return False
    
    async def ask_question(self, question_id: str, question: str) -> Dict[str, Any]:
        """単一質問"""
        start_time = time.time()
        
        payload = {
            "id": question_id,
            "question": question
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/ask",
                json=payload
            ) as response:
                response_time = (time.time() - start_time) * 1000
                
                if response.status == 200:
                    result = await response.json()
                    result['benchmark_response_time_ms'] = response_time
                    result['status'] = 'success'
                    return result
                else:
                    error_text = await response.text()
                    return {
                        'status': 'error',
                        'error': f"HTTP {response.status}: {error_text}",
                        'benchmark_response_time_ms': response_time,
                        'question_id': question_id,
                        'question': question
                    }
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return {
                'status': 'error',
                'error': str(e),
                'benchmark_response_time_ms': response_time,
                'question_id': question_id,
                'question': question
            }
    
    async def batch_ask_questions(self, questions: List[Dict[str, str]]) -> Dict[str, Any]:
        """バッチ質問"""
        start_time = time.time()
        
        payload = {"items": questions}
        
        try:
            async with self.session.post(
                f"{self.base_url}/batch/ask",
                json=payload
            ) as response:
                response_time = (time.time() - start_time) * 1000
                
                if response.status == 200:
                    result = await response.json()
                    result['benchmark_response_time_ms'] = response_time
                    result['status'] = 'success'
                    return result
                else:
                    error_text = await response.text()
                    return {
                        'status': 'error',
                        'error': f"HTTP {response.status}: {error_text}",
                        'benchmark_response_time_ms': response_time
                    }
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return {
                'status': 'error',
                'error': str(e),
                'benchmark_response_time_ms': response_time
            }
    
    def load_questions_from_csv(self, csv_path: str) -> List[Dict[str, str]]:
        """CSVから質問読み込み"""
        questions = []
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                questions.append({
                    'id': row['id'],
                    'question': row['question']
                })
        return questions
    
    async def run_sequential_benchmark(self, questions: List[Dict[str, str]]) -> Dict[str, Any]:
        """逐次実行ベンチマーク"""
        print(f"Running sequential benchmark with {len(questions)} questions...")
        
        results = []
        response_times = []
        errors = 0
        
        for i, question in enumerate(questions, 1):
            print(f"Processing question {i}/{len(questions)}: {question['id']}")
            
            result = await self.ask_question(question['id'], question['question'])
            results.append(result)
            
            if result['status'] == 'success':
                response_times.append(result['benchmark_response_time_ms'])
                # ゲーティング情報表示
                gating_passed = result.get('params', {}).get('gating_passed', False)
                print(f"  ✓ Response time: {result['benchmark_response_time_ms']:.1f}ms, Gating: {gating_passed}")
            else:
                errors += 1
                print(f"  ✗ Error: {result['error']}")
            
            # レート制限回避
            await asyncio.sleep(6.5)  # 10回/分制限に対応
        
        # 統計計算
        stats = {}
        if response_times:
            stats = {
                'total_questions': len(questions),
                'successful_questions': len(response_times),
                'failed_questions': errors,
                'avg_response_time_ms': statistics.mean(response_times),
                'median_response_time_ms': statistics.median(response_times),
                'min_response_time_ms': min(response_times),
                'max_response_time_ms': max(response_times),
                'success_rate': len(response_times) / len(questions) * 100
            }
        
        return {
            'benchmark_type': 'sequential',
            'timestamp': datetime.now().isoformat(),
            'statistics': stats,
            'results': results
        }
    
    async def run_batch_benchmark(self, questions: List[Dict[str, str]], batch_size: int = 5) -> Dict[str, Any]:
        """バッチ実行ベンチマーク"""
        print(f"Running batch benchmark with {len(questions)} questions (batch size: {batch_size})...")
        
        results = []
        
        # バッチ分割
        for i in range(0, len(questions), batch_size):
            batch = questions[i:i+batch_size]
            print(f"Processing batch {i//batch_size + 1}: {len(batch)} questions")
            
            result = await self.batch_ask_questions(batch)
            results.append(result)
            
            if result['status'] == 'success':
                batch_time = result['benchmark_response_time_ms']
                avg_per_question = batch_time / len(batch)
                print(f"  ✓ Batch time: {batch_time:.1f}ms ({avg_per_question:.1f}ms/question)")
            else:
                print(f"  ✗ Batch error: {result['error']}")
            
            # レート制限回避
            await asyncio.sleep(12.5)  # 5回/分制限に対応
        
        return {
            'benchmark_type': 'batch',
            'timestamp': datetime.now().isoformat(),
            'batch_size': batch_size,
            'results': results
        }

async def main():
    parser = argparse.ArgumentParser(description='RAG Prototype Benchmark Tool')
    parser.add_argument('--questions', type=str, help='Path to questions CSV file')
    parser.add_argument('--single', type=str, help='Single question to test')
    parser.add_argument('--output', type=str, default='benchmark_results.json', help='Output JSON file')
    parser.add_argument('--mode', choices=['sequential', 'batch', 'both'], default='sequential', help='Benchmark mode')
    parser.add_argument('--batch-size', type=int, default=5, help='Batch size for batch mode')
    parser.add_argument('--url', type=str, default='http://127.0.0.1:8000', help='Base URL')
    parser.add_argument('--token', type=str, default='abcd1234efgh5678ijkl9012mnop3456', help='Auth token')
    
    args = parser.parse_args()
    
    async with RAGBenchmark(args.url, args.token) as benchmark:
        # ヘルスチェック
        if not await benchmark.health_check():
            print("❌ Server health check failed. Please ensure the server is running.")
            return
        
        print("✅ Server health check passed")
        
        if args.single:
            # 単一質問テスト
            print(f"\nTesting single question: {args.single}")
            result = await benchmark.ask_question("SINGLE_TEST", args.single)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return
        
        if not args.questions:
            print("❌ Please specify --questions CSV file or --single question")
            return
        
        # 質問読み込み
        questions = benchmark.load_questions_from_csv(args.questions)
        print(f"Loaded {len(questions)} questions from {args.questions}")
        
        all_results = {}
        
        # 逐次実行ベンチマーク
        if args.mode in ['sequential', 'both']:
            sequential_results = await benchmark.run_sequential_benchmark(questions)
            all_results['sequential'] = sequential_results
            
            # 統計表示
            stats = sequential_results['statistics']
            if stats:
                print(f"\n📊 Sequential Benchmark Results:")
                print(f"  Success Rate: {stats['success_rate']:.1f}%")
                print(f"  Avg Response Time: {stats['avg_response_time_ms']:.1f}ms")
                print(f"  Min/Max: {stats['min_response_time_ms']:.1f}ms / {stats['max_response_time_ms']:.1f}ms")
        
        # バッチ実行ベンチマーク
        if args.mode in ['batch', 'both']:
            batch_results = await benchmark.run_batch_benchmark(questions, args.batch_size)
            all_results['batch'] = batch_results
            
            print(f"\n📊 Batch Benchmark Results:")
            successful_batches = sum(1 for r in batch_results['results'] if r['status'] == 'success')
            print(f"  Successful Batches: {successful_batches}/{len(batch_results['results'])}")
        
        # 結果保存
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Results saved to {args.output}")

if __name__ == "__main__":
    asyncio.run(main())
