from uuid import UUID

from sky_leap.domain.exceptions import PortfolioNotFoundError
from sky_leap.domain.interfaces.infrastructure.portfolio_repository_interface import (
    PortfolioRepositoryInterface,
)
from sky_leap.domain.models.portfolio import PortfolioProfile


class PortfolioService:
    def __init__(self, repo: PortfolioRepositoryInterface, owner_id: UUID):
        self.repo = repo
        self.owner_id = owner_id

    def get_portfolio(self) -> PortfolioProfile:
        portfolio = self.repo.get_portfolio(self.owner_id)
        if portfolio is None:
            raise PortfolioNotFoundError()
        return portfolio
