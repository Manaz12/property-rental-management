from __future__ import annotations

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.repositories.payment_repo import PaymentRepository
from app.repositories.tenant_repo import TenantRepository
from app.schemas.tenant import RiskScoreOut
from app.services.ai_service import generate_risk_explanation


class RiskService:
    def __init__(self, db: Session) -> None:
        self.tenant_repo = TenantRepository(db)
        self.payment_repo = PaymentRepository(db)

    def get_tenant_risk_score(self, tenant_id: int) -> RiskScoreOut:
        tenant = self.tenant_repo.get_by_id(tenant_id)
        if not tenant:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TENANT_NOT_FOUND",
                message=f"Tenant {tenant_id} not found.",
            )

        payments = self.payment_repo.list_by_tenant(tenant_id)
        total = len(payments)
        if total == 0:
            return RiskScoreOut(
                tenant_id=tenant.id,
                tenant_name=tenant.full_name,
                risk_level="LOW",
                score=10,
                total_payments=0,
                late_or_overdue_count=0,
                partial_count=0,
                on_time_rate=100.0,
                explanation=f"{tenant.full_name} has no payment history yet; baseline low risk.",
                ai_generated=False,
            )

        late_or_overdue = 0
        partial_count = 0
        on_time_count = 0

        for p in payments:
            if p.status == "OVERDUE":
                late_or_overdue += 1
            elif p.status == "PARTIAL":
                partial_count += 1
            elif p.status == "PAID":
                if p.paid_date and p.paid_date > p.due_date:
                    late_or_overdue += 1
                else:
                    on_time_count += 1
            else:
                # PENDING and not yet due
                on_time_count += 1

        on_time_rate = round((on_time_count / total) * 100.0, 1)
        # Heuristic score: 0-100
        raw_score = int(min(100, (late_or_overdue / total) * 70 + (partial_count / total) * 30))

        if raw_score >= 50 or late_or_overdue >= 2:
            risk_level = "HIGH"
        elif raw_score >= 20 or late_or_overdue == 1 or partial_count >= 1:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        explanation, ai_generated = generate_risk_explanation(
            tenant_name=tenant.full_name,
            risk_level=risk_level,
            total_payments=total,
            late_count=late_or_overdue,
            partial_count=partial_count,
            on_time_rate=on_time_rate,
        )

        return RiskScoreOut(
            tenant_id=tenant.id,
            tenant_name=tenant.full_name,
            risk_level=risk_level,  # type: ignore[arg-type]
            score=raw_score,
            total_payments=total,
            late_or_overdue_count=late_or_overdue,
            partial_count=partial_count,
            on_time_rate=on_time_rate,
            explanation=explanation,
            ai_generated=ai_generated,
        )
