from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ExternalPlace:
    external_id: str
    name: str


class PlacesAPIClient(ABC):
    @abstractmethod
    async def get_place(self, external_id: str) -> ExternalPlace | None:
        """Fetch place by external ID. Returns None if not found."""
        ...
