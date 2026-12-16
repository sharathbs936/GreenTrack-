# GreenTrack — Grow Green. Restore Nature. Track Every Tree.

GreenTrack is an afforestation management web app for registering restoration land, generating a transparent starter plantation layout, logging sapling survival and maintenance, and coordinating projects and volunteers.

## Current implementation

- React 18 + Vite + Tailwind CSS, React Router, Axios, Lucide icons and Recharts.
- FastAPI + SQLAlchemy + Pydantic with SQLite by default and PostgreSQL support through `DATABASE_URL`.
- Argon2 password hashing, JWT bearer authentication, user-owned data and server-side admin role checks.
- Land registry, heuristic plantation plans, survival monitoring and low-survival notifications, maintenance tasks, observation journal, projects/events, volunteer intake, dashboard and CSV survival export.
- English/Kannada language toggle (core navigation/dashboard translations). Original user-entered content is preserved.
- Local image uploads for JPEG/PNG/WebP (5 MB maximum). Optional Plant.id screening can suggest likely species and possible health issues when configured; results are estimates, not diagnoses.

This repository began as a README-only project. The delivered scope is a working foundation and core workflow, not every item in the requested enterprise specification. See **Known gaps** below.

## Requirements

- Python 3.10+ (3.12 recommended)
- Node.js 20+
- PostgreSQL is optional for local demo; SQLite is the default.

## Local development

1. Copy `.env.example` to `.env` and set a unique `JWT_SECRET` (at least 32 characters). Set a strong `ADMIN_PASSWORD` (at least 12 characters) and set `ADMIN_EMAIL` to the exact authorized administrator email. Startup creates or securely configures the matching administrator account. Set `ADMIN_PASSWORD_RESET=true` only for an intentional one-time password replacement, then remove it or set it to `false`. Keep `.env` private; it is gitignored.
2. Install backend requirements: `python -m pip install -r backend/requirements.txt`.
3. Install frontend packages: `cd frontend && npm install`.
4. Start the API from the repository root: `cd backend && set -a && source ../.env && set +a && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`.
5. In another terminal, start Vite: `cd frontend && npm run dev -- --host 0.0.0.0`.
6. Open port 5173. The API listens on port 8000; interactive API documentation is at `/docs` on that forwarded port.

The frontend defaults to the same-origin `/api` URL; Vite proxies `/api` and `/uploads` to the backend at `VITE_API_PROXY_TARGET` (default `http://127.0.0.1:8000` inside the Codespace). This avoids browser-side localhost URLs and separate CORS configuration during development. For a separately hosted API, set `VITE_API_URL` to its externally reachable URL ending in `/api`, set backend `CORS_ORIGINS` to the frontend origin, and restart Vite. Vite binds to `0.0.0.0` and devcontainer forwards ports 5173 and 8000; port 5173 is the frontend and port 8000 exposes API docs/health.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy URL; SQLite or PostgreSQL | `sqlite:///./greentrack.db` |
| `JWT_SECRET` | Signing key; must be at least 32 characters | No usable default; configure it |
| `JWT_EXPIRE_MINUTES` | JWT lifetime | `60` |
| `CORS_ORIGINS` | Comma-separated allowed browser origins | `http://localhost:5173` |
| `ADMIN_EMAIL` | Email for first administrator | unset |
| `ADMIN_PASSWORD` | First administrator password (12+ characters); prefer Codespaces Secrets | unset |
| `ADMIN_PASSWORD_RESET` | Set to `true` once to replace an existing administrator password, then remove or set to `false` | `false` |
| `UPLOAD_DIR` | Local image storage directory | `uploads` |
| `VITE_API_URL` | Frontend API base URL, including `/api` | `/api` (same-origin proxy) |
| `VITE_API_PROXY_TARGET` | Internal API service address used by the Vite dev proxy | `http://127.0.0.1:8000` |
| `CLOUDINARY_URL` | Reserved optional cloud media configuration | unset |
| `PLANT_IDENTIFICATION_API_URL` | Plant.id v3 health-assessment endpoint | `https://api.plant.id/v3/health_assessment` |
| `PLANT_IDENTIFICATION_API_KEY` | API key for optional Plant.id screening | unset (screening disabled) |

Never commit credentials, tokens, or real `.env` files.

## PostgreSQL

Create a database and role using your platform's secure provisioning process, then set `DATABASE_URL` to a SQLAlchemy URL such as `postgresql+psycopg://<user>:<password>@<host>:5432/<database>`. Install `backend/requirements.txt` (includes psycopg). Tables are currently created from SQLAlchemy metadata at application startup. For production schema evolution, configure a migration workflow (Alembic is not yet included), take backups, and do not rely on `create_all` as a migration strategy.

## Tests and build

From the repository root:

- Backend: `cd backend && python -m pytest -q`
- Frontend production build: `cd frontend && npm run build`
- API health check: `GET /api/health`

## Deploy from GitHub with Render

The root `render.yaml` defines the frontend, API, and PostgreSQL database. To create the services, sign in at [Render](https://dashboard.render.com/), choose **New → Blueprint**, connect this GitHub repository, and apply the Blueprint. The deployed site is at `https://greentrack-web-evk9.onrender.com`; its API health check is `https://greentrack-api-anqq.onrender.com/api/health`. Because this Blueprint was connected as a public repository URL, use **Manual sync** in Render after pushing Blueprint changes; connect Render's GitHub App to the repository to enable automatic deploys.

The Blueprint uses free services for a no-cost demo. Render's free API service can sleep when idle, its local filesystem is temporary (uploaded photos are lost on restarts/redeploys), and its free PostgreSQL database expires after 30 days. Upgrade the database and API service and configure durable image storage before keeping real user data. Set `ADMIN_EMAIL` and a strong `ADMIN_PASSWORD` in the API service's Render environment if you need the administrator account; never put the password in this repository. Add `PLANT_IDENTIFICATION_API_KEY` there only if you want to enable optional image screening.

## Security and external services

- Public registration always creates a `user`; the admin role is only granted by the one-time bootstrap environment configuration. Admin routes verify role on the backend.
- Password hashes are Argon2 and excluded from API output. Ownership is checked for user land, plans, monitoring and maintenance.
- Login attempts (success and failure) are stored with email, role and timestamp for admin review; passwords and tokens are never recorded. The admin login-history screen is server-role-protected.
- Uploads are restricted by MIME type and size, stored locally. Configure private cloud object storage before production; current upload storage is not a managed cloud integration.
- The planner is a transparent estimate, not ecological advice. Local species, spacing, layout and water needs require verification by forestry/agriculture experts.
- Tree Analyzer saves observations even when no provider is configured or a provider request fails. With a Plant.id key, possible condition alerts are sent to the user and admin; all provider findings require human verification and must not be treated as a confirmed diagnosis.

## Known gaps / next steps

- The full brief's advanced admin filtering, PDF reports, complete Kannada coverage, profile editing, password reset/email workflow, notification lifecycle/scheduling, event editing/deletion/registrations screen, cloud image service, migration scripts and production deployment automation are not implemented yet.
- Admin reports and records expose useful initial datasets, but not every requested searchable/filterable view or data export.
- Analytics aggregate submitted survival observations; choose a reporting policy for repeated/cumulative monitoring before using totals for formal reporting.
- Add rate limiting, email verification, refresh/revocation strategy, secure upload scanning, HTTPS/reverse proxy and production-secret management before public deployment.