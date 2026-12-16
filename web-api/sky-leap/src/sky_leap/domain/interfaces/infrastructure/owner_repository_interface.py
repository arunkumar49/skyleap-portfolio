from abc import ABC, abstractmethod
from uuid import UUID

from sky_leap.domain.models.owner import Owner


class OwnerRepositoryInterface(ABC):

    @abstractmethod
    async def get_by_id(self, owner_id: UUID) -> Owner | None:
        """Return the Owner with this id, or None when it does not exist."""

    @abstractmethod
    async def get_by_email(self, email: str) -> Owner | None:
        """Return the Owner with this email, or None when it does not exist."""

    @abstractmethod
    async def insert(self, owner: Owner) -> None:
        """Create an owner, raising OwnerAlreadyExistsError for a duplicate ID."""

    @abstractmethod
    async def update_by_id(
        self, owner: Owner, *, omitted_fields: frozenset[str] = frozenset()
    ) -> None:
        """Save an existing owner, raising OwnerNotFoundError for a missing ID.

        Profile fields named in omitted_fields keep their stored values.
        """
