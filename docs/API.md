# PropPulse API Documentation

Base URL (local): `http://localhost:8000/api/v1`  
Interactive Swagger UI: `/docs` | ReDoc: `/redoc` | OpenAPI JSON: [`openapi.json`](./openapi.json)

---

## Authentication Flow
All endpoints (except `/health`, `/api/v1/auth/register`, and `/api/v1/auth/login`) require a JWT Bearer token:

```http
Authorization: Bearer <access_token>
```

### Roles & Enforcement
- **ADMIN**: Full access to all properties, tenants, leases, payments, AI reminders, and dashboard analytics.
- **TENANT**: Read-only access scoped strictly to the authenticated tenant's own leases, payments, PDF receipts, and reminders. Enforced at the API dependency layer (`403 Forbidden` on unauthorized access).

### Standard Error Format
```json
{
  "error": {
    "code": "ACTIVE_LEASE_CONFLICT",
    "message": "Property 'Skyline Loft 4B' already has an active lease (Lease #1).",
    "details": null
  }
}
```

---

## Endpoints

### Health
| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Database connectivity & service version check |

### Authentication (`/api/v1/auth`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/auth/register` | Public | Register user (`ADMIN` or `TENANT`) and return JWT |
| `POST` | `/auth/login` | Public | Authenticate user and return JWT |
| `GET` | `/auth/me` | Any | Get current user profile & linked `tenant_id` |

### Properties (`/api/v1/properties`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/properties` | Admin | List with `search`, `status`, `city`, `property_type`, `sort_by`, `sort_order`, `page`, `page_size` |
| `POST` | `/properties` | Admin | Create property |
| `GET` | `/properties/{id}` | Admin | Property detail with active lease & payment history |
| `PUT` | `/properties/{id}` | Admin | Update property |
| `DELETE` | `/properties/{id}` | Admin | Delete property (blocked if active lease exists) |

### Tenants & Insights (`/api/v1/tenants`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/tenants` | Admin | List with `search`, `page`, `page_size` |
| `POST` | `/tenants` | Admin | Create tenant |
| `GET` | `/tenants/{id}` | Admin | Get tenant by ID |
| `PUT` | `/tenants/{id}` | Admin | Update tenant |
| `DELETE` | `/tenants/{id}` | Admin | Delete tenant |
| `GET` | `/tenants/{id}/risk-score` | Admin / Self | Explainable payment-risk score (`LOW`/`MEDIUM`/`HIGH`) + AI explanation |

### Leases (`/api/v1/leases`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/leases` | Admin / Tenant (scoped) | List leases |
| `POST` | `/leases` | Admin | Create active lease (prevents duplicate active lease; sets property `OCCUPIED`) |
| `GET` | `/leases/{id}` | Admin / Tenant (scoped) | Get lease |
| `PUT` | `/leases/{id}` | Admin | Update lease |
| `POST` | `/leases/{id}/end` | Admin | End/terminate lease (sets property `AVAILABLE`) |

### Payments (`/api/v1/payments`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/payments` | Admin / Tenant (scoped) | Filter by `status`, `month` (`YYYY-MM`), `property_id`, `tenant_id` |
| `POST` | `/payments` | Admin | Create manual invoice |
| `POST` | `/payments/generate-dues` | Admin | Generate monthly `PENDING` dues for active leases & mark past-due `OVERDUE` |
| `POST` | `/payments/{id}/record` | Admin | Record full or partial payment |
| `POST` | `/payments/{id}/void` | Admin | Void invoice |
| `GET` | `/payments/{id}/receipt` | Admin / Tenant (scoped) | Download PDF receipt |
| `GET` | `/payments/export` | Admin | Export filtered payments as CSV |

### AI Rent Reminders (`/api/v1/reminders`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/reminders` | Admin / Tenant (scoped) | List reminder history |
| `POST` | `/reminders/preview` | Admin | Generate AI reminder preview (with template fallback) |
| `POST` | `/reminders/queue` | Admin | Save preview as `QUEUED` reminder |
| `PUT` | `/reminders/{id}` | Admin | Edit queued reminder message/tone |
| `POST` | `/reminders/{id}/regenerate` | Admin | Regenerate message with AI |
| `POST` | `/reminders/{id}/send` | Admin | Dispatch reminder (`EMAIL` or `IN_APP`) |
| `POST` | `/reminders/run` | Admin | Trigger daily reminder job manually (idempotent per payment + stage) |

### Dashboard (`/api/v1/dashboard`)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/dashboard/summary` | Admin | Portfolio KPIs, occupancy by type, upcoming dues, recent payments, top late payers |
| `GET` | `/dashboard/collection-trend` | Admin | Monthly expected vs collected trend (`months=3..12`) |
| `GET` | `/dashboard/ageing` | Admin | Overdue ageing buckets (`1-7`, `8-30`, `31-60`, `60+` days) |

---

## `curl` Examples

### 1. Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@demo.com","password":"Admin@123"}'
```

### 2. Preview AI Rent Reminder
```bash
curl -X POST http://localhost:8000/api/v1/reminders/preview \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"payment_id": 1, "tone": "friendly", "channel": "EMAIL"}'
```

### 3. Download PDF Receipt
```bash
curl -X GET http://localhost:8000/api/v1/payments/1/receipt \
  -H "Authorization: Bearer $TOKEN" \
  --output receipt_1.pdf
```
