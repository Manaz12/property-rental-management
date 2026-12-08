# PropPulse — Property Rental Management System

**PropPulse** is a full-stack real estate and rental operations platform built with FastAPI, React, PostgreSQL, and Google Gemini AI. It centralizes property inventory, tenant and lease management, automated monthly rent billing with downloadable PDF receipts, portfolio analytics, and AI-generated rent reminders designed to reduce late payments.

---

## Business Problem & Solution

- **Problem**: Landlords and small property managers often rely on fragmented spreadsheets to track leases, manually reconcile rent payments, and send inconsistent follow-up messages when rent is overdue—resulting in late cash flow, duplicate effort, and no self-service visibility for tenants.
- **Solution**: PropPulse provides a unified, role-protected web application:
  - **Admins** manage properties, prevent conflicting active leases, auto-generate monthly rent dues, record full/partial payments, download PDF receipts, inspect tenant payment-risk scores, and preview/send AI-personalized rent reminders.
  - **Tenants** log into a read-only self-service portal to view their active lease, upcoming dues, payment history, PDF receipts, and received notifications.

---

## Key Features

- **Role-Based Access Control (JWT)**: `ADMIN` (full portfolio access) and `TENANT` (strictly scoped on the backend to their own leases, payments, receipts, and reminders).
- **Properties Module**: Full CRUD, text search, filter by status/city/type, sort, pagination, and a Property Detail page showing the active lease and payment history.
- **Tenants & Leases Module**: Full tenant CRUD, search, pagination; lease lifecycle management that prevents two `ACTIVE` leases on the same property and automatically syncs property status (`OCCUPIED` ↔ `AVAILABLE`).
- **Payments & PDF Receipts**: Scheduled and manual monthly rent due generation, full/partial payment recording, voiding, automatic `OVERDUE` status transitions, in-memory PDF receipt generation (`ReportLab`), and CSV export.
- **AI Rent Reminders (Headline Feature)**:
  - Daily APScheduler job (default `09:00`) evaluates 4 stages: `BEFORE_DUE_3D` (friendly), `DUE_TODAY` (neutral), `OVERDUE_3D` (firm), and `OVERDUE_7D` (urgent, mentions possible late fee).
  - Calls **Google Gemini (`gemini-2.5-flash`)** via `google-genai` with structured tenant/lease context and tone.
  - **Guardrails & Fallback**: Validates that the AI response contains the exact `amount_due` and `due_date`; if `GEMINI_API_KEY` is unset, the API fails, or validation fails, it deterministically falls back to a stage-specific template.
  - **Idempotency**: Never sends the same reminder stage twice for the same payment.
  - **Admin UI**: Preview-before-send, tone selector (`friendly`/`neutral`/`firm`), inline message editing, regenerate button, `Send Now`, `Send All Due`, and full history log.
- **AI Payment-Risk Score**: Explainable `LOW` / `MEDIUM` / `HIGH` risk score per tenant based on late/partial payment history with an optional Gemini one-line summary.
- **Portfolio Dashboard**: KPIs, Monthly Collection vs Expected chart, Occupancy by Property Type chart, Overdue Ageing Buckets, Upcoming Dues, Recent Payments, and Top Late Payers.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, JWT (`python-jose`, `passlib/bcrypt`), APScheduler, ReportLab |
| **Database** | PostgreSQL (Neon in production, Docker Postgres / SQLite locally) |
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS, React Router, TanStack Query, Recharts, Lucide Icons |
| **AI** | Google Gemini API (`google-genai`, `gemini-2.5-flash`) with deterministic template fallback |
| **Email** | Configurable `log` (in-app/log-only default), `resend`, or `smtp` |
| **Testing & CI** | `pytest` + `httpx` + `pytest-cov` (backend), `Vitest` + `ESLint` (frontend), GitHub Actions |
| **Deployment** | Render (Backend Docker), Vercel (Frontend), Neon (PostgreSQL) |

---

## Architecture & Diagrams

### System Architecture
![Architecture Diagram](docs/architecture.png)

### AI Reminder Workflow
![AI Reminder Sequence](docs/reminder-sequence.png)

### Entity-Relationship Diagram
![ER Diagram](docs/er-diagram.png)

---

## Live Deployment

- **Live Frontend (Vercel)**: https://property-rental-management-kohl.vercel.app
- **Live Backend API (Render)**: https://property-rental-api-qu70.onrender.com
- **Swagger API Docs**: https://property-rental-api-qu70.onrender.com/docs
- **Health Check**: https://property-rental-api-qu70.onrender.com/health
- **GitHub Repository**: https://github.com/Manaz12/property-rental-management

