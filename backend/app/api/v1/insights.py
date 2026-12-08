from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, resolve_tenant_scope
from app.core.exceptions import AppException
from app.db.session import get_db
from app.models.user import User
from app.schemas.tenant import RiskScoreOut
from app.services.risk_service import RiskService

router = APIRouter(tags=["Insights"])


@router.get(
    "/tenants/{tenant_id}/risk-score",
    response_model=RiskScoreOut,
    summary="Get AI payment-risk score for a tenant",
    description="Computes an explainable LOW/MEDIUM/HIGH payment risk score from historical payments with an optional Gemini summary.",
)
def get_tenant_risk_score(
    tenant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RiskScoreOut:
    scoped_tenant_id = resolve_tenant_scope(current_user, db)
    if scoped_tenant_id is not None and scoped_tenant_id != tenant_id:
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message="You do not have permission to view this tenant's risk score.",
        )
    return RiskService(db).get_tenant_risk_score(tenant_id)
