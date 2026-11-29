from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

InventoryStatus = Literal["available", "loaned", "reserved", "retired"]


class InventoryCreate(BaseModel):
    content_id: str = Field(min_length=1, max_length=24)
    codigo: str = Field(min_length=1, max_length=50)
    ubicacion: str | None = Field(default=None, max_length=100)


class InventoryUpdate(BaseModel):
    codigo: str | None = Field(default=None, min_length=1, max_length=50)
    ubicacion: str | None = Field(default=None, max_length=100)
    status: InventoryStatus | None = None


class InventoryItemPublic(BaseModel):
    id: str
    content_id: str
    content_title: str
    code: str
    location: str | None = None
    status: str
    created_at: datetime
