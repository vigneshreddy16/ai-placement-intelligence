from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "placement_intelligence",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=settings.CELERY_TASK_ALWAYS_EAGER,
    beat_schedule={
        "scan-and-dispatch-due-reminders": {
            "task": "app.workers.tasks.scan_and_dispatch_reminders_task",
            "schedule": crontab(minute="*/5"),
        },
        "periodic-gmail-placement-sync": {
            "task": "app.workers.tasks.sync_all_connected_gmails_task",
            "schedule": crontab(minute="*/30"),
        },
    },
)
