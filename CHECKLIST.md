# Deployment checklist

Baseline e41a054. Local suite 37 passed, 2 PostgreSQL tests skipped without TEST_DATABASE_URL. Frontend lint and production build passed.

- [x] 1. Language adapters, mixed scans, static checks and regression tests
- [x] 2. Workspace, analysis and studio language support
- [x] 3. Structured generation, caching and usage accounting
- [x] 4. PostgreSQL RLS, migrations, Supabase checks
- [x] 5. Reproducible evaluation, measured results and human review queue
- [x] 6. Deployment assets, health checks and final tests
- [ ] Public release requires explicit approval


## Verified locally

- 69 tests passed with the disposable PostgreSQL database, including cross-tenant read, write, queue recovery and migration checks. Starlette reported one test-client deprecation warning.
- Frontend lint and production build passed. No configured Gemini key or database URL was found in the browser bundle.
- Native API liveness and readiness returned 200. Anonymous and invalid-session workspace requests returned 401. Supabase settings were reachable. Automatic confirmation is enabled for testing.
- Live public scans finished without parse errors on pypa/sampleproject (5 Python files), sindresorhus/is (5 TypeScript files), sindresorhus/slugify (3 JavaScript files) and junit-team/junit5-samples (60 Java files).
- Synthetic evaluation records are in backend/evaluation. Eight fresh outputs and eight cache replays completed. Human labels remain empty.

## Before public release

- [x] Built both images in WSL and tested private Docker networking, PostgreSQL 17 role creation, repeat migrations, forced RLS, health checks, protected workspace and SPA routing with synthetic settings.
- [x] Checked live Supabase email provider and local API rejection of anonymous and invalid sessions.
- [x] Connected the local API to hosted Supabase PostgreSQL over verified TLS. Checked forced RLS, cross-session persistence and isolation using temporary tenant IDs.
- [ ] Confirm a private staging environment under approved free limits. Test backup restoration.
- [ ] Re-enable verified email signup for public use. Verify sign-in, sign-out and isolation with two real users. Test the hosted SPA on mobile and desktop.
- [ ] Collect independent human semantic labels and review missed cases.
- [ ] Confirm retention, ingress and spending controls. Obtain approval before public routing.
