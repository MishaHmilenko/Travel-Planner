import uuid
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.external.base import ExternalPlace


@pytest.fixture
async def created_project(http_client: AsyncClient):
    resp = await http_client.post("/api/v1/projects", json={"name": "Test Project"})
    assert resp.status_code == 201
    return resp.json()


def paginated(items, total=None, page=1, page_size=20):
    """Helper to assert paginated response shape."""
    return {
        "items": items,
        "total": total if total is not None else len(items),
        "page": page,
        "page_size": page_size,
        "pages": -1,  # sentinel — checked separately when needed
    }


class TestListProjects:
    async def test_returns_empty_paginated_response(self, http_client: AsyncClient):
        response = await http_client.get("/api/v1/projects")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["pages"] == 0

    async def test_returns_all_projects(self, http_client: AsyncClient):
        await http_client.post("/api/v1/projects", json={"name": "Project A"})
        await http_client.post("/api/v1/projects", json={"name": "Project B"})

        response = await http_client.get("/api/v1/projects")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    async def test_pagination_limits_items(self, http_client: AsyncClient):
        for i in range(5):
            await http_client.post("/api/v1/projects", json={"name": f"Project {i}"})

        response = await http_client.get("/api/v1/projects?page=1&page_size=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5
        assert data["pages"] == 3

    async def test_pagination_second_page(self, http_client: AsyncClient):
        for i in range(5):
            await http_client.post("/api/v1/projects", json={"name": f"Project {i}"})

        response = await http_client.get("/api/v1/projects?page=2&page_size=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["page"] == 2

    async def test_pagination_last_page_partial(self, http_client: AsyncClient):
        for i in range(5):
            await http_client.post("/api/v1/projects", json={"name": f"Project {i}"})

        response = await http_client.get("/api/v1/projects?page=3&page_size=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1

    async def test_filter_by_name_exact(self, http_client: AsyncClient):
        await http_client.post("/api/v1/projects", json={"name": "Paris Art Tour"})
        await http_client.post("/api/v1/projects", json={"name": "Chicago Trip"})

        response = await http_client.get("/api/v1/projects?name=Paris Art Tour")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["name"] == "Paris Art Tour"

    async def test_filter_by_name_partial(self, http_client: AsyncClient):
        await http_client.post("/api/v1/projects", json={"name": "Paris Art Tour"})
        await http_client.post("/api/v1/projects", json={"name": "Paris Weekend"})
        await http_client.post("/api/v1/projects", json={"name": "Chicago Trip"})

        response = await http_client.get("/api/v1/projects?name=paris")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2

    async def test_filter_by_name_case_insensitive(self, http_client: AsyncClient):
        await http_client.post("/api/v1/projects", json={"name": "Art Tour"})

        response = await http_client.get("/api/v1/projects?name=ART TOUR")
        assert response.status_code == 200
        assert response.json()["total"] == 1

    async def test_filter_by_name_no_match(self, http_client: AsyncClient):
        await http_client.post("/api/v1/projects", json={"name": "Art Tour"})

        response = await http_client.get("/api/v1/projects?name=nonexistent")
        assert response.status_code == 200
        assert response.json()["total"] == 0

    async def test_invalid_page_size(self, http_client: AsyncClient):
        response = await http_client.get("/api/v1/projects?page_size=0")
        assert response.status_code == 422

    async def test_page_size_above_max(self, http_client: AsyncClient):
        response = await http_client.get("/api/v1/projects?page_size=101")
        assert response.status_code == 422


class TestCreateProject:
    async def test_creates_with_name_only(self, http_client: AsyncClient):
        response = await http_client.post("/api/v1/projects", json={"name": "Trip to Chicago"})
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Trip to Chicago"
        assert data["description"] is None
        assert data["start_date"] is None
        assert "id" in data
        assert data["places"] == []

    async def test_creates_with_all_fields(self, http_client: AsyncClient):
        response = await http_client.post(
            "/api/v1/projects",
            json={
                "name": "Art Tour",
                "description": "Visiting great museums",
                "start_date": "2025-06-01",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Art Tour"
        assert data["description"] == "Visiting great museums"
        assert data["start_date"] == "2025-06-01"

    async def test_creates_with_places(
        self, http_client: AsyncClient, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="27992", name="A Sunday on La Grande Jatte"
        )
        response = await http_client.post(
            "/api/v1/projects",
            json={"name": "Art Tour", "places": [{"external_id": "27992"}]},
        )
        assert response.status_code == 201
        data = response.json()
        assert len(data["places"]) == 1
        assert data["places"][0]["name"] == "A Sunday on La Grande Jatte"
        assert data["places"][0]["external_id"] == "27992"
        assert data["places"][0]["visited"] is False

    async def test_creates_with_multiple_places(
        self, http_client: AsyncClient, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.side_effect = [
            ExternalPlace(external_id="27992", name="A Sunday on La Grande Jatte"),
            ExternalPlace(external_id="28560", name="American Gothic"),
        ]
        response = await http_client.post(
            "/api/v1/projects",
            json={
                "name": "Art Tour",
                "places": [{"external_id": "27992"}, {"external_id": "28560"}],
            },
        )
        assert response.status_code == 201
        assert len(response.json()["places"]) == 2

    async def test_fails_if_external_place_not_found(
        self, http_client: AsyncClient, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = None
        response = await http_client.post(
            "/api/v1/projects",
            json={"name": "Art Tour", "places": [{"external_id": "99999999"}]},
        )
        assert response.status_code == 422

    async def test_fails_without_name(self, http_client: AsyncClient):
        response = await http_client.post("/api/v1/projects", json={})
        assert response.status_code == 422

    async def test_fails_with_non_numeric_external_id(self, http_client: AsyncClient):
        response = await http_client.post(
            "/api/v1/projects",
            json={"name": "Art Tour", "places": [{"external_id": "not-a-number"}]},
        )
        assert response.status_code == 422

    async def test_fails_with_more_than_10_places(
        self, http_client: AsyncClient, mock_places_client: AsyncMock
    ):
        places = [{"external_id": str(i)} for i in range(1, 12)]  # 11 places
        response = await http_client.post(
            "/api/v1/projects",
            json={"name": "Art Tour", "places": places},
        )
        assert response.status_code == 422

    async def test_fails_with_duplicate_external_ids_in_batch(
        self, http_client: AsyncClient
    ):
        response = await http_client.post(
            "/api/v1/projects",
            json={
                "name": "Art Tour",
                "places": [{"external_id": "27992"}, {"external_id": "27992"}],
            },
        )
        assert response.status_code == 422


class TestGetProject:
    async def test_returns_project_with_places_field(
        self, http_client: AsyncClient, created_project: dict
    ):
        response = await http_client.get(f"/api/v1/projects/{created_project['id']}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == created_project["id"]
        assert data["name"] == created_project["name"]
        assert "places" in data

    async def test_returns_404_for_unknown_id(self, http_client: AsyncClient):
        response = await http_client.get(f"/api/v1/projects/{uuid.uuid4()}")
        assert response.status_code == 404


class TestUpdateProject:
    async def test_updates_name(self, http_client: AsyncClient, created_project: dict):
        response = await http_client.patch(
            f"/api/v1/projects/{created_project['id']}", json={"name": "New Name"}
        )
        assert response.status_code == 200
        assert response.json()["name"] == "New Name"

    async def test_updates_description(self, http_client: AsyncClient, created_project: dict):
        response = await http_client.patch(
            f"/api/v1/projects/{created_project['id']}",
            json={"description": "Updated description"},
        )
        assert response.status_code == 200
        assert response.json()["description"] == "Updated description"

    async def test_updates_start_date(self, http_client: AsyncClient, created_project: dict):
        response = await http_client.patch(
            f"/api/v1/projects/{created_project['id']}", json={"start_date": "2025-01-01"}
        )
        assert response.status_code == 200
        assert response.json()["start_date"] == "2025-01-01"

    async def test_partial_update_preserves_other_fields(self, http_client: AsyncClient):
        create_resp = await http_client.post(
            "/api/v1/projects",
            json={"name": "Original", "description": "Keep this"},
        )
        project_id = create_resp.json()["id"]

        response = await http_client.patch(
            f"/api/v1/projects/{project_id}", json={"name": "Updated"}
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Updated"
        assert response.json()["description"] == "Keep this"

    async def test_returns_404_for_unknown_id(self, http_client: AsyncClient):
        response = await http_client.patch(
            f"/api/v1/projects/{uuid.uuid4()}", json={"name": "X"}
        )
        assert response.status_code == 404


class TestDeleteProject:
    async def test_deletes_project(self, http_client: AsyncClient, created_project: dict):
        response = await http_client.delete(f"/api/v1/projects/{created_project['id']}")
        assert response.status_code == 204

        get_resp = await http_client.get(f"/api/v1/projects/{created_project['id']}")
        assert get_resp.status_code == 404

    async def test_returns_404_for_unknown_id(self, http_client: AsyncClient):
        response = await http_client.delete(f"/api/v1/projects/{uuid.uuid4()}")
        assert response.status_code == 404

    async def test_fails_if_project_has_visited_place(
        self, http_client: AsyncClient, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="27992", name="A Sunday on La Grande Jatte"
        )
        create_resp = await http_client.post("/api/v1/projects", json={"name": "Art Tour"})
        project_id = create_resp.json()["id"]

        add_resp = await http_client.post(
            f"/api/v1/projects/{project_id}/places",
            json={"external_id": "27992"},
        )
        place_id = add_resp.json()["id"]

        await http_client.patch(
            f"/api/v1/projects/{project_id}/places/{place_id}",
            json={"visited": True},
        )

        response = await http_client.delete(f"/api/v1/projects/{project_id}")
        assert response.status_code == 409

    async def test_deletes_project_with_unvisited_places(
        self, http_client: AsyncClient, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="27992", name="A Sunday on La Grande Jatte"
        )
        create_resp = await http_client.post("/api/v1/projects", json={"name": "Art Tour"})
        project_id = create_resp.json()["id"]

        await http_client.post(
            f"/api/v1/projects/{project_id}/places",
            json={"external_id": "27992"},
        )

        response = await http_client.delete(f"/api/v1/projects/{project_id}")
        assert response.status_code == 204
