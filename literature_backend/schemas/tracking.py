from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

TrackingSchedule = Literal["hourly", "daily", "weekly"]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def compute_next_run_at(schedule: TrackingSchedule, reference: datetime | None = None) -> datetime:
    now = reference or _utcnow()
    if schedule == "hourly":
        return now + timedelta(hours=1)
    if schedule == "weekly":
        return now + timedelta(days=7)
    return now + timedelta(days=1)


class TrackingSubscription(BaseModel):
    id: str = Field(default_factory=lambda: f"track_{uuid4().hex[:12]}")
    query: str
    year_from: int | None = None
    year_to: int | None = None
    sources: list[str] = Field(default_factory=list)
    limit: int = Field(default=20, ge=1, le=100)
    schedule: TrackingSchedule = "daily"
    project_id: str | None = None
    active: bool = True
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
    last_run_id: str | None = None
    next_run_at: datetime = Field(default_factory=lambda: compute_next_run_at("daily"))


class CreateTrackingRequest(BaseModel):
    query: str = Field(min_length=2)
    year_from: int | None = None
    year_to: int | None = None
    sources: list[str] | None = None
    limit: int = Field(default=20, ge=1, le=100)
    schedule: TrackingSchedule = "daily"
    project_id: str | None = None


class TrackingRunResponse(BaseModel):
    subscription: TrackingSubscription
    status: str
    run_id: str | None = None
    task_id: str | None = None
    warnings: list[str] = Field(default_factory=list)
