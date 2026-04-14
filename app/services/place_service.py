import uuid
from datetime import datetime, timezone

from app.exceptions import (
    ExternalPlaceNotFoundError,
    PlaceAlreadyInProjectError,
    PlaceNotFoundError,
    ProjectNotFoundError,
    ProjectPlaceLimitExceededError,
)
from app.external.base import PlacesAPIClient
from app.models.place import Place
from app.repositories.place_repository import PlaceRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.place import PlaceCreate, PlaceUpdate

MAX_PLACES_PER_PROJECT = 10


class PlaceService:
    def __init__(
        self,
        project_repo: ProjectRepository,
        place_repo: PlaceRepository,
        places_client: PlacesAPIClient,
    ):
        self.project_repo = project_repo
        self.place_repo = place_repo
        self.places_client = places_client

    async def list_places(
        self,
        project_id: uuid.UUID,
        page: int,
        page_size: int,
        visited: bool | None,
    ) -> tuple[list[Place], int]:
        """
        Return a paginated list of places belonging to a project.

        Verifies the project exists before querying, then delegates
        pagination and optional visited filtering to the repository layer.

        :param uuid.UUID project_id: ID of the project whose places to list
        :param int page: 1-based page number
        :param int page_size: Number of items per page
        :param bool | None visited: When provided, restricts results to
            visited or unvisited places only

        :raises ProjectNotFoundError: If no project with the given ID exists

        :return tuple[list[Place], int]: Matching place records and total count
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")
        return await self.place_repo.get_paginated_by_project(
            project_id=project_id, page=page, page_size=page_size, visited=visited
        )

    async def get_place(self, project_id: uuid.UUID, place_id: uuid.UUID) -> Place:
        """
        Retrieve a single place scoped to its project.

        Validates project existence first, then fetches the place using
        both IDs to prevent cross-project access.

        :param uuid.UUID project_id: ID of the owning project
        :param uuid.UUID place_id: ID of the place to fetch

        :raises ProjectNotFoundError: If no project with the given ID exists
        :raises PlaceNotFoundError: If no place with the given ID exists
            within the specified project

        :return Place: The requested place entity
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")

        place = await self.place_repo.get_by_id(place_id, project_id)
        if not place:
            raise PlaceNotFoundError(f"Place {place_id} not found in project {project_id}")
        return place

    async def add_place(self, project_id: uuid.UUID, data: PlaceCreate) -> Place:
        """
        Add an artwork from the Art Institute of Chicago to a project.

        Enforces the 10-place project limit and prevents duplicate artworks
        before calling the external API to validate and retrieve the artwork
        name. The place is persisted with the name fetched from the API.

        :param uuid.UUID project_id: ID of the project to add the place to
        :param PlaceCreate data: Payload containing the external artwork ID

        :raises ProjectNotFoundError: If no project with the given ID exists
        :raises ProjectPlaceLimitExceededError: If the project already contains
            the maximum of 10 places
        :raises PlaceAlreadyInProjectError: If the artwork is already linked
            to this project
        :raises ExternalPlaceNotFoundError: If the artwork ID does not exist
            in the Art Institute of Chicago API

        :return Place: Newly created place entity
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")

        count = await self.place_repo.count_by_project(project_id)
        if count >= MAX_PLACES_PER_PROJECT:
            raise ProjectPlaceLimitExceededError(
                f"Project {project_id} already has the maximum of {MAX_PLACES_PER_PROJECT} places"
            )

        already_exists = await self.place_repo.exists_by_external_id(project_id, data.external_id)
        if already_exists:
            raise PlaceAlreadyInProjectError(
                f"Place '{data.external_id}' is already in project {project_id}"
            )

        external_place = await self.places_client.get_place(data.external_id)
        if not external_place:
            raise ExternalPlaceNotFoundError(
                f"Artwork with ID '{data.external_id}' not found in Art Institute of Chicago API"
            )

        place = Place(
            project_id=project_id,
            external_id=external_place.external_id,
            name=external_place.name,
        )
        return await self.place_repo.create(place)

    async def update_place(self, project_id: uuid.UUID, place_id: uuid.UUID, data: PlaceUpdate) -> Place:
        """
        Apply a partial update to a place within a project.

        Only fields explicitly provided in the payload are modified;
        omitted fields retain their current values.

        :param uuid.UUID project_id: ID of the owning project
        :param uuid.UUID place_id: ID of the place to update
        :param PlaceUpdate data: Partial update payload with optional
            notes and visited fields

        :raises ProjectNotFoundError: If no project with the given ID exists
        :raises PlaceNotFoundError: If no place with the given ID exists
            within the specified project

        :return Place: Updated place entity
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")

        place = await self.place_repo.get_by_id(place_id, project_id)
        if not place:
            raise PlaceNotFoundError(f"Place {place_id} not found in project {project_id}")

        if data.notes is not None:
            place.notes = data.notes
        if data.visited is not None:
            place.visited = data.visited
        place.updated_at = datetime.now(timezone.utc)

        return await self.place_repo.update(place)
