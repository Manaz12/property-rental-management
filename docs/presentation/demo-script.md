# 5-Minute Demo Script — PropPulse (Property Rental Management System)

## Slide 1–2: Introduction & Problem (0:00 – 0:45)
- "Hi everyone, today I'm presenting **PropPulse**, a full-stack Property Rental Management System built to streamline property operations, rent tracking, and reduce late payments."
- "Independent landlords and small property managers often juggle spreadsheets for leases, manual bank checks for rent, and awkward, inconsistent follow-up messages when rent is overdue."

## Slide 3–4: Solution & Core Modules (0:45 – 1:30)
- "PropPulse centralizes three core modules—**Properties**, **Tenants & Leases**, and **Payments**—backed by strict role-based access control so Admins manage the portfolio while Tenants have a dedicated read-only self-service portal."
- "Key safeguards include preventing duplicate active leases on the same property, automatically syncing property occupancy status, generating monthly rent dues, and producing downloadable PDF receipts."

## Slide 5: AI Rent Reminders & Risk Scoring (1:30 – 2:30)
- "Our headline feature is **AI-Generated Rent Reminders**."
- "Every day at 09:00, an APScheduler job checks unpaid invoices across four configurable stages: 3 days before due, due today, 3 days overdue, and 7+ days overdue."
- "It calls Google Gemini (`gemini-2.5-flash`) with tenant context and tone, then validates that the response contains the exact amount due and due date—falling back to deterministic templates if the API is unavailable or validation fails. Idempotency guarantees the same stage is never sent twice."
- "We also compute an explainable payment-risk score (`LOW`, `MEDIUM`, `HIGH`) per tenant."

## Slide 6–8: Architecture, Data Model & Tech Stack (2:30 – 3:15)
- "The system uses React + Vite + TypeScript + Tailwind + Recharts on Vercel, FastAPI + SQLAlchemy 2.x + Alembic + ReportLab on Render (Docker), and PostgreSQL on Neon."
- "Six normalized tables (`users`, `properties`, `tenants`, `leases`, `payments`, `reminders`) with indexed foreign keys and `due_date`/`status` columns keep queries fast."

## Slide 9: Live Demo Walkthrough (3:15 – 4:15)
1. **Login as Admin** (`admin@demo.com`): Show the Portfolio Dashboard KPIs, Monthly Collection vs Expected chart, and Overdue Ageing buckets.
2. **Properties & Leases**: Open Properties, filter by status, click into a property detail page to show active lease & payment history.
3. **Payments & PDF Receipt**: Click "Generate Monthly Dues", record a partial/full payment, and download the generated PDF receipt.
4. **AI Reminders**: Open AI Reminders, select an overdue invoice, choose a tone (`friendly`/`neutral`/`firm`), click **Generate AI Preview**, edit if needed, and click **Send Now** (dispatched in log-only/in-app mode).
5. **Tenant Portal**: Sign in as `tenant@demo.com` to show the scoped read-only portal with lease details, invoices, PDF receipts, and received reminders.

## Slide 10–13: Testing, CI/CD, Learnings & Future Scope (4:15 – 5:00)
- "Backend pytest + httpx suite achieves 82% coverage on services and routes; frontend runs ESLint, Vitest, and TypeScript builds in GitHub Actions on every push."
- "Future scope includes Stripe/UPI online payment links, maintenance ticket workflows, and multi-org support."
- "Thank you! The live app and GitHub repository links are on the final slide."
