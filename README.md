<div align="center">

# CodeDocAI

**Find stale documentation in public GitHub repositories. Review a patch before you change a line.**

[Architecture](#architecture) · [Languages](#languages) · [Quick start](#quick-start) · [Evaluation](#evaluation) · [Deployment](DEPLOYMENT.md)

</div>

![CodeDocAI architecture showing the React workspace, FastAPI, repository worker, Supabase Auth, PostgreSQL and optional Gemini review](docs/architecture.svg)

## From repository to patch

| Step | What you do | What CodeDocAI returns |
| :--- | :--- | :--- |
| **01 · Scan** | Paste a public GitHub URL | A file inventory and documentation coverage by function |
| **02 · Inspect** | Open a finding | Source context, missing documentation and parameter mismatches |
| **03 · Generate** | Approve selected functions for Gemini | Language-specific documentation and validation results |
| **04 · Review** | Inspect the change against the original | A downloadable unified diff when a safe patch is available |

CodeDocAI reads source without running it. It never pushes commits or opens pull requests.

## Languages

| Language | Parser | Generated documentation | Supported examples |
| --- | --- | --- | --- |
| Python | Standard AST | Google-style docstrings | Functions, async functions and methods |
| JavaScript | Tree-sitter | JSDoc | Named functions, methods and single-variable arrows |
| TypeScript | Tree-sitter | TSDoc | Typed functions, methods, TSX and optional parameters |
| Java | Tree-sitter | Javadoc | Methods and constructors |

<details>
<summary><strong>How the dashboard counts coverage and findings</strong></summary>

The dashboard aggregates up to 60 recent jobs. Coverage counts functions with documentation, including stale documentation, in the latest analysis of each repository. File scopes can differ between runs. The issue explorer lists up to 1,000 findings, with complete file results available inside each scan. Saved reviews retain up to 250 records per filtered query. The landing preview is a labeled public snapshot, separate from account metrics.

</details>

## Architecture

| Component | Implementation | Responsibility |
| --- | --- | --- |
| [Workspace](frontend/src/) | React 19, Vite, Tailwind, Radix UI, Prism, Recharts | Repository navigation, analysis, code review and analytics |
| [API](backend/app/main.py) | FastAPI, Supabase Auth | Verify sessions and handle account requests |
| [Worker](backend/app/jobs.py) | Python, persistent job queue | Enforce quotas and process one job at a time |
| [Analyzer](backend/app/analyzer/) | Python AST, Tree-sitter | Parse mixed-language archives and compare signatures with comments |
| [Review agents](backend/app/services/) | Gemini and static rules | Generate documentation, check it and revise failed drafts |
| [Storage](backend/app/database/database.py) | PostgreSQL with forced row-level security | Isolate jobs, documentation and cached reviews by account |

### How a draft passes review

~~~mermaid
flowchart TD
  A[Missing or stale documentation] --> C{Approved cache hit?}
  C -->|Yes| P[Build patch against current file]
  C -->|No| G[Generator]
  G --> S[Static validator]
  S --> V[Verifier]
  V --> D{Both checks passed?}
  D -->|Yes| P
  D -->|No| R{Under two revisions?}
  R -->|Yes| Fix[Revision agent]
  Fix --> S
  R -->|No| M[Manual review]
  P --> U[User reviews and exports]
~~~

The generator and verifier are separate prompts on the same configured model. Cache entries use tenant, model, language, function content, existing documentation and review version. A fresh targeted review bypasses the cache. Each generation request can cover 1–10 functions with at most six model calls per function. Usage records distinguish completed provider calls and elapsed time from cache hits.

## Quick start

**Try a static scan first.** A clean checkout runs locally without a Gemini key or Supabase account. If you already have a configured environment, keep your existing settings.

### 1. Start the API

Use Python 3.11, Git, Node 22.18+ and npm. From the project root, open two PowerShell terminals.

~~~powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

### 2. Start the web client

~~~powershell
cd frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
~~~

Open [the workspace](http://127.0.0.1:5173) and [API reference](http://127.0.0.1:8000/docs). Try [pypa/sampleproject](https://github.com/pypa/sampleproject) in New analysis. A clean checkout can run on loopback with shared SQLite history and no account. Never proxy or expose this demo configuration. For the configured Windows machine, run **backend/start.ps1** instead of the uvicorn command to start the existing dedicated PostgreSQL cluster as needed. Its data stays under the current user's LocalAppData CodeDocAI folder.

For authenticated use, configure both services as described in [DEPLOYMENT.md](DEPLOYMENT.md). Static scans work without Gemini. For generation, choose an available model and a project without billing. Never submit private code or credentials. Function text, comments and nested declarations can be included in selected source.

## Verification

Run these checks from the repository root.

~~~powershell
cd backend
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python evaluate.py
cd ../frontend
npm.cmd run lint
npm.cmd run build
~~~

Set TEST_DATABASE_URL to a disposable PostgreSQL database owned by a regular role to run RLS and persistence tests. Do not use production data. The test suite simulates external services. The optional live evaluation sends synthetic code only. See [evaluation instructions](backend/evaluation/README.md) before consuming quota.

## Evaluation

[Methodology](backend/evaluation/README.md) · [Recorded results](backend/evaluation/results.json) · [Test cases](backend/evaluation/cases.json)

Twelve synthetic cases cover missing, stale and already documented functions. Eight cases required generation. Results below are from one completed Gemini 3.1 Flash-Lite run with a 120-second evaluation timeout. A prior attempt timed out before a response. Both records are in backend/evaluation. These are small regression samples. Scores from the verifier are not independent accuracy measurements.

| Language | Detection | Exact parameter names | Final static pass | Mean fresh time | Reported tokens | Cache replay hits |
| --- | --- | --- | --- | --- | --- | --- |
| Python | 3/3 | 2/2 | 2/2 | 7.328 s | 1,677 | 2/2 |
| JavaScript | 3/3 | 2/2 | 2/2 | 4.922 s | 1,446 | 2/2 |
| TypeScript | 3/3 | 2/2 | 2/2 | 5.446 s | 1,485 | 2/2 |
| Java | 3/3 | 2/2 | 2/2 | 5.852 s | 1,378 | 2/2 |
| **Total** | **12/12** | **8/8** | **8/8** | **5.887 s** | **5,986** | **8/8** |

Human semantic correctness remains unmeasured. No live case needed revision, so revision success has no denominator. Mocked tests exercise successful and exhausted revisions. After this run, inline block tags were normalized for documentation tools. All six recorded non-Python outputs passed local validation after normalization. The table reports the original live run.

## Limits and review guidance

- Public HEAD only. Limits are 20 MB downloaded, 20,000 archive entries, 500 source files, 256 KB per file and 12 MB total extracted source. Files with excessive symbol counts or nested source spans are skipped. Functions longer than 60,000 characters are skipped for generation.
- Documentation checks cover parameter mismatches, plus supported Python exception claims. Existing Python prose without an Args section is not exhaustively evaluated. Destructuring, anonymous callbacks, multi-variable arrows, declaration files and some grammar extensions have limited or no automated coverage. Classes are listed for inspection. Generation targets functions and methods.
- Names and signatures do not prove semantics. Check source and patch context on the same checkout with git apply --check. Patch export is withheld if a safe diff cannot be produced.
- Per account, two active jobs, five starts per minute, 50 scans and 20 requested generation slots per rolling day. Failed and cached reservations count. Provider limits are separate.
- The queue uses one API process. Pending jobs survive restarts. Interrupted work is marked failed rather than silently repeating provider calls. Avoid overlapping deployments.

## Deployment

Follow the [private deployment guide](DEPLOYMENT.md) for PostgreSQL, Supabase Auth, Docker and environment configuration. Use the [release gates](DEPLOYMENT.md#release-gates) before enabling public access.
