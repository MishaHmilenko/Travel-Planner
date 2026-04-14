import uuid
from datetime import datetime, timezone

from app.exceptions import (
    ExternalPlaceNotFoundError,
    ProjectHasVisitedPlacesError,
    ProjectNotFoundError,
)
from app.external.base import PlacesAPIClient
from app.models.place import Place
from app.models.project import Project
from app.repositories.place_repository import PlaceRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectService:
    def __init__(
        self,
        project_repo: ProjectRepository,
        place_repo: PlaceRepository,
        places_client: PlacesAPIClient,
    ):
        self.project_repo = project_repo
        self.place_repo = place_repo
        self.places_client = places_client

    async def list_projects(
        self,
        page: int,
        page_size: int,
        name: str | None,
    ) -> tuple[list[Project], int]:
        """
        Return a paginated list of projects with an optional name filter.

        Delegates filtering and pagination to the repository layer,
        applying a case-insensitive partial match on the name when provided.

        :param int page: 1-based page number
        :param int page_size: Number of items per page
        :param str | None name: Optional substring to filter projects by name

        :return tuple[list[Project], int]: Matching project records and total count
        """
        return await self.project_repo.get_paginated(page=page, page_size=page_size, name=name)

    async def get_project(self, project_id: uuid.UUID) -> Project:
        """
        Retrieve a single project by ID, including its associated places.

        Eagerly loads the places relationship so the caller receives
        the full project representation in one query.

        :param uuid.UUID project_id: ID of the project to fetch

        :raises ProjectNotFoundError: If no project with the given ID exists

        :return Project: Project entity with places loaded
        """
        project = await self.project_repo.get_by_id_with_places(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")
        return project

    async def create_project(self, data: ProjectCreate) -> Project:
        """
        Create a new travel project, optionally seeding it with places.

        Validates every supplied place against the Art Institute of Chicago API
        before persisting anything, so the project is either created fully
        or not at all. Returns the project with its places eagerly loaded.

        :param ProjectCreate data: Project payload including name, description,
            start date, and an optional list of place external IDs

        :raises ExternalPlaceNotFoundError: If any supplied external ID is not
            found in the Art Institute of Chicago API

        :return Project: Newly created project with places loaded
        """
        external_places = []
        for place_import in data.places:
            external_place = await self.places_client.get_place(place_import.external_id)
            if not external_place:
                raise ExternalPlaceNotFoundError(
                    f"Artwork with ID '{place_import.external_id}' not found in Art Institute of Chicago API"
                )
            external_places.append(external_place)

        project = Project(
            name=data.name,
            description=data.description,
            start_date=data.start_date,
        )
        project = await self.project_repo.create(project)

        for external_place in external_places:
            place = Place(
                project_id=project.id,
                external_id=external_place.external_id,
                name=external_place.name,
            )
            await self.place_repo.create(place)

        return await self.project_repo.get_by_id_with_places(project.id)

    async def update_project(self, project_id: uuid.UUID, data: ProjectUpdate) -> Project:
        """
        Apply a partial update to an existing project.

        Only fields explicitly set in the payload are written; omitted
        fields retain their current values.

        :param uuid.UUID project_id: ID of the project to update
        :param ProjectUpdate data: Partial update payload with optional
            name, description, and start_date fields

        :raises ProjectNotFoundError: If no project with the given ID exists

        :return Project: Updated project entity
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")

        if data.name is not None:
            project.name = data.name
        if data.description is not None:
            project.description = data.description
        if data.start_date is not None:
            project.start_date = data.start_date
        project.updated_at = datetime.now(timezone.utc)

        return await self.project_repo.update(project)

    async def delete_project(self, project_id: uuid.UUID) -> None:
        """
        Permanently delete a project and all its unvisited places.

        Deletion is blocked if the project contains at least one place
        already marked as visited, preserving the record of completed trips.

        :param uuid.UUID project_id: ID of the project to delete

        :raises ProjectNotFoundError: If no project with the given ID exists
        :raises ProjectHasVisitedPlacesError: If the project has one or more
            places marked as visited

        :return None:
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")

        has_visited = await self.place_repo.has_visited_places(project_id)
        if has_visited:
            raise ProjectHasVisitedPlacesError(
                f"Cannot delete project {project_id}: it has visited places"
            )

        await self.project_repo.delete(project)
