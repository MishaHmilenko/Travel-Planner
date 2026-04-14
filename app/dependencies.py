from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.external.art_institute import ArtInstituteClient
from app.repositories.place_repository import PlaceRepository
from app.repositories.project_repository import ProjectRepository
from app.services.place_service import PlaceService
from app.services.project_service import ProjectService


def get_art_institute_client() -> ArtInstituteClient:
    return ArtInstituteClient()


def get_project_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    places_client: Annotated[ArtInstituteClient, Depends(get_art_institute_client)],
) -> ProjectService:
    project_repo = ProjectRepository(session)
    place_repo = PlaceRepository(session)
    return ProjectService(project_repo, place_repo, places_client)


def get_place_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    places_client: Annotated[ArtInstituteClient, Depends(get_art_institute_client)],
) -> PlaceService:
    project_repo = ProjectRepository(session)
    place_repo = PlaceRepository(session)
    return PlaceService(project_repo, place_repo, places_client)
