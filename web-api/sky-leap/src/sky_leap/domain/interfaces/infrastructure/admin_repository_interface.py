from abc import abstractmethod
from uuid import UUID

from sky_leap.domain.interfaces.infrastructure.portfolio_repository_interface import (
    PortfolioRepositoryInterface,
)
from sky_leap.domain.models.portfolio import PortfolioSection, Section


class AdminRepositoryInterface(PortfolioRepositoryInterface):
    @abstractmethod
    def save_section(
        self, user_id: UUID, section: Section, data: PortfolioSection, expected_version: int | None
    ) -> int:
        """Save the section if its version matches and return the new version."""
