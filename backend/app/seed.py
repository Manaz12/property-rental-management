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
        full_name="Arjun Mehta (Property Manager)",
        role="ADMIN",
    )
    tenant_user = User(
        email="tenant@demo.com",
        hashed_password=hash_password("Tenant@123"),
        full_name="Rohan Deshmukh",
        role="TENANT",
    )
    db.add_all([admin_user, tenant_user])
    db.flush()

    # 2. 12 Properties (India)
    properties_data = [
        ("Indiranagar 2BHK Flat 4B", "100 Feet Rd, HAL 2nd Stage", "Bengaluru", "Karnataka", "560038", "apartment", 2, 2.0, 1180, 38000.0, 150000.0, "OCCUPIED", "Semi-furnished 2BHK near Indiranagar Metro."),
        ("Bandra West Sea-View 3BHK", "14 Pali Hill, Bandra West", "Mumbai", "Maharashtra", "400050", "apartment", 3, 3.0, 1650, 85000.0, 300000.0, "OCCUPIED", "Spacious 3BHK with covered car parking."),
        ("HSR Layout Studio 12", "27th Main Rd, Sector 1, HSR Layout", "Bengaluru", "Karnataka", "560102", "studio", 1, 1.0, 560, 22000.0, 80000.0, "OCCUPIED", "Walkable studio ideal for tech professionals."),
        ("Cyber City Office Suite 210", "DLF CyberHub, Phase 2", "Gurugram", "Haryana", "122002", "commercial", 0, 2.0, 2200, 95000.0, 285000.0, "OCCUPIED", "Plug-and-play commercial office space."),
        ("Koregaon Park Villa 74", "Lane 6, Koregaon Park", "Pune", "Maharashtra", "411001", "house", 3, 3.0, 2100, 52000.0, 150000.0, "OCCUPIED", "Independent row house with garden."),
        ("Jubilee Hills Apartment 9A", "Road No. 36, Jubilee Hills", "Hyderabad", "Telangana", "500033", "apartment", 3, 2.5, 1550, 42000.0, 125000.0, "OCCUPIED", "Gated community with clubhouse access."),
        ("Adyar Independent House", "18 Besant Ave Rd, Adyar", "Chennai", "Tamil Nadu", "600020", "house", 2, 2.0, 1350, 32000.0, 100000.0, "OCCUPIED", "Quiet residential street near Besant Nagar."),
        ("Koramangala Loft Studio", "80 Feet Rd, 4th Block", "Bengaluru", "Karnataka", "560034", "studio", 1, 1.0, 650, 26000.0, 100000.0, "OCCUPIED", "Bright studio above boutique cafes."),
        ("HITEC City Commercial B", "14 Madhapur Main Rd", "Hyderabad", "Telangana", "500081", "commercial", 0, 2.0, 1800, 68000.0, 200000.0, "OCCUPIED", "Turnkey office suite with 100% power backup."),
        ("Noida Sector 62 Flat 2C", "Plot B-12, Sector 62", "Noida", "Uttar Pradesh", "201309", "apartment", 2, 2.0, 1050, 24000.0, 48000.0, "OCCUPIED", "Close to metro station and IT parks."),
        ("Whitefield Villa 7", "Palm Meadows Rd, Whitefield", "Bengaluru", "Karnataka", "560066", "house", 4, 3.5, 2650, 72000.0, 216000.0, "AVAILABLE", "Move-in ready luxury villa in gated layout."),
        ("Panampilly Nagar Studio 5F", "Main Ave, Panampilly Nagar", "Kochi", "Kerala", "682036", "studio", 1, 1.0, 480, 16000.0, 48000.0, "MAINTENANCE", "Undergoing painting and bathroom refurbishment."),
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
            owner_id=admin_user.id,
        )
        db.add(p)
        props.append(p)
    db.flush()

    # 3. 10 Tenants (first one linked to tenant@demo.com)
    tenants_data = [
        ("Rohan Deshmukh", "tenant@demo.com", "+91-98450-11223", "PAN-ABCD1234E", "Meera Deshmukh (+91-98450-99887)", tenant_user.id),
        ("Priya Nair", "priya.nair@example.in", "+91-98201-22334", "PAN-EFGH5678J", "Suresh Nair (+91-98201-88776)", None),
        ("Vikramaditya Rao", "vikram.rao@example.in", "+91-99001-33445", "DL-KA01-20210012", "Ananya Rao (+91-99001-77665)", None),
        ("BrightWave Tech Pvt Ltd", "accounts@brightwavetech.in", "+91-98111-44556", "GSTIN-07AABCB1234", "Finance Desk (+91-98111-66554)", None),
        ("Sneha Kulkarni", "sneha.kulkarni@example.in", "+91-97654-55667", "PAN-KLMN9012P", "Rajesh Kulkarni (+91-97654-55443)", None),
        ("Karthik Reddy", "karthik.reddy@example.in", "+91-98490-66778", "DL-TS09-20200456", "Lakshmi Reddy (+91-98490-44332)", None),
        ("Aisha Siddiqui", "aisha.siddiqui@example.in", "+91-98400-77889", "PAN-PQRS3456T", "Zaid Siddiqui (+91-98400-33221)", None),
        ("Siddharth Malhotra", "siddharth.m@example.in", "+91-98802-88990", "PP-Z4481290", "Kiran Malhotra (+91-98802-22110)", None),
        ("Apex Design Studio LLP", "billing@apexdesign.in", "+91-99491-99001", "GSTIN-36AABCA5678", "Ops Office (+91-99491-11009)", None),
        ("Anjali Verma", "anjali.verma@example.in", "+91-98180-10112", "PAN-UVWX7890Z", "Deepak Verma (+91-98180-00998)", None),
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
            owner_id=admin_user.id,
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
