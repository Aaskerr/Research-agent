from __future__ import annotations

import asyncio

from literature_backend.celery_app import celery_app
from literature_backend.dependencies import get_tracking_service


@celery_app.task(name="literature_backend.run_tracking_subscription")
def run_tracking_subscription_task(subscription_id: str) -> dict:
    service = get_tracking_service()
    result = asyncio.run(service.run_subscription(subscription_id))
    return result.model_dump(mode="json")


@celery_app.task(name="literature_backend.scan_tracking_subscriptions")
def scan_tracking_subscriptions_task() -> list[dict]:
    service = get_tracking_service()
    results = asyncio.run(service.run_due_subscriptions())
    return [result.model_dump(mode="json") for result in results]
