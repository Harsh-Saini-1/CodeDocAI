# Private deployment runbook

## Release gates

No service is provisioned by this repository. Keep billing disabled. Get approval before creating public endpoints or publishing a repository. Keep the pilot private until two real users have verified account isolation and email confirmation is enabled. Set ingress limits, account signup restrictions, resource limits, a retention policy and backups before wider access.

## 1. Configure PostgreSQL

### Automated setup for a fresh Supabase schema

Confirm the existing project is free. In Connect, copy the Session pooler URI on port 5432. Fill in the URL-encoded database password and save as SUPABASE_SETUP_URL in the ignored backend/.env only. Keep DATABASE_URL unchanged. Run from backend in the installed virtual environment after draining jobs.

~~~sh
python setup_supabase.py --activate
~~~

The script matches the project reference, verifies TLS, creates the restricted owner and private schema, migrates and checks forced RLS. Existing roles or schemas block fresh setup. If migration fails after provisioning, preserve SUPABASE_PENDING_URL and retry after fixing the issue. Activation saves a prior loopback connection as PREVIOUS_DATABASE_URL for rollback and removes the setup and pending URLs. Restart the API and check /health/ready. Local history stays in the old database. Never deploy the entire local environment file.

If DATABASE_URL already contains the same projectÃ¢â‚¬â„¢s direct postgres administrator URI, set SUPABASE_POOLER_HOST to the session pooler hostname alone instead of adding SUPABASE_SETUP_URL. Run setup before starting the API. Activation replaces the administrator URI with the restricted login.

Setup also accepts an existing project administrator session pooler URI in DATABASE_URL. Run setup with --activate before starting the server. The restricted URI replaces this credential. Supabase TLS verifies the hostname and uses the [Supabase root certificate](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt) bundled under app/database. Review the CA when rotating certificates.

For a live session check, temporarily set TEST_AUTH_EMAIL and TEST_AUTH_PASSWORD for a dedicated account in backend/.env. With the API on localhost port 8000 run python smoke_auth.py from backend. It tests password login, workspace access, logout and refresh rejection. Remove both credentials afterward. Missing credentials allow only the provider and unauthorized checks.

### Manual alternative

Use a dedicated database or the existing Supabase PostgreSQL project if it fits the free allowance. The app needs a dedicated login without superuser or BYPASSRLS. Never use the administrative postgres login as the runtime role. Use the database console as an administrator to prepare a new role and private schema if they do not exist. Set the password privately via the database administration interface or psql's interactive password prompt.

~~~sql
CREATE ROLE codedocai_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE SCHEMA codedocai AUTHORIZATION codedocai_app;
REVOKE ALL ON SCHEMA codedocai FROM PUBLIC;
~~~

On existing installations use the current restricted schema owner. Keep codedocai out of exposed data API schemas and avoid granting browser roles access. The server must own its tables to migrate and enforce policies. Use an encrypted PostgreSQL URI with certificate validation for a remote database. Prefer a direct or session-mode connection and confirm the provider's correct username for a custom role.

**Migration:** Stop the old process after draining jobs. Back up the schema and verify the restore procedure on a disposable database. Startup serializes migration with a PostgreSQL advisory lock, creates missing tables and indexes, and adds missing owner, language, model and evaluation columns. Pre-migration reviews default to Python. It enables and forces RLS for documentation, reviews and jobs. Owner IDs are set transaction-locally from Supabase's verified user UUID. A server-only queue context can discover queued and running jobs across owners, then sets the job owner before updating. Never expose arbitrary SQL or database credentials to clients. This protects against missing query filters, not a compromised backend role. SQLite data stays separate.

**Rollback:** A failed PostgreSQL migration rolls back within its transaction. For a release rollback after commit, stop traffic, restore the previous backup into a separate database, verify ownership and run the matching API version against it. Do not disable RLS on a live database. Preserve subsequent jobs separately for reconciliation.

## 2. Configure private runtime settings

| Backend setting | Value |
| --- | --- |
| APP_MODE | cloud |
| DATABASE_URL | Dedicated PostgreSQL connection string |
| SUPABASE_URL | HTTPS project origin |
| SUPABASE_PUBLISHABLE_KEY | Project publishable key |
| CORS_ORIGINS | Comma-separated exact frontend origins, no trailing slash |
| GEMINI_API_KEY | Server secret. Omit for static-only scans |
| GEMINI_MODEL | Available model, tested with gemini-3.1-flash-lite |
| GEMINI_TIMEOUT_SECONDS | Default 60, bounded to 10ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ150 |
| PORT | Container listener, default 8000 |

