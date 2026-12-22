import json
import logging
import threading
import time
import uuid

from fastapi import HTTPException

from app.database.database import tenant, transaction, postgres


_queued = threading.Event()


def reserve(kind, request, queued):
    units = request.max_items if kind == "generate" else 0
    now = int(time.time())
    key = uuid.uuid4().hex
    owner = tenant.get()
    with transaction(lock=True) as q:
        row = q(
            """SELECT COUNT(*) AS total, SUM(units) AS used,
            COUNT(CASE WHEN created>=? THEN 1 END) AS recent,
            COUNT(CASE WHEN state IN ('queued','running') THEN 1 END) AS active
            FROM jobs WHERE owner_id=? AND created>=?""",
            (now - 60, owner, now - 86400),
        ).fetchone()
        if (
            row["recent"] >= 5
            or row["active"] >= 2
            or row["total"] >= 50
            or (row["used"] or 0) + units > 20
        ):
            raise HTTPException(
                429,
                "Scan limit reached. Allow two active jobs, five starts per minute, 50 scans and 20 requested AI functions per 24 hours.",
            )
        q(
            "INSERT INTO jobs(id,owner_id,created,kind,units,payload,state) VALUES(?,?,?,?,?,?,?)",
            (
                key,
                owner,
                now,
                kind,
                units,
                request.model_dump_json(),
                "queued" if queued else "running",
            ),
        )
    if queued:
        _queued.set()
    return key


def phase(key, value):
    with transaction() as q:
        q(
            "UPDATE jobs SET phase=? WHERE id=? AND owner_id=?",
            (value, key, tenant.get()),
        )


def finish(key, result, state="complete"):
    with transaction() as q:
        q(
            "UPDATE jobs SET state=?,result=?,phase=NULL WHERE id=? AND owner_id=?",
            (state, json.dumps(result), key, tenant.get()),
        )


def history(key=None):
    with transaction() as q:
        if key:
            row = q(
                "SELECT id,state,phase,result FROM jobs WHERE id=? AND owner_id=?",
                (key, tenant.get()),
            ).fetchone()
            if not row:
                raise HTTPException(404, "Unknown job.")
            return dict(row, result=json.loads(row["result"] or "null"))
        rows = q(
            "SELECT id,state,created,kind,payload FROM jobs WHERE owner_id=? ORDER BY created DESC LIMIT 12",
            (tenant.get(),),
        )
        return [
            {
                "id": r["id"],
                "state": r["state"],
                "created": r["created"],
                "kind": r["kind"],
                "repo": json.loads(r["payload"])["repo_path"],
            }
            for r in rows
        ]


def select_owner(q, owner):
    if postgres():
        q("SELECT set_config('codedocai.owner', ?, true)", (owner,))


def recover_interrupted():
    with transaction(lock=True, queue=True) as q:
        rows = q("SELECT id,owner_id FROM jobs WHERE state='running'").fetchall()
        for row in rows:
            select_owner(q, row["owner_id"])
            q(
                "UPDATE jobs SET state='failed',result=? WHERE id=? AND owner_id=? AND state='running'",
                (
                    json.dumps({"detail": "Interrupted by restart"}),
                    row["id"],
                    row["owner_id"],
                ),
            )


def worker(stop, run):
    while not stop.is_set():
        try:
            with transaction(lock=True, queue=True) as q:
                row = q(
                    "SELECT * FROM jobs WHERE state='queued' ORDER BY created LIMIT 1"
                ).fetchone()
                if row:
                    select_owner(q, row["owner_id"])
                    q(
                        "UPDATE jobs SET state='running' WHERE id=? AND owner_id=?",
                        (row["id"], row["owner_id"]),
                    )
            if not row:
                _queued.wait(60)
                _queued.clear()
                continue
            token = tenant.set(row["owner_id"])
            try:
                run(row["id"], row["kind"], json.loads(row["payload"]))
            except HTTPException:
                pass
            finally:
                tenant.reset(token)
        except Exception:
            logging.getLogger(__name__).exception("Queue worker failed")
            stop.wait(3)


def workspace():
    """Compact activity feed. Source and generated text stay on the detail route."""
    items = []
    seen = set()
    budget = 1000
    with transaction() as q:
        rows = q(
            """SELECT id,kind,state,phase,created,payload,result FROM jobs
            WHERE owner_id=? ORDER BY created DESC,id DESC LIMIT 60""",
            (tenant.get(),),
        )
        for row in rows:
            config = json.loads(row["payload"])
            data = json.loads(row["result"] or "{}")
            repo = data.get("repository") or config["repo_path"].strip().rstrip(
                "/"
            ).split("github.com/")[-1].removesuffix(".git")
            item = {k: row[k] for k in ("id", "kind", "state", "phase", "created")}
            item.update(
                repo=repo,
                scope=config.get("file_type", "all"),
                error=data.get("detail"),
                summary=data.get("summary"),
                errors=len(data.get("errors", [])),
            )
            if item["summary"] and repo.lower() not in seen:
                seen.add(repo.lower())
                issues = []
                for fn in data.get("functions", []):
                    if not budget:
                        break
                    if fn.get("issue"):
                        issues.append(
                            {
                                k: fn.get(k)
                                for k in (
                                    "file",
                                    "name",
                                    "line",
                                    "issue",
                                    "warnings",
                                    "language",
                                    "supported",
                                )
                            }
                        )
                        budget -= 1
                item["issues"] = issues
            item["reviews"] = [
                dict(
                    file=s["file"],
                    language=s.get("language", "python"),
                    name=s["function"],
                    line=s["line"],
                    issue=s["issue_type"],
                    score=s["verification"].get("quality_score"),
                    approved=s["final_status"] == "approved",
                    valid=s["validation"]["is_valid"],
                    verified=s["verification"]["approved"],
                    revisions=s["revision_attempts"],
                    index=i,
                )
                for i, s in enumerate(data.get("suggestions", []))
            ]
            items.append(item)
    return items
