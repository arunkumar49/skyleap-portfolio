from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from sky_leap.api.dependencies import get_portfolio_service
from sky_leap.domain.exceptions import (
    InvalidPortfolioError,
    PortfolioNotFoundError,
    PortfolioUnavailableError,
)
from sky_leap.schema.portfolio import PortfolioResponse
from sky_leap.services.portfolio_service import PortfolioService

router = APIRouter(tags=["portfolio"])


@router.get("/portfolio")
def get_portfolio(
    service: Annotated[PortfolioService, Depends(get_portfolio_service)],
) -> PortfolioResponse:
    try:
        return PortfolioResponse.from_domain(service.get_portfolio())
    except PortfolioNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Portfolio not found") from exc
    except InvalidPortfolioError as exc:
        raise HTTPException(status_code=500, detail="Invalid portfolio data") from exc
    except PortfolioUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Portfolio unavailable") from exc
