# CodeDocAI Cloud

Review Python documentation in public GitHub repositories. The original FastAPI agents and React/Vite dashboard now support a local SQLite demo and a single-instance SaaS configuration with Supabase Auth and PostgreSQL.

## Local demo on Windows

Run these commands from CodeDocAI_Cloud in two PowerShell terminals. Use Python 3.11 and Node 22.18 or compatible versions. Skip virtual environment creation and dependency installation if already set up.

~~~powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

~~~powershell
cd frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
~~~

Open http://127.0.0.1:5173 and select **Open dashboard**. Try **Analyze Repository** with https://github.com/pypa/sampleproject. Reopen the result from **Recent scans**. The API reference is at http://127.0.0.1:8000/docs. The local demo shares one identity and SQLite database on this machine. Keep it on loopback and never put a proxy in front of local mode.

## Gemini setup

Static scans work without credentials. For generation, use only an authorized, non-billed project. Set GEMINI_API_KEY and an available GEMINI_MODEL in backend/.env and restart the API. The checkpoint default gemini-3.8-flash is unverified. Confirm availability and free-tier limits in your project before use. Never put a Gemini key, database URL or service-role key in browser variables, chat or Git. There is no provider fallback. The app cannot verify billing status.

For a live synthetic check after confirming your free-tier settings, run this from backend. This sends a short synthetic function to Gemini.

~~~powershell
.\.venv\Scripts\python -c "from app.services.docstring_generator import generate_docstring; print(generate_docstring('def double(x): return x * 2', 'double', ['x'], None))"
~~~

For real reviews, select one function first. Submit only public, non-confidential code you have permission to share. Gemini receives the selected function including nested definitions and comments. Inspect **Before**, the proposed text and the patch before downloading. Each patch targets a single function on the scanned HEAD. Use git apply --check on the matching checkout. Recheck overlapping patches individually. No push, commit or source modification happens automatically.

## Cloud configuration

Use a dedicated PostgreSQL database and a Supabase project with email/password Auth. Configure the frontend origin and confirmation redirect in Supabase. Use the same Supabase project on both sides. Keep signups restricted during the pilot.

| Location | Settings |
| --- | --- |
| backend/.env or runtime secrets | APP_MODE=cloud, DATABASE_URL, SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, CORS_ORIGINS, GEMINI_API_KEY, GEMINI_MODEL |
| frontend/.env or build variables | VITE_API_BASE_URL, VITE_SUPABASE_URL, VITE_SUPABASE_PUBLISHABLE_KEY |

Use HTTPS origins without trailing slashes. CORS_ORIGINS accepts a comma-separated list of exact frontend origins. Use a PostgreSQL connection string with TLS for remote connections. The server role needs permission to create and manage its own codedocai schema. Keep that schema private and outside any exposed data API. Startup creates tables and indexes and adds owner_id to older local history. Existing SQLite history remains local. Back up databases before upgrades.

The browser uses Supabase sessions. FastAPI verifies each bearer token through the configured Supabase user endpoint and derives ownership from the returned UUID. Queries for jobs, history, aggregate metrics and cache entries include the owner. Isolation is enforced in application code. No direct browser database access is required.

### Container builds

Run from the project root with the three public VITE variables in your shell environment. The frontend embeds these values at build time.

~~~powershell
docker build -t codedocai-api ./backend
docker build --build-arg VITE_API_BASE_URL --build-arg VITE_SUPABASE_URL --build-arg VITE_SUPABASE_PUBLISHABLE_KEY -t codedocai-web ./frontend
~~~

Provide cloud settings at API runtime. The API image listens on 8000 and the web image serves the SPA on 80. Use a single API replica and one Uvicorn worker. Set explicit CPU, memory and request-size limits, TLS, restricted ingress and external rate limits before hosting. Verify real sign-in, email confirmation, two-user isolation, provider quotas and data retention before any public release. No hosting or paid service is provisioned by these files.

## How a review works

1. React submits POST /api/jobs/analyze or /api/jobs/generate and polls GET /api/jobs/{id}. The original synchronous endpoints remain available with the same checks. One background thread claims queued work from the database. Waiting jobs survive restarts. Interrupted work is marked failed to avoid repeating provider calls.
2. The backend downloads a public HEAD archive without credentials. Limits are 20 MB compressed, 500 Python files, 256 KB per file and 12 MB of Python source. Extraction is temporary. The app parses Python with AST and never executes repository code.
3. Coverage counts functions with nonempty docstrings. A Google-style Args section triggers signature and explicit exception checks. Stale docs still count toward presence. Arbitrary prose and semantic drift can escape detection.
4. The generator proposes text, static checks compare claims with source, the verifier returns schema-checked JSON, and the revision agent makes at most two corrections. Each function uses at most six provider calls. Approval requires both checks. Scores are model estimates. Five labeled static examples are regression checks and cannot establish model accuracy.
5. Approved reviews are cached by owner, function source, model and prompt version. Bump review-v1 in orchestrator.py when changing review semantics. Results include reported tokens, completed call latency and cache hits. Patches are parsed before export. Unsupported paths or unsafe transformations can omit a patch.

Each account can start five scans per minute and keep two active jobs. Rolling 24-hour limits are 50 scans and 20 requested generation slots. Reservations count even on failures or cache hits. These limits do not guarantee provider quota or prevent costs on a billed account. The dashboard and analytics use GET /api/workspace with up to 60 recent jobs. Issues shows up to 1,000 findings from the latest analysis per repository. Open a scan to see all its results. Scan history also provides up to 250 saved reviews. Summaries cover all saved reviews including repeats. Results, selected public function source, patch context, generated text and cached reviews persist until removed by the operator. There is no automatic retention policy yet.

## Verification

~~~powershell
cd backend
.\.venv\Scripts\python -m pytest -q
cd ../frontend
npm.cmd run build
~~~

Git must be on PATH for patch tests. Set TEST_DATABASE_URL only to a disposable PostgreSQL database to include both PostgreSQL tests. They create schema and rows and run startup recovery. The other tests use temporary SQLite files. Gemini, Supabase and GitHub requests are simulated in automated tests. The live public scan is a separate smoke check.
## Restarting this Windows development setup

The authenticated local setup uses Supabase Auth, a loopback PostgreSQL cluster under %LOCALAPPDATA%\CodeDocAI\postgres on port 55439, and the model selected in backend/.env. The separate SQLite demo is still available on a clean checkout. The local database and its credentials are specific to this PC. Keep the admin-password file under %LOCALAPPDATA%\CodeDocAI private.

Run .\start.ps1 from backend to start the existing local database when needed and launch the API. Run npm.cmd run dev -- --host 127.0.0.1 from frontend. Include http://127.0.0.1:5173/ in the Supabase redirect allowlist for local email confirmation.

For an optional live pipeline check, run .\.venv\Scripts\python smoke_gemini.py --live from backend after verifying free-tier eligibility. It tests one missing and one stale docstring, may make up to 12 provider calls, and uses a temporary database. Approval and patch availability are smoke checks. Read the generated text to assess correctness.
