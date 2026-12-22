import json
import os
import threading
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app import access, jobs
from app.analyzer.github_repository import parse_repository_url, public_repository
from app.analyzer.parser import analyze_repository
from app.database.database import (
    get_documentation_history,
    get_documentation_summary,
    initialize_database,
    transaction,
)
from app.services.llm_client import LLMError, configured_model, metrics
from app.services.orchestrator import orchestrate_repository_docs


@asynccontextmanager
async def lifespan(app):
    access.check_config()
    initialize_database()
    jobs.recover_interrupted()
    stop = threading.Event()
    thread = threading.Thread(target=jobs.worker, args=(stop, run), daemon=True)
    thread.start()
    app.state.worker = thread
    try:
        yield
    finally:
        stop.set()
        jobs._queued.set()
        thread.join(timeout=2)


app = FastAPI(
    lifespan=lifespan,
    dependencies=[Depends(access.authorize)],
    title="CodeDocAI",
    description="AI-powered software documentation platform",
    version="0.3.0",
)

# Allow the React frontend (Vite dev server) to communicate with the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        v.strip()
        for v in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if v.strip()
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DocumentationRequest(BaseModel):
    repo_path: str = Field(
        max_length=256
    )  # Existing client field, now strictly a public GitHub URL.
    max_items: int = 3
    file_type: str = Field(default="all", max_length=16)
    consent: bool = False
    include_existing: bool = True
    target_file: str = Field(default="", max_length=1024)
    target_line: int = Field(default=0, ge=0)
    target_name: str = Field(default="", max_length=512)
    regenerate: bool = False


class RepositoryRequest(BaseModel):
    repo_path: str = Field(max_length=256)
    file_type: str = Field(default="all", max_length=16)


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        if not app.state.worker.is_alive():
            raise RuntimeError("Worker stopped")
        with transaction() as q:
            q("SELECT id FROM jobs LIMIT 0")
    except Exception:
        raise HTTPException(503, "Worker or database unavailable.") from None
    return {"status": "ready"}


@app.get("/")
def home():
    return {
        "message": "Welcome to CodeDocAI Cloud",
        "status": "running",
        "local": access.local(),
        "provider": "Gemini",
        "model": configured_model(),
        "llm_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


def validate_request(request):
    parse_repository_url(request.repo_path)
    if request.file_type not in {"all", "application", "tests"}:
        raise ValueError("Invalid file type.")


def submit(kind, request, queued=False):
    try:
        validate_request(request)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    if kind == "generate":
        if any(
            (
                request.target_file,
                request.target_line,
                request.target_name,
                request.regenerate,
            )
        ) and not (
            request.target_file
            and request.target_name
            and request.target_line
            and request.max_items == 1
        ):
            raise HTTPException(400, "Select one function by file, name and line.")
        if not request.consent:
            raise HTTPException(
                400, "Confirm you may send public source code to Gemini."
            )
        if not 1 <= request.max_items <= 10:
            raise HTTPException(400, "max_items must be between 1 and 10.")
        if not os.getenv("GEMINI_API_KEY", "").strip():
            raise HTTPException(
                503, "Gemini is not configured. Set GEMINI_API_KEY on the backend."
            )
    key = jobs.reserve(kind, request, queued)
    return {"id": key} if queued else run(key, kind, request.model_dump())


def run(key, kind, payload):
    try:
        jobs.phase(key, "Downloading public snapshot")
        with public_repository(payload["repo_path"]) as (root, label):
            jobs.phase(key, "Analyzing source syntax")
            if kind == "analyze":
                result = analyze_repository(root, file_type=payload["file_type"])
                result["repository"] = label
            else:
                usage = {
                    "calls": 0,
                    "tokens": 0,
                    "latency_ms": 0,
                    "model": configured_model(),
                }
                metrics.set(usage)
                result = orchestrate_repository_docs(
                    root,
                    repository_label=label,
                    model=configured_model(),
                    max_items=payload["max_items"],
                    file_type=payload["file_type"],
                    include_existing=payload["include_existing"],
                    target=(
                        payload["target_file"],
                        payload["target_line"],
                        payload["target_name"],
                    )
                    if payload.get("target_file")
                    else None,
                    regenerate=payload.get("regenerate", False),
                    progress=lambda message: jobs.phase(key, message),
                )
                result["usage"] = usage
        jobs.finish(key, result)
        return result
    except Exception as exc:  # noqa: BLE001 - persist failures without exposing internal details
        status = 500
        message = "Could not process repository."
        if isinstance(exc, LLMError):
            message = str(exc)
            status = 429 if "quota" in message.lower() else 503
        elif isinstance(exc, ValueError):
            message = str(exc)
            status = 400
        failure = {"detail": message, "status": status}
        if kind == "generate" and "usage" in locals():
            failure["usage"] = usage
        jobs.finish(key, failure, "failed")
        raise HTTPException(status, message) from None


@app.post("/api/repository/analyze")
def analyze(request: RepositoryRequest):
    return submit("analyze", request)


@app.post("/api/documentation/generate")
def generate_documentation(request: DocumentationRequest):
    return submit("generate", request)


@app.post("/api/jobs/analyze", status_code=202)
def enqueue_analysis(request: RepositoryRequest):
    return submit("analyze", request, True)


@app.post("/api/jobs/generate", status_code=202)
def enqueue_generation(request: DocumentationRequest):
    return submit("generate", request, True)


@app.get("/api/workspace")
def workspace():
    return jobs.workspace()


@app.get("/api/jobs")
def list_jobs():
    return jobs.history()


@app.get("/api/jobs/{key}")
def job(key: str):
    return jobs.history(key)


@app.get("/api/documentation/history")
def documentation_history(repository: str | None = None, status: str | None = None):
    records = get_documentation_history(repository, status)

    for record in records:
        record["evaluation"] = json.loads(record.get("evaluation") or "{}")
        record["validation_result"] = json.loads(record["validation_result"] or "{}")

        record["verification_result"] = json.loads(
            record["verification_result"] or "{}"
        )

    return {"total_records": len(records), "documentation": records}


@app.get("/api/documentation/summary")
def documentation_summary(repository: str | None = None):

    summary = get_documentation_summary(repository)

    return {"repository": repository or "all", "summary": summary}
