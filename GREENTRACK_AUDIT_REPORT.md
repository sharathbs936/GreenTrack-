# GreenTrack Audit Report

Audit date: 2026-12-15

## Executive result

GreenTrack has a working core application for land registration, heuristic plantation planning, survival monitoring, maintenance, observations, projects, volunteers, personal reports, login auditing and administration. The audit is not a claim that every item in the original enterprise specification is production-complete.

## Verification performed

- Backend pytest suite: 8 baseline tests plus new cohort and expense coverage.
- Frontend production build: Vite build completes.
- Existing SQLite database was preserved; application migrations only add missing columns or create tables through SQLAlchemy metadata.
- Password values and JWT tokens are excluded from API models and login records.
- Public registration cannot create an administrator account.

## Security findings

PASS:
- Argon2 password hashing.
- JWT authentication and server-side role checks.
- User ownership checks for land and related operational records.
- Upload type and size restrictions.
- Secrets and local databases are excluded through `.gitignore`.
- Login and admin activity records do not contain passwords or tokens.

PARTIAL:
- Rate limiting, email verification and refresh/revocation are not implemented.
- Object storage is local; cloud upload is not configured.
- Production HTTPS, reverse proxy and secret management remain deployment tasks.

## Data findings

PASS:
- Core SQLAlchemy tables are created automatically.
- Existing SQLite records are preserved.
- Survival cohorts now track replacement saplings separately.
- Living, unhealthy and dead counts must equal the original planted total.

PARTIAL:
- Surveyed boundaries, formal soil/water laboratory records and expense budgets require additional domain models and workflows.
- Replacement of a migrated database requires a reviewed Alembic migration strategy for production.
