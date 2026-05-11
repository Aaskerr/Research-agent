from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from literature_backend.config import settings

broker_url = settings.redis_url or "redis://127.0.0.1:6379/0"

celery_app = Celery(
    "literature_backend",
    broker=broker_url,
    backend=broker_url,
    include=["literature_backend.tasks"],
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=settings.celery_task_always_eager,
    beat_schedule={
        "scan-tracking-subscriptions": {
            "task": "literature_backend.scan_tracking_subscriptions",
            "schedule": crontab(minute="*/30"),
        }
    },
)
