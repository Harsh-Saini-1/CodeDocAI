#!/usr/bin/env bash
# Run from the project root with Docker Engine. No published ports or real secrets.
set -euo pipefail
net="codedocai-check-$(date +%s)-$$"
db="$net-db"
web="$net-web"
api="$net-api"
docker network create --internal "$net" >/dev/null
cleanup() {
  for id in "${api_id:-}" "${web_id:-}" "${db_id:-}"; do
    if [[ -n "$id" ]]; then docker stop -t 5 "$id" >/dev/null || true; fi
  done
  docker network rm "$net" >/dev/null || true
}
trap cleanup EXIT
db_id=$(docker run --rm -d --network "$net" --name "$db" --tmpfs /var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=isolated-db-check postgres:17-alpine)
for i in {1..40}; do
  docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null && break
  sleep 1
done
docker run --rm -i --network "$net" -e PGHOST="$db" \
  -v "$PWD/backend/setup_supabase.py:/srv/setup_supabase.py:ro" codedocai-api:pilot python - <<'PY'
import os
import psycopg
from setup_supabase import provision, verify
with psycopg.connect(user="postgres", password="isolated-db-check", dbname="postgres") as db:
    db.execute("CREATE ROLE project_admin CREATEROLE")
    db.execute("GRANT CREATE ON DATABASE postgres TO project_admin")
    db.execute("SET ROLE project_admin")
    provision(db, "isolated-app-check")
url = "postgresql://codedocai_app:isolated-app-check@" + os.environ["PGHOST"] + "/postgres"
verify(url)
verify(url)
print("Restricted role, repeatable migrations and RLS OK")
PY
api_id=$(docker run --rm -d --network "$net" --name "$api" \
  -e DATABASE_URL="postgresql://codedocai_app:isolated-app-check@$db/postgres" \
  -e SUPABASE_URL=https://example.invalid -e SUPABASE_PUBLISHABLE_KEY=sb_publishable_check codedocai-api:pilot)
web_id=$(docker run --rm -d --network "$net" --name "$web" codedocai-web:pilot)
docker exec "$web" nginx -t
docker exec -i -e WEB="$web" "$api" python - <<'PY'
import httpx,os,time
for _ in range(35):
    try:
        if httpx.get("http://127.0.0.1:8000/health/ready").status_code == 200: break
    except httpx.HTTPError:
        pass
    time.sleep(1)
else: raise RuntimeError("API readiness failed")
for path, expected in [("/health/live",200),("/health/ready",200),("/api/workspace",401)]:
    assert httpx.get("http://127.0.0.1:8000"+path).status_code==expected, path
for path in ["/","/analytics","/issues","/generate","/history"]:
    response=httpx.get("http://"+os.environ["WEB"]+path)
    assert response.status_code==200 and 'id="root"' in response.text,path
print("API health, unauthorized request and SPA deep links OK")
PY
