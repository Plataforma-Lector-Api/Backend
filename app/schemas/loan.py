from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

LoanStatus = Literal["active", "returned", "overdue"]


class LoanCreate(BaseModel):
    content_id: str = Field(min_length=1, max_length=24)


class LoanPublic(BaseModel):
    id: str
    content_id: str
    content_title: str
    copy_code: str
    status: LoanStatus
    loaned_at: datetime
    due_at: datetime
    returned_at: datetime | None = None


class Availability(BaseModel):
    total: int
    available: int
    reservable: bool


class AdminLoanUpdate(BaseModel):
    due_at: datetime | None = None
    status: LoanStatus | None = None
