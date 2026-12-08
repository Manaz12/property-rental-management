from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property
from app.models.reminder import Reminder
from app.models.tenant import Tenant
from app.models.user import User


def _shift_month(ref: date, months_back: int, day: int) -> date:
    y = ref.year
    m = ref.month - months_back
    while m <= 0:
        m += 12
        y -= 1
    safe_day = min(day, 28)
    return date(y, m, safe_day)


def seed_database(db: Session) -> None:
    # Skip if already seeded
    existing_admin = db.scalar(select(User).where(User.email == "admin@demo.com"))
    if existing_admin:
        logger.info("Database already seeded; skipping.")
        return

    logger.info("Seeding database with realistic demo data...")

    # 1. Demo Users
    admin_user = User(
        email="admin@demo.com",
        hashed_password=hash_password("Admin@123"),
        full_name="Alex Morgan (Property Manager)",
        role="ADMIN",
    )
    tenant_user = User(
        email="tenant@demo.com",
        hashed_password=hash_password("Tenant@123"),
        full_name="Jordan Lee",
        role="TENANT",
    )
    db.add_all([admin_user, tenant_user])
    db.flush()

    # 2. 12 Properties
    properties_data = [
        ("Skyline Loft 4B", "420 Market St, Apt 4B", "San Francisco", "CA", "94105", "apartment", 2, 2.0, 1150, 3200.0, 6400.0, "OCCUPIED", "Modern corner loft with bay views."),
        ("Oakwood Family Home", "118 Oakwood Ave", "Austin", "TX", "78704", "house", 3, 2.5, 1950, 2800.0, 5600.0, "OCCUPIED", "Spacious 3BR home with fenced backyard."),
        ("Harborview Studio 12", "88 Pier Rd, Unit 12", "Seattle", "WA", "98101", "studio", 0, 1.0, 540, 1750.0, 3500.0, "OCCUPIED", "Walkable waterfront studio."),
        ("Midtown Commercial Suite", "500 Peachtree St, Ste 210", "Atlanta", "GA", "30308", "commercial", 0, 2.0, 2400, 4500.0, 9000.0, "OCCUPIED", "Prime street-level retail/office space."),
        ("Cedar Creek Townhouse", "74 Cedar Creek Ln", "Denver", "CO", "80202", "house", 3, 2.0, 1700, 2600.0, 5200.0, "OCCUPIED", "Updated kitchen and two-car garage."),
        ("Riverfront Apartment 9A", "210 River Walk, Apt 9A", "Chicago", "IL", "60601", "apartment", 2, 1.5, 1050, 2400.0, 4800.0, "OCCUPIED", "Steps from transit and riverwalk."),
        ("Sunridge Duplex", "305 Sunridge Dr", "Phoenix", "AZ", "85004", "house", 2, 2.0, 1300, 1950.0, 3900.0, "OCCUPIED", "Quiet neighborhood with desert landscaping."),
        ("SoHo Creative Studio", "92 Mercer St, Loft 3", "New York", "NY", "10012", "studio", 1, 1.0, 720, 3400.0, 6800.0, "OCCUPIED", "High ceilings and exposed brick."),
        ("Tech Park Office B", "1400 Innovation Way", "Austin", "TX", "78758", "commercial", 0, 2.0, 1850, 3800.0, 7600.0, "OCCUPIED", "Turnkey office suite with fiber internet."),
        ("Maple Grove Apt 2C", "65 Maple Grove, Apt 2C", "Boston", "MA", "02116", "apartment", 1, 1.0, 780, 2300.0, 4600.0, "OCCUPIED", "Hardwood floors and in-unit laundry."),
        ("Lakeside Villa 7", "901 Lakeshore Blvd", "Austin", "TX", "78746", "house", 4, 3.0, 2600, 3900.0, 7800.0, "AVAILABLE", "Move-in ready luxury home near lake."),
        ("Downtown Micro-Studio", "15 Main St, Unit 5F", "Seattle", "WA", "98104", "studio", 0, 1.0, 420, 1500.0, 3000.0, "MAINTENANCE", "Undergoing bathroom tile refresh."),
    ]
    props = []
    for title, addr, city, state, postal, ptype, beds, baths, sqft, rent, dep, st, desc in properties_data:
        p = Property(
            title=title,
            address=addr,
            city=city,
            state=state,
            postal_code=postal,
            property_type=ptype,
            bedrooms=beds,
            bathrooms=baths,
            area_sqft=sqft,
            monthly_rent=rent,
            security_deposit=dep,
            status=st,
            description=desc,
        )
        db.add(p)
        props.append(p)
    db.flush()

    # 3. 10 Tenants (first one linked to tenant@demo.com)
    tenants_data = [
        ("Jordan Lee", "tenant@demo.com", "+1-555-0101", "DL-992011", "Sam Lee (+1-555-0199)", tenant_user.id),
        ("Priya Sharma", "priya.sharma@example.com", "+1-555-0102", "PP-448120", "Raj Sharma (+1-555-0188)", None),
        ("Marcus Vance", "marcus.vance@example.com", "+1-555-0103", "DL-773190", "Elena Vance (+1-555-0177)", None),
        ("BrightWave Labs LLC", "billing@brightwavelabs.io", "+1-555-0104", "EIN-82-19402", "Ops Desk (+1-555-0166)", None),
        ("Sofia Rodriguez", "sofia.rodriguez@example.com", "+1-555-0105", "DL-331094", "Carlos Rodriguez (+1-555-0155)", None),
        ("Liam O'Connor", "liam.oconnor@example.com", "+1-555-0106", "DL-552019", "Nora O'Connor (+1-555-0144)", None),
        ("Aisha Patel", "aisha.patel@example.com", "+1-555-0107", "DL-664128", "Dev Patel (+1-555-0133)", None),
        ("Noah Kim", "noah.kim@example.com", "+1-555-0108", "PP-119283", "Grace Kim (+1-555-0122)", None),
        ("Apex Design Studio", "accounts@apexdesign.co", "+1-555-0109", "EIN-91-44019", "CFO Office (+1-555-0111)", None),
        ("Chloe Bennett", "chloe.bennett@example.com", "+1-555-0110", "DL-884012", "Mark Bennett (+1-555-0100)", None),
    ]
    tenants = []
    for name, email, phone, idp, emerg, uid in tenants_data:
        t = Tenant(
            full_name=name,
            email=email,
            phone=phone,
            id_proof_number=idp,
            emergency_contact=emerg,
            user_id=uid,
        )
        db.add(t)
        tenants.append(t)
    db.flush()

    # 4. 10 Active Leases
    today = date.today()
    leases = []
    for idx in range(10):
        l = Lease(
            property_id=props[idx].id,
            tenant_id=tenants[idx].id,
            start_date=_shift_month(today, 6, 1),
            end_date=date(today.year + 1, today.month, 28),
            monthly_rent=props[idx].monthly_rent,
            due_day_of_month=1 if idx % 2 == 0 else 5,
            deposit_paid=props[idx].security_deposit,
            status="ACTIVE",
        )
        db.add(l)
        leases.append(l)
    db.flush()

    # 5. 6 Months of Payments with realistic mix (PAID, PARTIAL, OVERDUE, PENDING)
    methods = ["BANK_TRANSFER", "UPI", "CARD", "ACH", "CHEQUE"]
    overdue_payments = []
    for idx, lease in enumerate(leases):
        for m_back in range(5, -1, -1):
            due_dt = _shift_month(today, m_back, lease.due_day_of_month)
            if m_back >= 2:
                # Historical months: mostly PAID, some late
                is_late_payer = idx in (2, 6)
                paid_dt = due_dt + timedelta(days=5 if is_late_payer else 0)
                p = Payment(
                    lease_id=lease.id,
                    amount_due=lease.monthly_rent,
                    amount_paid=lease.monthly_rent,
                    due_date=due_dt,
                    paid_date=paid_dt,
                    method=methods[idx % len(methods)] if methods[idx % len(methods)] != "ACH" else "BANK_TRANSFER",
                    reference_no=f"TXN-{lease.id}{m_back}09",
                    status="PAID",
                    notes=f"Rent for {due_dt.strftime('%Y-%m')}",
                )
            elif m_back == 1:
                # Last month: mix of PAID, OVERDUE, PARTIAL
                if idx in (2, 6):
                    p = Payment(
                        lease_id=lease.id,
                        amount_due=lease.monthly_rent,
                        amount_paid=0.0,
                        due_date=due_dt,
                        status="OVERDUE",
                        notes=f"Rent for {due_dt.strftime('%Y-%m')}",
                    )
                    overdue_payments.append(p)
                elif idx == 4:
                    p = Payment(
                        lease_id=lease.id,
                        amount_due=lease.monthly_rent,
                        amount_paid=round(lease.monthly_rent * 0.5, 2),
                        due_date=due_dt,
                        paid_date=due_dt + timedelta(days=2),
                        method="UPI",
                        reference_no=f"PART-{lease.id}1",
                        status="PARTIAL",
                        notes="Partial payment received",
                    )
                    overdue_payments.append(p)
                else:
                    p = Payment(
                        lease_id=lease.id,
                        amount_due=lease.monthly_rent,
                        amount_paid=lease.monthly_rent,
                        due_date=due_dt,
                        paid_date=due_dt,
                        method="BANK_TRANSFER",
                        reference_no=f"TXN-{lease.id}11",
                        status="PAID",
                        notes=f"Rent for {due_dt.strftime('%Y-%m')}",
                    )
            else:
                # Current month
                if idx in (0, 1, 3, 5):
                    p = Payment(
                        lease_id=lease.id,
                        amount_due=lease.monthly_rent,
                        amount_paid=lease.monthly_rent,
                        due_date=due_dt,
                        paid_date=due_dt,
                        method="BANK_TRANSFER",
                        reference_no=f"TXN-{lease.id}00",
                        status="PAID",
                        notes=f"Rent for {due_dt.strftime('%Y-%m')}",
                    )
                else:
                    st = "OVERDUE" if due_dt < today else "PENDING"
                    p = Payment(
                        lease_id=lease.id,
                        amount_due=lease.monthly_rent,
                        amount_paid=0.0,
                        due_date=due_dt,
                        status=st,
                        notes=f"Rent for {due_dt.strftime('%Y-%m')}",
                    )
                    if st == "OVERDUE":
                        overdue_payments.append(p)
            db.add(p)
    db.flush()

    # 6. Sample Reminders
    now_utc = datetime.now(timezone.utc)
    for i, p in enumerate(overdue_payments[:4]):
        tenant = tenants[p.lease_id - leases[0].id]
        prop = props[p.lease_id - leases[0].id]
        rem_amt = p.amount_due - p.amount_paid
        r = Reminder(
            payment_id=p.id,
            tenant_id=tenant.id,
            stage="OVERDUE_7D" if i % 2 == 0 else "OVERDUE_3D",
            channel="EMAIL",
            tone="firm" if i % 2 == 0 else "neutral",
            message=(
                f"Dear {tenant.full_name}, your rent payment of ${rem_amt:,.2f} for {prop.title} "
                f"(due {p.due_date.isoformat()}) is currently overdue. Please submit payment at your earliest convenience."
            ),
            ai_generated=False,
            status="SENT" if i < 2 else "QUEUED",
            sent_at=now_utc - timedelta(days=1) if i < 2 else None,
        )
        db.add(r)

    db.commit()
    logger.info("Database seeding completed successfully.")


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
