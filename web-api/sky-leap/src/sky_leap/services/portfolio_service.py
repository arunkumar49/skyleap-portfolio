from uuid import UUID

from sky_leap.domain.exceptions import PortfolioNotFoundError
from sky_leap.domain.interfaces.infrastructure.portfolio_repository_interface import (
    PortfolioRepositoryInterface,
)
from sky_leap.domain.models.portfolio import PortfolioProfile, PortfolioSection, Section


class PortfolioService:
    def __init__(self, repo: PortfolioRepositoryInterface, owner_id: UUID):
        self.repo = repo
        self.owner_id = owner_id

    def get_portfolio(self) -> PortfolioProfile:
        portfolio = self.repo.get_portfolio(self.owner_id)
        if portfolio is None:
            raise PortfolioNotFoundError()
        return portfolio

    def get_section(self, section: Section) -> PortfolioSection:
        result = self.repo.get_section(self.owner_id, section)
        if result is None:
            raise PortfolioNotFoundError()
        data, _ = result
        return data
