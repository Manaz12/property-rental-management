from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import settings
from app.core.logging import logger
from app.db.session import SessionLocal
from app.services.payment_service import PaymentService
from app.services.reminder_service import ReminderService

scheduler = BackgroundScheduler()


def run_daily_jobs() -> None:
    logger.info("Running scheduled daily rent check & reminder job...")
    db = SessionLocal()
    try:
        payment_service = PaymentService(db)
        dues_res = payment_service.generate_monthly_dues()
        reminder_res = ReminderService(db).run_daily_reminders(auto_send=True)
        logger.info(
            f"Daily job complete: dues_created={dues_res.created_count}, "
            f"overdue_updated={dues_res.overdue_updated_count}, "
            f"reminders_created={reminder_res.created_count}, "
            f"reminders_sent={reminder_res.sent_count}"
        )
    except Exception as exc:
        logger.error(f"Scheduled daily job failed: {exc}")
    finally:
        db.close()


def start_scheduler() -> None:
    if not settings.ENABLE_SCHEDULER:
        logger.info("Scheduler disabled via ENABLE_SCHEDULER=false")
        return
    if not scheduler.running:
        trigger = CronTrigger(
            hour=settings.REMINDER_CRON_HOUR,
            minute=settings.REMINDER_CRON_MINUTE,
        )
        scheduler.add_job(
            run_daily_jobs,
            trigger=trigger,
            id="daily_rent_reminders",
            replace_existing=True,
        )
        scheduler.start()
        logger.info(
            f"APScheduler started: daily job at {settings.REMINDER_CRON_HOUR:02d}:{settings.REMINDER_CRON_MINUTE:02d}"
        )


def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler shut down.")
