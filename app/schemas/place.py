import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator


class PlaceImport(BaseModel):
    external_id: str

    @field_validator("external_id")
    @classmethod
    def must_be_numeric(cls, v: str) -> str:
        if not v.strip().isdigit():
            raise ValueError("external_id must be a numeric artwork ID")
        return v.strip()


class PlaceCreate(BaseModel):
    external_id: str

    @field_validator("external_id")
    @classmethod
    def must_be_numeric(cls, v: str) -> str:
        if not v.strip().isdigit():
            raise ValueError("external_id must be a numeric artwork ID")
        return v.strip()


class PlaceUpdate(BaseModel):
    notes: str | None = None
    visited: bool | None = None


class PlaceResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    external_id: str
    name: str
    notes: str | None
    visited: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
