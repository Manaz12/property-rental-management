# Project Submission — Property Rental Management System (PropPulse)

## Live Links
- **GitHub Repository**: https://github.com/Manaz12/property-rental-management
- **Live Application (Vercel)**: https://property-rental-management-kohl.vercel.app
- **Backend API (Render)**: https://property-rental-api-qu70.onrender.com
- **Swagger API Docs**: https://property-rental-api-qu70.onrender.com/docs
- **ReDoc**: https://property-rental-api-qu70.onrender.com/redoc
- **Health Check**: https://property-rental-api-qu70.onrender.com/health

## Demo Login Credentials
| Role | Email | Password |
|------|-------|----------|
| **Admin (Property Manager)** | `admin@demo.com` | `Admin@123` |
| **Tenant (Read-Only Portal)** | `tenant@demo.com` | `Tenant@123` |

*(One-click quick-fill buttons are also available on `/login`.)*

---

## Deliverables Checklist

| # | Deliverable | Status & Location |
|---|-------------|-------------------|
| 1 | **Fully Deployed Application (Public Live URL)** | Live on Vercel (`https://property-rental-management-kohl.vercel.app`), Render (`https://property-rental-api-qu70.onrender.com`), and Neon PostgreSQL |
| 2 | **GitHub Repository** | Public repo with Conventional Commits & green CI: https://github.com/Manaz12/property-rental-management |
| 3 | **README & API Documentation** | [`README.md`](README.md), [`docs/API.md`](docs/API.md), [`docs/openapi.json`](docs/openapi.json), and live `/docs` |
| 4 | **Architecture, Sequence & ER Diagrams** | [`docs/architecture.mmd`](docs/architecture.mmd) / `.png` / `.svg`, [`docs/reminder-sequence.mmd`](docs/reminder-sequence.mmd) / `.png` / `.svg`, [`docs/er-diagram.mmd`](docs/er-diagram.mmd) / `.png` / `.svg` |
| 5 | **Final Presentation** | [`docs/presentation/PropPulse_Presentation.pptx`](docs/presentation/PropPulse_Presentation.pptx), [`PropPulse_Presentation.pdf`](docs/presentation/PropPulse_Presentation.pdf), [`demo-script.md`](docs/presentation/demo-script.md) |

---

## Completed Functional & Quality Requirements
- **Backend (`FastAPI` + `SQLAlchemy 2.x` + `Alembic`)**: Clean layered architecture (`api/v1` → `services` → `repositories` → `models`), JWT auth with `ADMIN`/`TENANT` RBAC enforced on backend, lease conflict prevention, property status sync, monthly dues generator, PDF receipts (`ReportLab`), CSV export, APScheduler daily job, and `pytest` + `httpx` suite (**12/12 passing, 82% coverage**).
- **AI Rent Reminders & Risk Scoring**: Stage-based reminders (`BEFORE_DUE_3D`, `DUE_TODAY`, `OVERDUE_3D`, `OVERDUE_7D`) with Gemini `gemini-2.5-flash` integration, exact amount/due-date validation guardrails, deterministic template fallback, idempotency, preview/edit/regenerate/send UI, and explainable tenant payment-risk scores (`LOW`/`MEDIUM`/`HIGH`).
- **Frontend (`React` + `Vite` + `TypeScript` + `Tailwind` + `Recharts`)**: Responsive Admin Dashboard, Properties & Property Detail, Tenants + Risk Score modal, Leases, Payments & PDF Receipts, AI Reminders, and Tenant Portal; ESLint (`0` errors, `0` warnings), Vitest (`3/3` passing), and TypeScript production build passing.
- **CI/CD & Containers**: `.github/workflows/ci.yml` passing on `main`; `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, `render.yaml`, and `.env.example` committed with no secrets in git history.

---

## Known Limitations
1. **Email Mode**: Running in `log` / in-app notification mode by default because no Resend or SMTP credentials were configured; enabling real email requires only setting `EMAIL_MODE` and provider credentials (documented in `README.md`).
2. **Gemini API Key**: `GEMINI_API_KEY` is not set in the live Render environment, so AI reminders currently use the deterministic template fallback (`ai_generated: false`); setting `GEMINI_API_KEY` on Render activates live Gemini generation immediately.
3. **Render Free Tier Cold Starts**: Render's free web service spins down after inactivity (~30–50s on first request); the frontend automatically retries once on cold-start timeouts.
4. **Local Docker / Chrome UI Screenshots**: Docker Desktop and Chrome remote debugging (`DevToolsActivePort`) were not available in the local environment, so live verification was performed via HTTP/API end-to-end checks against the deployed Vercel and Render URLs.
