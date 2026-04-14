import uuid

from fastapi import APIRouter, Depends, Query, status

from app.dependencies import get_place_service
from app.schemas.pagination import PaginatedResponse
from app.schemas.place import PlaceCreate, PlaceResponse, PlaceUpdate
from app.services.place_service import PlaceService

router = APIRouter(prefix="/projects/{project_id}/places", tags=["places"])


@router.get("", response_model=PaginatedResponse[PlaceResponse])
async def list_places(
    project_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    visited: bool | None = Query(default=None, description="Filter by visited status"),
    service: PlaceService = Depends(get_place_service),
):
    items, total = await service.list_places(
        project_id=project_id, page=page, page_size=page_size, visited=visited
    )
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get("/{place_id}", response_model=PlaceResponse)
async def get_place(
    project_id: uuid.UUID,
    place_id: uuid.UUID,
    service: PlaceService = Depends(get_place_service),
):
    return await service.get_place(project_id, place_id)


@router.post("", response_model=PlaceResponse, status_code=status.HTTP_201_CREATED)
async def add_place(
    project_id: uuid.UUID,
    data: PlaceCreate,
    service: PlaceService = Depends(get_place_service),
):
    return await service.add_place(project_id, data)


@router.patch("/{place_id}", response_model=PlaceResponse)
async def update_place(
    project_id: uuid.UUID,
    place_id: uuid.UUID,
    data: PlaceUpdate,
    service: PlaceService = Depends(get_place_service),
):
    return await service.update_place(project_id, place_id, data)
