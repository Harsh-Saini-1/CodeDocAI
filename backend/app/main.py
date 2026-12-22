from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
import os
from app.services.llm_client import configured_model, LLMError
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json

from app.analyzer.parser import analyze_repository
from app.analyzer.github_repository import public_repository, parse_repository_url

from app.services.orchestrator import orchestrate_repository_docs

from app.database.database import (
    initialize_database,
    get_documentation_history,
    get_documentation_summary
)


@asynccontextmanager
async def lifespan(app):
    initialize_database()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="CodeDocAI",
    description="AI-powered software documentation platform",
    version="0.2.0"
)

# Allow the React frontend (Vite dev server) to communicate with the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[v.strip() for v in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if v.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DocumentationRequest(BaseModel):
    repo_path: str  # Existing client field, now strictly a public GitHub URL.
    max_items: int = 3
    file_type: str = "all"
    consent: bool = False
    include_existing: bool = True


class RepositoryRequest(BaseModel):
    repo_path: str
    file_type: str = "all"


@app.get("/")
def home():
    return {
        "message": "Welcome to CodeDocAI Cloud",
        "status": "running",
        "provider": "Gemini",
        "model": configured_model(),
        "llm_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


def validate_request(request):
    parse_repository_url(request.repo_path)
    if request.file_type not in {"all", "application", "tests"}:
        raise ValueError("Invalid file type.")


@app.post("/api/repository/analyze")
def analyze(request: RepositoryRequest):
    try:
        validate_request(request)
        with public_repository(request.repo_path) as (root, label):
            result = analyze_repository(root, file_type=request.file_type)
            result["repository"] = label
            return result
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    except OSError:
        raise HTTPException(status_code=400, detail="Unable to process repository.") from None


@app.post("/api/documentation/generate")
def generate_documentation(request: DocumentationRequest):
    if not request.consent:
        raise HTTPException(status_code=400, detail="Confirm you may send public source code to Gemini.")
    if not 1 <= request.max_items <= 10:
        raise HTTPException(status_code=400, detail="max_items must be between 1 and 10.")
    try:
        validate_request(request)
        if not os.getenv("GEMINI_API_KEY", "").strip():
            raise LLMError("Gemini is not configured. Set GEMINI_API_KEY on the backend.")
        with public_repository(request.repo_path) as (root, label):
            return orchestrate_repository_docs(
                repo_path=root, repository_label=label,
                model=configured_model(), max_items=request.max_items,
                file_type=request.file_type, include_existing=request.include_existing,
            )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    except ConnectionError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None
    except OSError:
        raise HTTPException(status_code=400, detail="Unable to process repository.") from None


@app.get("/api/documentation/history")
def documentation_history(
    repository: str = None,
    status: str = None
):
    records = get_documentation_history()

    for record in records:
        record["validation_result"] = json.loads(
            record["validation_result"] or "{}"
        )

        record["verification_result"] = json.loads(
            record["verification_result"] or "{}"
        )

    if repository:
        records = [
            record for record in records
            if record["repository"] == repository
        ]

    if status:
        records = [
            record for record in records
            if record["final_status"] == status
        ]

    return {
        "total_records": len(records),
        "documentation": records
    }


@app.get("/api/documentation/summary")
def documentation_summary(repository: str = None):

    summary = get_documentation_summary(repository)

    return {
        "repository": repository or "all",
        "summary": summary
    }
