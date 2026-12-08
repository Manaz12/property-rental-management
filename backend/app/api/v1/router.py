from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    dashboard,
    insights,
    leases,
    payments,
    properties,
    reminders,
    tenants,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(properties.router)
api_router.include_router(tenants.router)
api_router.include_router(leases.router)
api_router.include_router(payments.router)
api_router.include_router(reminders.router)
api_router.include_router(dashboard.router)
api_router.include_router(insights.router)
