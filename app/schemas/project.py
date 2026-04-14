import uuid
from datetime import date, datetime

from pydantic import BaseModel, field_validator

from app.schemas.place import PlaceImport, PlaceResponse

MAX_PLACES_PER_PROJECT = 10


class ProjectBase(BaseModel):
    name: str
    description: str | None = None
    start_date: date | None = None


class ProjectCreate(ProjectBase):
    places: list[PlaceImport] = []

    @field_validator("places")
    @classmethod
    def validate_places(cls, v: list[PlaceImport]) -> list[PlaceImport]:
        if len(v) > MAX_PLACES_PER_PROJECT:
            raise ValueError(
                f"A project cannot have more than {MAX_PLACES_PER_PROJECT} places"
            )
        ids = [p.external_id for p in v]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate external_id values in places list")
        return v


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    start_date: date | None = None


class ProjectResponse(ProjectBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectWithPlacesResponse(ProjectResponse):
    places: list[PlaceResponse] = []
