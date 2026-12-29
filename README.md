# SimuVerse AI

**Autonomous Scenario Generation and Adaptive Simulation Platform Using Generative AI and Multi-Agent Systems**

SimuVerse AI is a full-stack enterprise training platform powered by **Google Gemini** (`google-genai` official SDK), **12 collaborating LangGraph agents**, **FastAPI**, **SQLAlchemy 2.0 + Alembic**, **PostgreSQL** (with zero-infrastructure SQLite fallback for local development), and a **React + TypeScript + Vite + Tailwind CSS + Recharts** frontend featuring light/dark navy enterprise themes.

> **Honest Engine Mode Transparency**: When `GEMINI_API_KEY` and `GEMINI_MODEL` are configured, SimuVerse AI executes live structured calls via the official `google-genai` SDK. When unset, it runs in clearly labeled **`DEMO MODE`** using a deterministic multi-agent simulation engine — never falsely representing mock outputs as live Gemini calls.

## Key Capabilities

- **Two Connected LangGraph Workflows**
  - **Workflow A (Scenario Generation)**: `Supervisor → Scenario Planning → Character Generation → Environment Initialization → Critic & Validation` (with bounded retry-revision loop).
  - **Workflow B (Interactive Simulation)**: `Memory → Decision Analysis → Environment Simulation → Character Interaction → Outcome Generation → Performance Evaluation → Adaptive Difficulty → Critic & Validation → Conditional Feedback Report`.
- **12 Dedicated Agent Modules** under `backend/app/agents/` with strict Pydantic output schemas, explicit permission-bounded tools, retry caps, and zero exposed chain-of-thought.
- **8 Simulation Domains**: Cybersecurity Incident Response (*"The Midnight Security Alert"*), Corporate Crisis Management, Customer Service Training, Software Engineering Simulation, Interview Preparation, Emergency Preparedness, Business Decision-Making, and Custom Scenario Generator.
- **Deterministic Guardrails**: Bounded numeric state transitions (0–100), weighted rubric calculation (25/25/20/20/10), rolling-average adaptive difficulty with minimum observations and cooldowns, prompt-injection isolation, content moderation, and secret redaction.
- **Enterprise RBAC**: Learner, Trainer, and Administrator roles enforced across both FastAPI dependencies and React routes (`bcrypt` + `PyJWT` access/refresh tokens with `token_version` revocation).
- **16 Complete Frontend Pages**: Landing, Login, Register, Dashboard, Marketplace, AI Scenario Builder, Scenario Preview, 3-Panel Interactive Simulation Arena, Simulation Results (PDF & JSON downloads), Performance Analytics, Simulation History, Agent Monitoring, Trainer Portal, Admin Portal, User Profile, and Settings.

## Quick Start (Local Development)

### Backend
```bash
cd backend
cp ../.env.example .env          # Optional: add GEMINI_API_KEY and GEMINI_MODEL
python -m alembic upgrade head
python scripts/seed_db.py
python -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/api/v1/docs` | Health: `http://localhost:8000/health`

### Frontend
```bash
cd frontend
npm install
npm run dev
```
UI: `http://localhost:5173`

### Seeded Fictional Demo Accounts
All seeded accounts share default dev password `SimuVerse@2026!` (override via `.env` `SEED_DEFAULT_PASSWORD`):
- **Learner**: `learner@simuverse.ai`
- **Trainer**: `trainer@simuverse.ai`
- **Administrator**: `admin@simuverse.ai`

### Docker Compose (PostgreSQL 16 + FastAPI + Nginx/React)
```bash
docker compose up --build
```
Frontend: `http://localhost:3000` | Backend: `http://localhost:8000`

## Testing & Quality Verification
```bash
# Backend
cd backend
python -m pytest --cov=app --cov-report=term-missing
python -m ruff check app tests scripts
python -m bandit -r app -ll -q

# Frontend
cd frontend
npm run typecheck
npm test
npm run build
```

## Documentation Index
See [`docs/`](docs/) for complete specifications, Mermaid diagrams, security/AI evaluation reports, deployment guides, demo script, implementation status, and the senior technical recruiter scorecard.