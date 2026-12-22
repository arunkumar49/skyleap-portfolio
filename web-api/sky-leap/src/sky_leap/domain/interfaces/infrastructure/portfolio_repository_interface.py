from abc import ABC, abstractmethod
from uuid import UUID

from sky_leap.domain.models.portfolio import PortfolioProfile


class PortfolioRepositoryInterface(ABC):
    @abstractmethod
    def get_portfolio(self, owner_id: UUID) -> PortfolioProfile | None:
        """Return the portfolio assembled from this owner's sections."""
