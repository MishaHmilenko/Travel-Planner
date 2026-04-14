import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project


class ProjectRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_paginated(
        self,
        page: int,
        page_size: int,
        name: str | None = None,
    ) -> tuple[list[Project], int]:
        """
        Fetch a paginated slice of projects with an optional name filter.

        Executes a count query against the filtered result set first,
        then retrieves the requested page with OFFSET/LIMIT.

        :param int page: 1-based page number
        :param int page_size: Number of records per page
        :param str | None name: Optional case-insensitive substring
            to filter projects by name

        :return tuple[list[Project], int]: Projects on the requested page
            and the total number of matching records
        """
        query = select(Project)
        if name:
            query = query.where(Project.name.ilike(f"%{name}%"))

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

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        """
        Fetch a project by its primary key without loading related places.

        :param uuid.UUID project_id: Primary key of the project

        :return Project | None: The project entity, or None if not found
        """
        result = await self.session.execute(
            select(Project).where(Project.id == project_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id_with_places(self, project_id: uuid.UUID) -> Project | None:
        """
        Fetch a project by its primary key with places eagerly loaded.

        Uses selectinload to avoid the N+1 problem when accessing
        the places relationship on the returned entity.

        :param uuid.UUID project_id: Primary key of the project

        :return Project | None: The project entity with places loaded,
            or None if not found
        """
        result = await self.session.execute(
            select(Project)
            .options(selectinload(Project.places))
            .where(Project.id == project_id)
        )
        return result.scalar_one_or_none()

    async def create(self, project: Project) -> Project:
        """
        Persist a new project entity and return it with DB-generated fields.

        Flushes to obtain the generated primary key and timestamps without
        committing the transaction, then refreshes the instance from the DB.

        :param Project project: Transient project instance to persist

        :return Project: The persisted project with all DB-generated fields populated
        """
        self.session.add(project)
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def update(self, project: Project) -> Project:
        """
        Flush pending changes on a tracked project and refresh it from the DB.

        The caller is responsible for mutating the entity's fields before
        invoking this method.

        :param Project project: Tracked project instance with modified fields

        :return Project: The project with DB-confirmed field values
        """
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def delete(self, project: Project) -> None:
        """
        Delete a project entity and flush the change within the current transaction.

        Cascade rules on the ORM model handle the removal of associated places.

        :param Project project: Tracked project instance to delete

        :return None:
        """
        await self.session.delete(project)
        await self.session.flush()