Frontend build variables are VITE_API_BASE_URL, VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY. Only use an sb_publishable_ key. Never use a service role, database password or Gemini secret. Rebuild after changing the frontend values. Use the same Supabase project on both sides. Set the Supabase Site URL and allowed confirmation redirects to the exact app URL, including http://127.0.0.1:5173/ for local tests. Email autoconfirm is for controlled testing only. The browser must never decide whether a bearer token is valid.

## 3. Build without publishing

~~~powershell
docker build -t codedocai-api:pilot ./backend
docker build --build-arg VITE_API_BASE_URL --build-arg VITE_SUPABASE_URL --build-arg VITE_SUPABASE_PUBLISHABLE_KEY -t codedocai-web:pilot ./frontend
~~~

Run `bash verify-containers.sh` from the repository root after building both pilot tags. This uses disposable PostgreSQL 17 and an internal network without published ports. On the development PC use `wsl -d CodeDocAI-Docker -u root -- bash -lc "systemctl start docker && bash verify-containers.sh"`. Use synthetic public settings for verification and rebuild with actual public settings before staging.

Supply the three public build variables in your shell. Inject backend secrets at runtime, never during image builds. Use Linux containers, one API replica, one worker and no overlapping active versions. The frontend serves port 80 with SPA fallback. The API reads PORT. For container development use a container-reachable database hostname, never assume container loopback reaches the host. The manual GitHub Actions workflow builds both images and runs tests without a push step. Only run within approved free CI allowances.

## 4. Hosting candidate after approval

The [Render blueprint](deploy/render.yaml) proposes one free Docker API and one static site. Applying it creates public endpoints even with automatic deployments off. Do not apply it until public launch is approved. Confirm the workspace has no paid add-ons or billable overages and enough [free capacity](https://render.com/docs/free). Stop if the provider requires payment.

1. In Supabase Authentication, enable email confirmation, review redirect URLs and test deliverability to authorized addresses. Remove disposable QA users from Authentication → Users once testing is complete. Keep privileged credentials out of the web client.
2. Select the blueprint path deploy/render.yaml and review both proposed hostnames. Configure CORS_ORIGINS as the exact HTTPS frontend origin without a trailing slash. Set VITE_API_BASE_URL to the exact HTTPS backend origin. Recheck actual assigned URLs before sending traffic.
3. Supply the restricted PostgreSQL session pooler URI and server-only Gemini key to the API. Use the same Supabase URL and publishable key in both services. Never copy a local environment file into a build. PUBLIC_RELEASE=1 makes API startup fail if email confirmation is off or the configured web origins fail validation.
4. Verify /health/ready, signup redirect, login, logout, account isolation and direct links. Drain the single worker before each manual update. On failure suspend the services and restore the previous working configuration.


- Use an existing free Supabase project for identity and private PostgreSQL if storage and connection limits permit.
- A [Render free web service](https://render.com/docs/free) can use the backend directory and Dockerfile. Set the health probe to /health/ready. Free instances can sleep and have ephemeral storage. Keep persistent data in PostgreSQL. Cold starts and interrupted jobs make this a pilot configuration.
- Use a [static site](https://render.com/docs/static-sites) with frontend as root, npm ci && npm run build as build command, dist as output and a rewrite from /* to /index.html. Confirm the plan is free before proceeding. Never add payment details or accept an upgrade.
- Configure an exact HTTPS CORS origin and Supabase redirects once domains are known. Add deployment-level access restrictions before public routing. Verify the provider can avoid overlapping workers or drain all jobs before rollout.

## 5. Acceptance checks

1. GET /health/live and /health/ready return 200. Readiness checks worker liveness and database access. GET /api/workspace without a token returns 401. The root health summary reports configuration, not provider availability.
2. Confirm email signup, sign-in and sign-out with two authorized accounts. Run a scan as A. As B verify the job is absent from history and GET /api/jobs/{id} returns 404.
3. Run a public static scan, generate one synthetic or authorized function, review the patch and repeat to confirm zero additional provider calls. Confirm that quota errors do not trigger automatic retries.
4. Check navigation, direct SPA deep links, mobile layout and worker restart recovery. Review database usage regularly. Job results include selected source and generated text. There is no automated deletion policy yet.
