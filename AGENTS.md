# AGENTS.md

## Cursor Cloud specific instructions

### Project overview

LearnLoop is a learning/self-testing/feedback-loop web app with a Python FastAPI backend (port 8000) and Next.js 15 frontend (port 3000). Uses embedded SQLite — no external database or infrastructure required.

### Running services

**Backend:**
```bash
cd backend && PYTHONPATH=. python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend:**
```bash
cd frontend && npm run dev
```

The frontend proxies `/api/*` and `/health` to the backend at `http://127.0.0.1:8000` via Next.js rewrites in `next.config.ts`.

### Testing

- **Backend tests:** `cd backend && PYTHONPATH=. python3 -m pytest tests/ -q`
- **Frontend lint:** `cd frontend && npm run lint`
- **Frontend build (type check):** `cd frontend && npm run build`

### Non-obvious caveats

- The LLM defaults to `mock` mode (`LLM_PROVIDER=mock`) — fully functional for dev/testing without any API keys.
- The backend auto-creates the SQLite database file at `./data/learnloop.db` on first startup (relative to backend working directory).
- `PYTHONPATH=.` is required when running the backend or tests from the `backend/` directory.
- The frontend ESLint setup uses ESLint 8 with `eslint-config-next@15.1.0` (`.eslintrc.json` with `"extends": "next/core-web-vitals"`). ESLint 9 flat config is incompatible with the current `eslint-config-next` version.
- Background jobs (manual generation, exam generation) complete near-instantly with mock LLM. Poll `/api/units/jobs/{job_id}` to check completion.
- Single-user mode is enabled by default — no authentication required for API calls.
