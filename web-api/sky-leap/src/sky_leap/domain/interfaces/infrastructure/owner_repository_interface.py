from abc import ABC, abstractmethod

from sky_leap.domain.models.owner import Owner


class OwnerRepositoryInterface(ABC):

    @abstractmethod
    async def get_by_id(self, owner_id: str) -> Owner | None:
        """Return the Owner with this id, or None when it does not exist."""

    @abstractmethod
    async def get_by_email(self, email: str) -> Owner | None:
        """Return the Owner with this email, or None when it does not exist."""