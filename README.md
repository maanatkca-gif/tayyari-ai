# Tayyari AI

Multi-agent study partner and adaptive quiz tutor built with **FastAPI**, **LangGraph**, **PostgreSQL / SQLite**, and **Next.js (TypeScript + Tailwind + Framer Motion)**.

## Features
- **10-Agent Architecture**: Orchestrator (LangGraph), Profiler, Planner, Researcher, Tutor, Quiz Maker, Blind Verifier, Evaluator, Pure-Code Coach (FSRS spaced repetition), and News Radar.
- **Central LLM Router (`backend/app/llm/router.py`)**: Provider-agnostic OpenAI-compatible routing across Groq, Gemini, and optional xAI with per-model RPM/RPD/TPM/TPD quota tracking, `retry-after` cooldown, and JSON schema validation.
- **Answer-Sheet UI & Animations**: Signature animated **Bubble Strip** (`● ● ● ● ○`), Light/Dark paper tokens, keyboard-accessible quiz (`1–4` select, `Enter` submit), toggleable timer, cited lessons, and all 4 UI states (loading, empty, error, quota exhausted).

## Quick Start (Local)

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Run backend tests (including 30-item eval suite):
```powershell
.\.venv\Scripts\pytest.exe -v
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Docker Compose (PostgreSQL + pgvector + Backend)
Copy `.env.example` to `.env`, add your API keys (`GROQ_API_KEY`, `GEMINI_API_KEY`, `TAVILY_API_KEY`), and run:
```powershell
docker compose up --build
```
