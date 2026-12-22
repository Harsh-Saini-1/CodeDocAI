import ast
import os
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app import access, jobs, main
from app.analyzer.parser import analyze_repository
from app.database import database as db
from app.services import orchestrator as agents
from app.services.patch import make_patch

URL = "https://github.com/a/demo"


@pytest.mark.parametrize(
    "doc,expected",
    [
        ("", "missing"),
        ("Do work.", None),
        ("Do work.\n\nArgs:\n    x: Input.", None),
        ("Do work.\n\nArgs:\n    old: Input.", "stale"),
        ("Do work.\n\nArgs:\n    x: Input.\n    y: Invalid.", "stale"),
    ],
)
def test_labels(tmp_path, doc, expected):
    (tmp_path / "example.py").write_text(
        f"async def work(x):\n    {doc!r}\n    return x"
    )
    assert analyze_repository(tmp_path)["functions"][0]["issue"] == expected


def test_patch(tmp_path):
    import subprocess

    for source in ("def f(): return 1", "def f():\n    'old'\n    return 1\n"):
        path = Path("fn.py")
        (tmp_path / path).write_bytes(source.encode())
        text = 'hello """\nprint(1)'
        diff = make_patch(path, source, ast.parse(source).body[0], text)
        subprocess.run(
            ["git", "apply", "-"], input=diff.encode(), cwd=tmp_path, check=True
        )
        tree = ast.parse((tmp_path / path).read_text())
        assert ast.get_docstring(tree.body[0]) == text
        assert len(tree.body[0].body) == 2


def exercise_storage(monkeypatch, tmp_path):
    (tmp_path / "f.py").write_text("def f(): return 1")
    monkeypatch.setattr(agents, "generate_docstring", lambda *args: "Return one.")
    monkeypatch.setattr(
        agents,
        "verify_documentation",
        lambda **kwargs: {"approved": True, "quality_score": 90},
    )
    token = db.tenant.set(str(uuid4()))

    def review(model="a"):
        return agents.orchestrate_repository_docs(tmp_path, model=model)["suggestions"][
            0
        ]["cached"]

    try:
        assert not review()
        assert review()
        assert not review("b")
        assert db.get_documentation_summary()["average_quality_score"] == 90
        request = main.DocumentationRequest(repo_path=URL, max_items=10)
        key = jobs.reserve("generate", request, True)
        jobs.finish(key, {"ok": True})
        assert jobs.history(key)["result"]["ok"]
        jobs.finish(jobs.reserve("generate", request, True), {})
        with pytest.raises(main.HTTPException) as limit:
            jobs.reserve("generate", request, True)
        assert limit.value.status_code == 429
        db.tenant.set(str(uuid4()))
        assert db.get_documentation_history() == [] and jobs.history() == []
        assert db.get_documentation_summary()["total_functions"] == 0
        with pytest.raises(main.HTTPException) as denied:
            jobs.history(key)
        assert denied.value.status_code == 404
        assert not review()
    finally:
        db.tenant.reset(token)


def test_storage(monkeypatch, tmp_path):
    exercise_storage(monkeypatch, tmp_path)


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires isolated PostgreSQL"
)
def test_postgres(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    db.initialize_database()
    db.initialize_database()
    exercise_storage(monkeypatch, tmp_path)


def test_auth(monkeypatch):
    with TestClient(main.app) as client:
        monkeypatch.setenv("SUPABASE_URL", "https://example.invalid")
        monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "test")

        async def lookup(self, url, headers):
            return (
                httpx.Response(200, json={"id": str(uuid4())})
                if headers["Authorization"] == "Bearer good"
                else httpx.Response(401)
            )

        monkeypatch.setattr(httpx.AsyncClient, "get", lookup)
        assert client.get("/api/jobs").status_code == 401
        assert (
            client.get("/api/jobs", headers={"Authorization": "Bearer bad"}).status_code
            == 401
        )
        assert (
            client.get("/api/jobs", headers={"Authorization": "Bearer good"}).json()
            == []
        )


def test_queue(tmp_path, monkeypatch):
    @contextmanager
    def repo(url):
        yield tmp_path, "a/demo"

    monkeypatch.setattr(main, "public_repository", repo)
    with TestClient(main.app) as client:
        key = client.post("/api/jobs/analyze", json={"repo_path": URL}).json()["id"]
        for _ in range(50):
            row = client.get("/api/jobs/" + key).json()
            if row["state"] == "complete":
                break
            time.sleep(0.05)
        assert row["result"]["repository"] == "a/demo"


