import pytest
from httpx import AsyncClient

from app.config import settings


class TestBasicAuth:
    async def test_request_without_credentials_returns_401(
        self, auth_http_client: AsyncClient
    ):
        response = await auth_http_client.get("/api/v1/projects")
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Basic"

    async def test_request_with_wrong_password_returns_401(
        self, auth_http_client: AsyncClient
    ):
        response = await auth_http_client.get(
            "/api/v1/projects",
            auth=(settings.basic_auth_username, "wrong_password"),
        )
        assert response.status_code == 401

    async def test_request_with_wrong_username_returns_401(
        self, auth_http_client: AsyncClient
    ):
        response = await auth_http_client.get(
            "/api/v1/projects",
            auth=("wrong_user", settings.basic_auth_password),
        )
        assert response.status_code == 401

    async def test_request_with_both_wrong_returns_401(
        self, auth_http_client: AsyncClient
    ):
        response = await auth_http_client.get(
            "/api/v1/projects",
            auth=("wrong_user", "wrong_password"),
        )
        assert response.status_code == 401

    async def test_request_with_valid_credentials_returns_200(
        self, auth_http_client: AsyncClient
    ):
        response = await auth_http_client.get(
            "/api/v1/projects",
            auth=(settings.basic_auth_username, settings.basic_auth_password),
        )
        assert response.status_code == 200

    async def test_auth_required_on_post(self, auth_http_client: AsyncClient):
        response = await auth_http_client.post("/api/v1/projects", json={"name": "X"})
        assert response.status_code == 401

    async def test_auth_required_on_places_endpoint(self, auth_http_client: AsyncClient):
        import uuid
        response = await auth_http_client.get(
            f"/api/v1/projects/{uuid.uuid4()}/places"
        )
        assert response.status_code == 401
