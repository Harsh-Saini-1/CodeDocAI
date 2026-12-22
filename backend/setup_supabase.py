"""One-time provisioning for an existing Supabase project. Never log connection strings."""

import argparse
import os
from pathlib import Path
import re
import secrets
from urllib.parse import urlsplit, unquote, quote

import psycopg
from psycopg import sql
from dotenv import dotenv_values, set_key, unset_key

from app.database import database as db

ENV = Path(__file__).with_name(".env")
ROLE = "codedocai_app"


def project_connection(config):
    project = urlsplit(config["SUPABASE_URL"])
    if project.scheme != "https" or not re.fullmatch(
        r"[a-z0-9]+\.supabase\.co", project.hostname or ""
    ):
        raise ValueError("Use the project's HTTPS Supabase URL.")
    ref = project.hostname.split(".")[0]
    setup = config.get("SUPABASE_SETUP_URL")
    if not setup and (urlsplit(config.get("DATABASE_URL", "")).hostname or "").endswith(".pooler.supabase.com"):
        setup = config["DATABASE_URL"]
    if not setup:
        direct = urlsplit(config.get("DATABASE_URL", ""))
        host = config.get("SUPABASE_POOLER_HOST", "")
        if (
            direct.scheme not in {"postgres", "postgresql"}
            or direct.hostname != f"db.{ref}.supabase.co"
            or direct.username != "postgres"
            or direct.port != 5432
            or direct.path != "/postgres"
            or not direct.password
            or direct.fragment
            or not re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", host)
        ):
            raise ValueError("Check direct project URI and session pooler hostname.")
        password = quote(unquote(direct.password), safe="")
        setup = f"postgresql://postgres.{ref}:{password}@{host}:5432/postgres"
    dest = urlsplit(setup)
    if (
        dest.scheme not in {"postgres", "postgresql"}
        or dest.port != 5432
        or not re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", dest.hostname or "")
        or dest.username != "postgres." + ref
        or dest.path != "/postgres"
        or not dest.password
        or dest.fragment
        or "[" in dest.password
    ):
        raise ValueError(
            "Expected the same project's session pooler URI with encoded password."
        )
    return dict(
        host=dest.hostname,
        port=5432,
        user=dest.username,
        password=unquote(dest.password),
        dbname="postgres",
        sslmode="verify-full",
        sslrootcert=db.SUPABASE_CA,
        connect_timeout=12,
    )


def provision(admin, password):
    # A fresh schema only. Do not take over existing objects or rotate passwords.
    if admin.execute("SELECT 1 FROM pg_namespace WHERE nspname='codedocai'").fetchone():
        raise RuntimeError("Schema already exists. Use its restricted owner instead.")
    if admin.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (ROLE,)).fetchone():
        raise RuntimeError("Role already exists. No role changes made.")
    admin.execute(
        sql.SQL(
            "CREATE ROLE codedocai_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD {}"
        ).format(sql.Literal(admin.pgconn.encrypt_password(password.encode(), ROLE.encode(), b"scram-sha-256").decode()))
    )
    admin.execute("GRANT codedocai_app TO CURRENT_USER")
    admin.execute("CREATE SCHEMA codedocai AUTHORIZATION codedocai_app")
    admin.execute("REVOKE ALL ON SCHEMA codedocai FROM PUBLIC")
    admin.execute("REVOKE codedocai_app FROM CURRENT_USER")


def verify(url):
    os.environ["DATABASE_URL"] = url
    db.initialize_database()
    with db.transaction() as q:
        flags = q("""SELECT count(*) AS n FROM pg_class
            WHERE relnamespace='codedocai'::regnamespace
            AND relname IN ('documentation','jobs','reviews')
            AND relrowsecurity AND relforcerowsecurity""").fetchone()
        if flags["n"] != 3:
            raise RuntimeError("Forced RLS check failed.")
        q("SELECT id FROM jobs LIMIT 0")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--activate",
        action="store_true",
        help="Use the new connection after verification.",
    )
    args = parser.parse_args()
    config = dotenv_values(ENV, interpolate=False)
    admin_config = project_connection(config)
    role_user = ROLE + "." + admin_config["user"].split(".", 1)[1]
    prefix = f"postgresql://{role_user}:"
    suffix = f"@{admin_config['host']}:5432/postgres?sslmode=verify-full"
    url = config.get("SUPABASE_PENDING_URL")
    if url:
        if not re.fullmatch(
            re.escape(prefix) + r"[0-9a-f]{64}" + re.escape(suffix), url
        ):
            raise ValueError("Unexpected pending URL.")
    else:
        password = secrets.token_hex(32)
        url = prefix + password + suffix
        with psycopg.connect(**admin_config) as admin:
            provision(admin, password)
            # Save before commit so a lost connection cannot strand the new role.
            set_key(ENV, "SUPABASE_PENDING_URL", url)
    verify(url)
    print("Dedicated role, schema and RLS verified.")
    if args.activate:
        previous = config.get("DATABASE_URL")
        if previous and previous != url and urlsplit(previous).hostname in {"localhost", "127.0.0.1", "::1"}:
            set_key(ENV, "PREVIOUS_DATABASE_URL", previous)
        set_key(ENV, "DATABASE_URL", url)
        unset_key(ENV, "SUPABASE_PENDING_URL")
        if "SUPABASE_SETUP_URL" in config:
            unset_key(ENV, "SUPABASE_SETUP_URL")
        print("Backend connection updated. Restart API. No local history copied.")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        raise SystemExit(
            f"Setup stopped ({type(exc).__name__}). Check credentials, project and role ownership. Connection details hidden."
        ) from None
