from __future__ import annotations

from datetime import UTC, datetime

from literature_backend.config import settings
from literature_backend.schemas.search import SearchRequest
from literature_backend.schemas.tracking import (
    CreateTrackingRequest,
    TrackingRunResponse,
    TrackingSubscription,
    compute_next_run_at,
)
from literature_backend.services.repositories.base import LiteratureRepository
from literature_backend.services.search_service import SearchService


class TrackingService:
    def __init__(
        self,
        repository: LiteratureRepository,
        search_service: SearchService,
    ) -> None:
        self.repository = repository
        self.search_service = search_service

    def create_subscription(self, request: CreateTrackingRequest) -> TrackingSubscription:
        subscription = TrackingSubscription(
            query=request.query,
            year_from=request.year_from,
            year_to=request.year_to,
            sources=request.sources or [],
            limit=request.limit,
            schedule=request.schedule,
            project_id=request.project_id,
            next_run_at=compute_next_run_at(request.schedule),
        )
        self.repository.save_tracking_subscription(subscription)
        return subscription

    def get_subscription(self, subscription_id: str) -> TrackingSubscription | None:
        return self.repository.get_tracking_subscription(subscription_id)

    async def run_subscription(self, subscription_id: str) -> TrackingRunResponse:
        subscription = self._require_subscription(subscription_id)
        response = await self.search_service.search(
            SearchRequest(
                query=subscription.query,
                year_from=subscription.year_from,
                year_to=subscription.year_to,
                sources=subscription.sources or None,
                limit=subscription.limit,
            )
        )
        updated = subscription.model_copy(
            update={
                "last_run_id": response.run_id,
                "updated_at": datetime.now(UTC),
                "next_run_at": compute_next_run_at(subscription.schedule),
            }
        )
        self.repository.save_tracking_subscription(updated)
        if subscription.project_id:
            project = self.repository.get_project(subscription.project_id)
            if project is not None:
                project = project.model_copy(
                    update={
                        "paper_ids": list(
                            dict.fromkeys(
                                project.paper_ids + [item.paper.id for item in response.results]
                            )
                        ),
                        "updated_at": datetime.now(UTC),
                    }
                )
                self.repository.save_project(project)
        return TrackingRunResponse(
            subscription=updated,
            status="completed",
            run_id=response.run_id,
            warnings=response.warnings,
        )

    async def queue_or_run_subscription(self, subscription_id: str) -> TrackingRunResponse:
        if settings.redis_url and not settings.celery_task_always_eager:
            from literature_backend.tasks import run_tracking_subscription_task

            task = run_tracking_subscription_task.delay(subscription_id)
            subscription = self._require_subscription(subscription_id)
            return TrackingRunResponse(
                subscription=subscription,
                status="queued",
                task_id=task.id,
            )
        return await self.run_subscription(subscription_id)

    async def run_due_subscriptions(self) -> list[TrackingRunResponse]:
        now = datetime.now(UTC)
        responses: list[TrackingRunResponse] = []
        for subscription in self.repository.list_tracking_subscriptions(active_only=True):
            if subscription.next_run_at <= now:
                responses.append(await self.run_subscription(subscription.id))
        return responses

    def _require_subscription(self, subscription_id: str) -> TrackingSubscription:
        subscription = self.repository.get_tracking_subscription(subscription_id)
        if subscription is None:
            raise KeyError(f"tracking subscription not found: {subscription_id}")
        return subscription
