import httpx
from cachetools import TTLCache

from app.external.base import ExternalPlace, PlacesAPIClient

AIC_API_BASE = "https://api.artic.edu/api/v1"
_CACHE_TTL = 3600  # 1 hour
_CACHE_MAX_SIZE = 256


class ArtInstituteClient(PlacesAPIClient):
    _cache: TTLCache = TTLCache(maxsize=_CACHE_MAX_SIZE, ttl=_CACHE_TTL)

    async def get_place(self, external_id: str) -> ExternalPlace | None:
        """
        Fetch artwork details from the Art Institute of Chicago API by ID.

        Responses are cached in a class-level TTL cache (1 hour, 256 entries)
        to avoid redundant external calls. Both successful lookups and
        404 misses are cached to prevent hammering the API with invalid IDs.

        :param str external_id: Numeric artwork ID as a string

        :return ExternalPlace | None: Artwork data mapped to ExternalPlace,
            or None if the artwork does not exist
        """
        if external_id in self._cache:
            return self._cache[external_id]

        url = f"{AIC_API_BASE}/artworks/{external_id}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params={"fields": "id,title"})
            if response.status_code == 404:
                self._cache[external_id] = None
                return None
            response.raise_for_status()
            data = response.json()["data"]
            result = ExternalPlace(
                external_id=str(data["id"]),
                name=data["title"],
            )

        self._cache[external_id] = result
        return result
