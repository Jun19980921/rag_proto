@echo off
cd /d "c:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto"
call conda activate rag_proto
set PYTHONPATH=c:\Users\june7\Documents\01_Python\02_Rag_Diagnostic\rag_proto
start "RAG Server" cmd /k "uvicorn api.main:app --host 127.0.0.1 --port 8055"
timeout /t 5 /nobreak
python comprehensive_test.py
pause
