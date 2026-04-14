import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.place import Place


class PlaceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_paginated_by_project(
        self,
        project_id: uuid.UUID,
        page: int,
        page_size: int,
        visited: bool | None = None,
    ) -> tuple[list[Place], int]:
        """
        Fetch a paginated slice of places for a project with an optional visited filter.

        Executes a count query against the filtered result set first,
        then retrieves the requested page with OFFSET/LIMIT.

        :param uuid.UUID project_id: ID of the owning project
        :param int page: 1-based page number
        :param int page_size: Number of records per page
        :param bool | None visited: When set, restricts results to places
            that match the given visited status

        :return tuple[list[Place], int]: Places on the requested page
            and the total number of matching records
        """
        query = select(Place).where(Place.project_id == project_id)
        if visited is not None:
            query = query.where(Place.visited == visited)  # noqa: E712

        total = (
            await self.session.execute(
                select(func.count()).select_from(query.subquery())
            )
        ).scalar_one()

        offset = (page - 1) * page_size
        items = (
            await self.session.execute(query.offset(offset).limit(page_size))
        ).scalars().all()

        return list(items), total

    async def get_all_by_project(self, project_id: uuid.UUID) -> list[Place]:
        """
        Fetch all places belonging to a project without pagination.

        :param uuid.UUID project_id: ID of the owning project

        :return list[Place]: All place entities linked to the project
        """
        result = await self.session.execute(
            select(Place).where(Place.project_id == project_id)
        )
        return list(result.scalars().all())

    async def get_by_id(self, place_id: uuid.UUID, project_id: uuid.UUID) -> Place | None:
        """
        Fetch a place by its primary key scoped to a specific project.

        Filtering by both IDs prevents returning a place that belongs
        to a different project.

        :param uuid.UUID place_id: Primary key of the place
        :param uuid.UUID project_id: ID of the expected owning project

        :return Place | None: The place entity, or None if not found
            within the given project
        """
        result = await self.session.execute(
            select(Place).where(Place.id == place_id, Place.project_id == project_id)
        )
        return result.scalar_one_or_none()

    async def count_by_project(self, project_id: uuid.UUID) -> int:
        """
        Return the total number of places linked to a project.

        Used to enforce the per-project place limit before inserting a new record.

        :param uuid.UUID project_id: ID of the project to count places for

        :return int: Number of places currently in the project
        """
        result = await self.session.execute(
            select(func.count()).select_from(Place).where(Place.project_id == project_id)
        )
        return result.scalar_one()

    async def exists_by_external_id(self, project_id: uuid.UUID, external_id: str) -> bool:
        """
        Check whether an artwork is already linked to a project.

        Used to prevent duplicate places before calling the external API.

        :param uuid.UUID project_id: ID of the project to check within
        :param str external_id: External artwork ID to look up

        :return bool: True if the place already exists in the project, False otherwise
        """
        result = await self.session.execute(
            select(Place)
            .where(Place.project_id == project_id, Place.external_id == external_id)
            .limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def has_visited_places(self, project_id: uuid.UUID) -> bool:
        """
        Check whether a project contains at least one visited place.

        Used to guard project deletion — a project with visited places
        cannot be removed.

        :param uuid.UUID project_id: ID of the project to check

        :return bool: True if at least one place is marked as visited, False otherwise
        """
        result = await self.session.execute(
            select(Place).where(Place.project_id == project_id, Place.visited == True).limit(1)  # noqa: E712
        )
        return result.scalar_one_or_none() is not None

    async def create(self, place: Place) -> Place:
        """
        Persist a new place entity and return it with DB-generated fields.

        Flushes to obtain the generated primary key and timestamps without
        committing the transaction, then refreshes the instance from the DB.

        :param Place place: Transient place instance to persist

        :return Place: The persisted place with all DB-generated fields populated
        """
        self.session.add(place)
        await self.session.flush()
        await self.session.refresh(place)
        return place

    async def update(self, place: Place) -> Place:
        """
        Flush pending changes on a tracked place and refresh it from the DB.

        The caller is responsible for mutating the entity's fields before
        invoking this method.

        :param Place place: Tracked place instance with modified fields

        :return Place: The place with DB-confirmed field values
        """
        await self.session.flush()
        await self.session.refresh(place)
        return place