> **Note on Free-Tier Cold Starts**: Render's free tier spins down after inactivity (~30–50s wakeup on first request). The React frontend automatically retries initial requests if the backend is waking up.

---

## Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| **Admin** | `admin@demo.com` | `Admin@123` |
| **Tenant** | `tenant@demo.com` | `Tenant@123` |

*(Quick-fill buttons are also available on the `/login` page.)*

---

## Local Setup

### Option 1: One-Command Docker Compose
```bash
cp .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Swagger Docs: `http://localhost:8000/docs`

### Option 2: Manual Local Setup (Without Docker)

**Backend:**
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Tests

**Backend (`pytest` + coverage):**
```bash
cd backend
pytest --cov=app/services --cov=app/api --cov-report=term-missing -v
```

**Frontend (`ESLint`, `Vitest`, `Vite build`):**
```bash
cd frontend
npm run lint
npm test
npm run build
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./rental_local.db` | PostgreSQL connection string in production |
| `JWT_SECRET` | `dev-secret...` | Secret key for signing JWTs |
| `JWT_EXPIRE_MINUTES` | `1440` | Token lifetime in minutes |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Comma-separated allowed frontend origins |
| `GEMINI_API_KEY` | *(empty)* | Google AI Studio key; falls back to templates if empty |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model ID |
| `EMAIL_MODE` | `log` | `log` (in-app/log-only), `resend`, or `smtp` |
| `EMAIL_FROM` | `noreply@propertyrental.local` | Sender address for real email modes |
| `RESEND_API_KEY` | *(empty)* | Required only when `EMAIL_MODE=resend` |
| `SMTP_HOST` / `PORT` / `USER` / `PASSWORD` | *(empty)* | Required only when `EMAIL_MODE=smtp` |
| `REMINDER_CRON_HOUR` | `9` | Hour (0–23) for daily APScheduler reminder job |
| `VITE_API_URL` | `http://localhost:8000/api/v1` | Backend API base URL for the React frontend |

---

## Enabling Real Email Later (Resend or SMTP)

By default, PropPulse runs with `EMAIL_MODE=log`, which stores every reminder in the `reminders` table (visible in the Admin Reminder History and Tenant Portal) and writes structured JSON logs without requiring external email credentials.

To enable real email delivery later:
1. **Resend**: Set `EMAIL_MODE=resend`, `RESEND_API_KEY=re_...`, and `EMAIL_FROM=billing@yourdomain.com`.
2. **SMTP**: Set `EMAIL_MODE=smtp`, `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USER=...`, `SMTP_PASSWORD=...`, and `SMTP_USE_TLS=true`.

---

## API & Project Documentation

- **API Reference**: [`docs/API.md`](docs/API.md) and [`docs/openapi.json`](docs/openapi.json)
- **Engineering Decisions**: [`docs/DECISIONS.md`](docs/DECISIONS.md)
- **Presentation & Demo Script**: [`docs/presentation/PropPulse_Presentation.pptx`](docs/presentation/PropPulse_Presentation.pptx), [`PropPulse_Presentation.pdf`](docs/presentation/PropPulse_Presentation.pdf), and [`demo-script.md`](docs/presentation/demo-script.md)

---

## Project Structure

```text
property-rental-management/
├── backend/
│   ├── alembic/             # Database migrations
│   ├── app/
│   │   ├── api/v1/          # Versioned FastAPI routers
│   │   ├── core/            # Config, JWT security, logging, exceptions
│   │   ├── db/              # SQLAlchemy base & session
│   │   ├── jobs/            # APScheduler daily job
│   │   ├── models/          # ORM models (User, Property, Tenant, Lease, Payment, Reminder)
│   │   ├── repositories/    # Data access layer
│   │   ├── schemas/         # Pydantic v2 schemas
│   │   ├── services/        # Business logic, Gemini AI, PDF receipts, risk score
│   │   └── seed.py          # Realistic demo data seeder
│   ├── tests/               # pytest + httpx test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios client with cold-start retry
│   │   ├── components/      # Layout, StatusBadge, ConfirmDialog
│   │   ├── context/         # AuthContext, ToastContext
│   │   ├── pages/           # Dashboard, Properties, Tenants, Leases, Payments, Reminders, Portal
│   │   └── test/            # Vitest unit tests
│   ├── Dockerfile
│   └── package.json
├── docs/                    # Architecture/ER diagrams, API.md, openapi.json, presentation/
├── .github/workflows/ci.yml # GitHub Actions CI pipeline
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Future Improvements

- Online payment links (Stripe / Razorpay / UPI) embedded in AI reminders
- Maintenance request ticketing with vendor tracking
- Multi-organization / multi-landlord workspaces
- SMS & WhatsApp notification channels

## License

This project is licensed under the [MIT License](LICENSE).
