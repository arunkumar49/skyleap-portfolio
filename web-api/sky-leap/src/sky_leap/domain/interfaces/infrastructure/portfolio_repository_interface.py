from abc import ABC, abstractmethod
from uuid import UUID

from sky_leap.domain.models.portfolio import PortfolioProfile, PortfolioSection, Section


class PortfolioRepositoryInterface(ABC):
    @abstractmethod
    def get_portfolio(self, owner_id: UUID) -> PortfolioProfile | None:
        """Return the portfolio assembled from this owner's sections."""

    @abstractmethod
    def get_section(self, user_id: UUID, section: Section) -> tuple[PortfolioSection, int] | None:
        """Return the validated section and its version, or None if absent."""
