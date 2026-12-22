import json
import os
import sqlite3
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

SUPABASE_CA = str(Path(__file__).with_name("prod-ca-2021.crt").resolve())
DATABASE_PATH = Path(__file__).resolve().parent / "codedocai.db"
tenant = ContextVar("tenant", default="local")


def postgres():
    return bool(os.getenv("DATABASE_URL"))


def get_connection():
    if postgres():
        import psycopg
        from psycopg.rows import dict_row

        from psycopg.conninfo import conninfo_to_dict

        url = os.environ["DATABASE_URL"]
        options = conninfo_to_dict(url)
        tls = {}
        if options.get("host", "").endswith(".pooler.supabase.com"):
            tls["sslmode"] = "verify-full"
            tls["sslrootcert"] = options.get("sslrootcert") or SUPABASE_CA
        return psycopg.connect(
            url,
            **tls,
            row_factory=dict_row,
            connect_timeout=8,
            prepare_threshold=None,
        )
    db = sqlite3.connect(DATABASE_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    return db


@contextmanager
def transaction(lock=False, initialize=False, queue=False):
    db = get_connection()
    try:
        if postgres():
            if (
                initialize
                and not db.execute(
                    "SELECT 1 FROM pg_namespace WHERE nspname='codedocai'"
                ).fetchone()
            ):
                db.execute("CREATE SCHEMA IF NOT EXISTS codedocai")
            db.execute("SET LOCAL search_path TO codedocai")
            db.execute(
                "SELECT set_config('codedocai.owner', %s, true), set_config('codedocai.queue', %s, true)",
                (tenant.get() if not queue else "", "on" if queue else "off"),
            )
            if lock:
                db.execute("SELECT pg_advisory_xact_lock(815207)")
        elif lock:
            db.execute("BEGIN IMMEDIATE")

        def query(sql, args=()):
            return db.execute(sql.replace("?", "%s") if postgres() else sql, args)

        yield query
        db.commit()
    finally:
        db.close()


def enforce_ownership(q):
    role = q(
        "SELECT rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
    ).fetchone()
    if role["rolsuper"] or role["rolbypassrls"]:
        raise RuntimeError(
            "Use a dedicated non-superuser PostgreSQL role without BYPASSRLS."
        )
    for table in ("documentation", "reviews", "jobs"):
        q(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        q(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        q(f"DROP POLICY IF EXISTS own_rows ON {table}")
        q(f"""CREATE POLICY own_rows ON {table}
            USING (owner_id = nullif(current_setting('codedocai.owner',true),''))
            WITH CHECK (owner_id = nullif(current_setting('codedocai.owner',true),''))""")
    # Only backend workers request this context. Updates still require the owning tenant.
    q("DROP POLICY IF EXISTS discover_jobs ON jobs")
    q("""CREATE POLICY discover_jobs ON jobs FOR SELECT USING (
        current_setting('codedocai.queue',true)='on' AND state IN ('queued','running'))""")


def initialize_database():
    identity = "BIGSERIAL" if postgres() else "INTEGER"
    with transaction(lock=True, initialize=True) as q:
        q(f"""CREATE TABLE IF NOT EXISTS documentation (
            id {identity} PRIMARY KEY, repository TEXT NOT NULL,
            file_path TEXT NOT NULL, function_name TEXT NOT NULL,
            line_number INTEGER, docstring TEXT NOT NULL,
            validation_result TEXT, verification_result TEXT,
            revision_attempts INTEGER DEFAULT 0, final_status TEXT,
            quality_status TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        cols = [d[0] for d in q("SELECT * FROM documentation LIMIT 0").description]
        if "owner_id" not in cols:
            q(
                "ALTER TABLE documentation ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'local'"
            )
        q("CREATE INDEX IF NOT EXISTS doc_owner ON documentation(owner_id,id)")
        q("""CREATE TABLE IF NOT EXISTS reviews (
            owner_id TEXT, digest TEXT, result TEXT NOT NULL,
            PRIMARY KEY(owner_id,digest))""")
        q("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, created BIGINT NOT NULL,
            kind TEXT NOT NULL, units INTEGER NOT NULL, payload TEXT NOT NULL,
            state TEXT NOT NULL, result TEXT, phase TEXT)""")
        q("CREATE INDEX IF NOT EXISTS job_owner ON jobs(owner_id,created)")
        for name, definition in (
            ("language", "TEXT NOT NULL DEFAULT 'python'"),
            ("model", "TEXT"),
            ("evaluation", "TEXT"),
        ):
            if name not in cols:
                q(f"ALTER TABLE documentation ADD COLUMN {name} {definition}")
        if postgres():
            enforce_ownership(q)


def cached_review(digest):
    with transaction() as q:
        row = q(
            "SELECT result FROM reviews WHERE owner_id=? AND digest=?",
            (tenant.get(), digest),
        ).fetchone()
        return json.loads(row["result"]) if row else None


def store_review(digest, result):
    with transaction() as q:
        q(
            "INSERT INTO reviews VALUES (?,?,?) ON CONFLICT(owner_id,digest) DO UPDATE SET result=excluded.result",
            (tenant.get(), digest, json.dumps(result)),
        )


def save_documentation(
    repository,
    file_path,
    function_name,
    line_number,
    docstring,
    validation_result,
    verification_result,
    revision_attempts,
    final_status,
    quality_status,
    language="python",
    model=None,
    evaluation=None,
):
    """Save generated documentation and its review results."""

    with transaction() as q:
        return q(
            """INSERT INTO documentation (
            owner_id,repository,file_path,function_name,line_number,docstring,
            validation_result,verification_result,revision_attempts,final_status,quality_status,language,model,evaluation)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) RETURNING id""",
            (
                tenant.get(),
                repository,
                file_path,
                function_name,
                line_number,
                docstring,
                json.dumps(validation_result),
                json.dumps(verification_result),
                revision_attempts,
                final_status,
                quality_status,
                language,
                model,
                json.dumps(evaluation or {}),
            ),
        ).fetchone()["id"]


def get_documentation_history(repository=None, status=None):
    sql = "SELECT * FROM documentation WHERE owner_id=?"
    args = [tenant.get()]
    if repository:
        sql += " AND repository=?"
        args.append(repository)
    if status:
        sql += " AND final_status=?"
        args.append(status)
    with transaction() as q:
        return [dict(r) for r in q(sql + " ORDER BY id DESC LIMIT 250", args)]


def get_documentation_summary(repository=None):
    score = (
        "(verification_result::json->>'quality_score')::float"
        if postgres()
        else "json_extract(verification_result,'$.quality_score')"
    )
    sql = f"""SELECT COUNT(*) AS total_functions,
        COUNT(CASE WHEN final_status='approved' THEN 1 END) AS approved_functions,
        COUNT(CASE WHEN final_status='needs_revision' THEN 1 END) AS needs_revision,
        COALESCE(AVG({score}),0) AS average_quality_score
        FROM documentation WHERE owner_id=?"""
    args = [tenant.get()]
    if repository:
        sql += " AND repository=?"
        args.append(repository)
    with transaction() as q:
        return dict(q(sql, args).fetchone())
