@echo off
echo Starting SimuVerse AI Backend (http://localhost:8000) and Frontend (http://localhost:5173)...
start "SimuVerse AI Backend" cmd /k "cd /d %~dp0backend && python -m alembic upgrade head && python scripts/seed_db.py && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
start "SimuVerse AI Frontend" cmd /k "cd /d %~dp0frontend && npm run dev -- --port 5173"
echo Both servers launching in separate windows.