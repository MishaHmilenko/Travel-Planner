import uuid

from fastapi import APIRouter, Depends, Query, status

from app.dependencies import get_project_service
from app.schemas.pagination import PaginatedResponse
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate, ProjectWithPlacesResponse
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=PaginatedResponse[ProjectResponse])
async def list_projects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    name: str | None = Query(default=None, description="Filter by name (case-insensitive, partial match)"),
    service: ProjectService = Depends(get_project_service),
):
    items, total = await service.list_projects(page=page, page_size=page_size, name=name)
    return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get("/{project_id}", response_model=ProjectWithPlacesResponse)
async def get_project(
    project_id: uuid.UUID,
    service: ProjectService = Depends(get_project_service),
):
    return await service.get_project(project_id)


@router.post("", response_model=ProjectWithPlacesResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreate,
    service: ProjectService = Depends(get_project_service),
):
    return await service.create_project(data)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    data: ProjectUpdate,
    service: ProjectService = Depends(get_project_service),
):
    return await service.update_project(project_id, data)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    service: ProjectService = Depends(get_project_service),
):
    await service.delete_project(project_id)
