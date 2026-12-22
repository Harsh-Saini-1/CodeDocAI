# CodeDocAI Cloud — migration checkpoint

A cloud-based continuation of the original CodeDocAI multi-agent Python documentation tool.

## Run locally (Windows PowerShell)

Create a Gemini API key at https://aistudio.google.com/apikey. Do not share it, paste it into a chat, or commit it. Use only authorized public non-confidential code on Google's free tier.

Terminal 1:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Set GEMINI_API_KEY in backend/.env and check the model in your AI Studio project. GEMINI_MODEL defaults to gemini-3.8-flash, and can be changed to an available Gemini model. The backend refuses per-request arbitrary model selection. Keep the project in its free tier if zero API spending is required.

Terminal 2:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. API documentation: http://127.0.0.1:8000/docs. A public GitHub URL is required for scanning. Start with one to three functions.

## What's done
- Existing generator, static validator, verifier, and capped revision flow preserved.
- Gemini REST client replaces local Ollama calls. API key loaded only on backend. No live key included.
- Public GitHub ZIP snapshots are bounded, extracted in temporary directories (Python files only), and never executed.
- Basic detected stale Google-style parameter documentation as well as missing docstrings can be regenerated.
- Source disclosure confirmation required for generation; scan caps protect the local demo.
- Existing React dashboard adapted; original package dependencies corrected.
- SQLite retained for local history and automatically initialized. No existing user database was copied.
- New and existing backend tests pass (25 tests); frontend builds. External Gemini/GitHub calls in tests were mocked. No live credentials were used.

## Important limitations
This is a local development checkpoint, not a deployed multi-tenant SaaS. Do not expose it publicly before adding authentication, tenant-scoped persistence, quotas/rate limiting, durable background jobs and deployment configuration. Private repositories and uploads are not supported. Static stale detection currently applies to existing Google-style Args sections; semantic checking of already documented functions is not exhaustive. The six-call max per function is a bound on the current orchestration, not an API quota guarantee. The original verifier score is model-estimated, not measured accuracy.

Continue using CODEX_HANDOFF.md.
