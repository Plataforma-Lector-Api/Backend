from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

NotificationType = Literal[
    "loan_created",
    "loan_due_soon",
    "loan_overdue",
    "loan_returned",
    "reservation_available",
    "system",
]


class NotificationPublic(BaseModel):
    id: str
    type: str
    title: str
    message: str
    link: str | None = None
    read: bool = False
    created_at: datetime


class UnreadCount(BaseModel):
    count: int