def test_generation_pipeline(tmp_path, monkeypatch):
    import io
    import json

    from app.services import llm_client

    (tmp_path / "sample.py").write_text(
        "def double(x):\n    return x * 2\n\ndef other(): pass\n"
    )

    @contextmanager
    def repo(url):
        yield tmp_path, "a/demo"

    def fake(request, timeout):
        body = json.loads(request.data)
        assert "def other" not in str(body)
        output = '"""Double x.\\n\\nArgs:\\n    x: Number to double."""'
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        if "documentation" in body["generationConfig"]["responseSchema"]["properties"]:
            output = json.dumps(
                {"documentation": "Double x.\n\nArgs:\n    x: Number to double."}
            )
        else:
            output = json.dumps(
                {
                    "approved": True,
                    "quality_score": 92,
                    "issues": [],
                    "reason": "Matches.",
                }
            )
        return io.BytesIO(
            json.dumps(
                {
                    "usageMetadata": {"totalTokenCount": 50},
                    "candidates": [{"content": {"parts": [{"text": output}]}}],
                }
            ).encode()
        )

    monkeypatch.setattr(main, "public_repository", repo)
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(llm_client, "urlopen", fake)
    with TestClient(main.app) as client:
        for calls in [2, 0]:
            result = client.post(
                "/api/documentation/generate",
                json={"repo_path": URL, "max_items": 1, "consent": True},
            ).json()
            assert result["usage"]["calls"] == calls
            assert result["usage"]["tokens"] == calls * 50
            assert result["suggestions"][0]["patch"]
            assert result["suggestions"][0]["final_status"] == "approved"
        payload = {
            "repo_path": URL,
            "consent": True,
            "target_file": "sample.py",
            "target_line": 1,
            "target_name": "double",
            "max_items": 1,
            "regenerate": True,
        }
        fresh = client.post("/api/documentation/generate", json=payload)
        assert fresh.json()["usage"]["calls"] == 2
        suggestion = fresh.json()["suggestions"][0]
        assert (
            suggestion["source"].startswith("def double")
            and "other" not in suggestion["source"]
        )
        feed = client.get("/api/workspace").json()
        assert len(feed) == 3 and feed[0]["reviews"][0]["score"] == 92
        assert "source" not in feed[0]["reviews"][0]
        payload["target_name"] = "changed"
        assert (
            client.post("/api/documentation/generate", json=payload).status_code == 400
        )
        payload["max_items"] = 2
        assert (
            client.post("/api/documentation/generate", json=payload).status_code == 400
        )


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires isolated PostgreSQL"
)
def test_cloud_api(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    monkeypatch.setenv("APP_MODE", "cloud")
    monkeypatch.setenv("SUPABASE_URL", "https://example.invalid")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "test")
    users = {"Bearer a": str(uuid4()), "Bearer b": str(uuid4())}

    async def lookup(self, url, headers):
        return httpx.Response(200, json={"id": users[headers["Authorization"]]})

    monkeypatch.setattr(httpx.AsyncClient, "get", lookup)

    @contextmanager
    def repo(url):
        yield tmp_path, "a/demo"

    monkeypatch.setattr(main, "public_repository", repo)
    with TestClient(main.app) as client:
        a, b = ({"Authorization": k} for k in users)
        key = client.post(
            "/api/jobs/analyze", headers=a, json={"repo_path": URL}
        ).json()["id"]
        assert client.get("/api/jobs", headers=b).json() == []
        assert client.get("/api/workspace", headers=b).json() == []
        assert client.get("/api/workspace", headers=a).json()[0]["id"] == key
        assert client.get("/api/jobs/" + key, headers=b).status_code == 404
        for _ in range(60):
            row = client.get("/api/jobs/" + key, headers=a).json()
            if row["state"] == "complete":
                break
            time.sleep(0.1)
        assert row["result"]["repository"] == "a/demo"


def test_incomplete_cloud_config(monkeypatch):
    monkeypatch.setenv("APP_MODE", "cloud")
    with pytest.raises(RuntimeError):
        access.check_config()


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires isolated PostgreSQL"
)
def test_forced_rls_and_worker_recovery(monkeypatch):
    import psycopg

    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    db.initialize_database()
    owner = str(uuid4())
    token = db.tenant.set(owner)
    try:
        key = jobs.reserve("analyze", main.RepositoryRequest(repo_path=URL), False)
        db.store_review("digest", ["private"])
        db.save_documentation(
            "a/b",
            "f.js",
            "f",
            1,
            "text",
            {},
            {},
            0,
            "approved",
            "high",
            "javascript",
            "test",
            {"ok": True},
        )
        with db.transaction() as q:
            assert (
                q("SELECT language FROM documentation").fetchone()["language"]
                == "javascript"
            )
        db.tenant.set(str(uuid4()))
        with db.transaction() as q:
            for table in ["jobs", "documentation", "reviews"]:
                assert q("SELECT * FROM " + table).fetchall() == []
            assert q("UPDATE jobs SET state='complete'").rowcount == 0
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with db.transaction() as q:
                q("INSERT INTO reviews VALUES(?,?,?)", (owner, "bad", "[]"))
        jobs.recover_interrupted()
        db.tenant.set(owner)
        assert jobs.history(key)["state"] == "failed"
    finally:
        db.tenant.reset(token)


def test_health_without_login(monkeypatch):
    with TestClient(main.app) as client:
        monkeypatch.setenv("SUPABASE_URL", "https://example.invalid")
        assert client.get("/health/live").json() == {"status": "ok"}
        assert client.get("/health/ready").json() == {"status": "ready"}
        assert client.get("/api/workspace").status_code == 401
