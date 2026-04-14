import uuid
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.external.base import ExternalPlace


@pytest.fixture
async def project(http_client: AsyncClient):
    resp = await http_client.post("/api/v1/projects", json={"name": "Test Project"})
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def place(http_client: AsyncClient, project: dict, mock_places_client: AsyncMock):
    mock_places_client.get_place.return_value = ExternalPlace(
        external_id="27992", name="A Sunday on La Grande Jatte"
    )
    resp = await http_client.post(
        f"/api/v1/projects/{project['id']}/places",
        json={"external_id": "27992"},
    )
    assert resp.status_code == 201
    return resp.json()


class TestListPlaces:
    async def test_returns_empty_paginated_response(self, http_client: AsyncClient, project: dict):
        response = await http_client.get(f"/api/v1/projects/{project['id']}/places")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["pages"] == 0

    async def test_returns_404_for_unknown_project(self, http_client: AsyncClient):
        response = await http_client.get(f"/api/v1/projects/{uuid.uuid4()}/places")
        assert response.status_code == 404

    async def test_returns_all_places(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.side_effect = [
            ExternalPlace(external_id="27992", name="A Sunday on La Grande Jatte"),
            ExternalPlace(external_id="28560", name="American Gothic"),
        ]
        await http_client.post(
            f"/api/v1/projects/{project['id']}/places", json={"external_id": "27992"}
        )
        await http_client.post(
            f"/api/v1/projects/{project['id']}/places", json={"external_id": "28560"}
        )

        response = await http_client.get(f"/api/v1/projects/{project['id']}/places")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    async def test_pagination_limits_items(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        for i in range(4):
            mock_places_client.get_place.return_value = ExternalPlace(
                external_id=str(i + 1), name=f"Artwork {i + 1}"
            )
            await http_client.post(
                f"/api/v1/projects/{project['id']}/places",
                json={"external_id": str(i + 1)},
            )

        response = await http_client.get(
            f"/api/v1/projects/{project['id']}/places?page=1&page_size=2"
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 4
        assert data["pages"] == 2

    async def test_filter_by_visited_true(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.side_effect = [
            ExternalPlace(external_id="1", name="Artwork 1"),
            ExternalPlace(external_id="2", name="Artwork 2"),
        ]
        add1 = await http_client.post(
            f"/api/v1/projects/{project['id']}/places", json={"external_id": "1"}
        )
        await http_client.post(
            f"/api/v1/projects/{project['id']}/places", json={"external_id": "2"}
        )
        # Mark first as visited
        await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{add1.json()['id']}",
            json={"visited": True},
        )

        response = await http_client.get(
            f"/api/v1/projects/{project['id']}/places?visited=true"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["visited"] is True

    async def test_filter_by_visited_false(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.side_effect = [
            ExternalPlace(external_id="1", name="Artwork 1"),
            ExternalPlace(external_id="2", name="Artwork 2"),
        ]
        add1 = await http_client.post(
            f"/api/v1/projects/{project['id']}/places", json={"external_id": "1"}
        )
        await http_client.post(
            f"/api/v1/projects/{project['id']}/places", json={"external_id": "2"}
        )
        await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{add1.json()['id']}",
            json={"visited": True},
        )

        response = await http_client.get(
            f"/api/v1/projects/{project['id']}/places?visited=false"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["visited"] is False

    async def test_invalid_page_size(self, http_client: AsyncClient, project: dict):
        response = await http_client.get(
            f"/api/v1/projects/{project['id']}/places?page_size=0"
        )
        assert response.status_code == 422


class TestAddPlace:
    async def test_adds_place_successfully(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="27992", name="A Sunday on La Grande Jatte"
        )
        response = await http_client.post(
            f"/api/v1/projects/{project['id']}/places",
            json={"external_id": "27992"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["external_id"] == "27992"
        assert data["name"] == "A Sunday on La Grande Jatte"
        assert data["visited"] is False
        assert data["notes"] is None
        assert data["project_id"] == project["id"]
        assert "id" in data

    async def test_stores_name_from_external_api(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="28560", name="American Gothic"
        )
        response = await http_client.post(
            f"/api/v1/projects/{project['id']}/places",
            json={"external_id": "28560"},
        )
        assert response.json()["name"] == "American Gothic"

    async def test_fails_if_external_place_not_found(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = None
        response = await http_client.post(
            f"/api/v1/projects/{project['id']}/places",
            json={"external_id": "99999999"},
        )
        assert response.status_code == 422

    async def test_fails_if_project_not_found(
        self, http_client: AsyncClient, mock_places_client: AsyncMock
    ):
        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="27992", name="A Sunday on La Grande Jatte"
        )
        response = await http_client.post(
            f"/api/v1/projects/{uuid.uuid4()}/places",
            json={"external_id": "27992"},
        )
        assert response.status_code == 404

    async def test_fails_with_non_numeric_external_id(
        self, http_client: AsyncClient, project: dict
    ):
        response = await http_client.post(
            f"/api/v1/projects/{project['id']}/places",
            json={"external_id": "not-a-number"},
        )
        assert response.status_code == 422

    async def test_fails_when_place_already_in_project(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock, place: dict
    ):
        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="27992", name="A Sunday on La Grande Jatte"
        )
        response = await http_client.post(
            f"/api/v1/projects/{project['id']}/places",
            json={"external_id": "27992"},
        )
        assert response.status_code == 409

    async def test_fails_when_place_limit_reached(
        self, http_client: AsyncClient, project: dict, mock_places_client: AsyncMock
    ):
        for i in range(10):
            mock_places_client.get_place.return_value = ExternalPlace(
                external_id=str(i + 1), name=f"Artwork {i + 1}"
            )
            resp = await http_client.post(
                f"/api/v1/projects/{project['id']}/places",
                json={"external_id": str(i + 1)},
            )
            assert resp.status_code == 201

        mock_places_client.get_place.return_value = ExternalPlace(
            external_id="99", name="Artwork 99"
        )
        response = await http_client.post(
            f"/api/v1/projects/{project['id']}/places",
            json={"external_id": "99"},
        )
        assert response.status_code == 409


class TestGetPlace:
    async def test_returns_place(
        self, http_client: AsyncClient, project: dict, place: dict
    ):
        response = await http_client.get(
            f"/api/v1/projects/{project['id']}/places/{place['id']}"
        )
        assert response.status_code == 200
        assert response.json()["id"] == place["id"]
        assert response.json()["name"] == place["name"]

    async def test_returns_404_for_unknown_place(
        self, http_client: AsyncClient, project: dict
    ):
        response = await http_client.get(
            f"/api/v1/projects/{project['id']}/places/{uuid.uuid4()}"
        )
        assert response.status_code == 404

    async def test_returns_404_for_unknown_project(
        self, http_client: AsyncClient, place: dict
    ):
        response = await http_client.get(
            f"/api/v1/projects/{uuid.uuid4()}/places/{place['id']}"
        )
        assert response.status_code == 404

    async def test_returns_404_when_place_belongs_to_other_project(
        self, http_client: AsyncClient, place: dict
    ):
        other_resp = await http_client.post("/api/v1/projects", json={"name": "Other"})
        other_id = other_resp.json()["id"]

        response = await http_client.get(
            f"/api/v1/projects/{other_id}/places/{place['id']}"
        )
        assert response.status_code == 404


class TestUpdatePlace:
    async def test_updates_notes(
        self, http_client: AsyncClient, project: dict, place: dict
    ):
        response = await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{place['id']}",
            json={"notes": "Visit on a weekday to avoid crowds"},
        )
        assert response.status_code == 200
        assert response.json()["notes"] == "Visit on a weekday to avoid crowds"

    async def test_marks_as_visited(
        self, http_client: AsyncClient, project: dict, place: dict
    ):
        response = await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{place['id']}",
            json={"visited": True},
        )
        assert response.status_code == 200
        assert response.json()["visited"] is True

    async def test_updates_both_notes_and_visited(
        self, http_client: AsyncClient, project: dict, place: dict
    ):
        response = await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{place['id']}",
            json={"notes": "Stunning painting", "visited": True},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["notes"] == "Stunning painting"
        assert data["visited"] is True

    async def test_unmarks_visited(
        self, http_client: AsyncClient, project: dict, place: dict
    ):
        await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{place['id']}",
            json={"visited": True},
        )
        response = await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{place['id']}",
            json={"visited": False},
        )
        assert response.status_code == 200
        assert response.json()["visited"] is False

    async def test_returns_404_for_unknown_place(
        self, http_client: AsyncClient, project: dict
    ):
        response = await http_client.patch(
            f"/api/v1/projects/{project['id']}/places/{uuid.uuid4()}",
            json={"notes": "Note"},
        )
        assert response.status_code == 404

    async def test_returns_404_for_unknown_project(
        self, http_client: AsyncClient, place: dict
    ):
        response = await http_client.patch(
            f"/api/v1/projects/{uuid.uuid4()}/places/{place['id']}",
            json={"notes": "Note"},
        )
        assert response.status_code == 404
