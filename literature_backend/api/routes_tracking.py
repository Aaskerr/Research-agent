from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from literature_backend.dependencies import get_tracking_service
from literature_backend.schemas.tracking import (
    CreateTrackingRequest,
    TrackingRunResponse,
    TrackingSubscription,
)
from literature_backend.services.tracking import TrackingService

router = APIRouter(prefix="/v1/tracking", tags=["tracking"])
TrackingServiceDep = Annotated[TrackingService, Depends(get_tracking_service)]


@router.post("", response_model=TrackingSubscription)
async def create_tracking_subscription(
    request: CreateTrackingRequest,
    service: TrackingServiceDep,
) -> TrackingSubscription:
    return service.create_subscription(request)


@router.get("/{subscription_id}", response_model=TrackingSubscription)
async def get_tracking_subscription(
    subscription_id: str,
    service: TrackingServiceDep,
) -> TrackingSubscription:
    subscription = service.get_subscription(subscription_id)
    if subscription is None:
        raise HTTPException(status_code=404, detail="tracking subscription not found")
    return subscription


@router.post("/{subscription_id}/run", response_model=TrackingRunResponse)
async def run_tracking_subscription(
    subscription_id: str,
    service: TrackingServiceDep,
) -> TrackingRunResponse:
    try:
        return await service.queue_or_run_subscription(subscription_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
