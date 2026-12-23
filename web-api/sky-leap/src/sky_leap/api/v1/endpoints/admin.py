import re
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response

from sky_leap.api.dependencies import get_admin_service
from sky_leap.auth import require_admin
from sky_leap.domain.exceptions import (
    InvalidPortfolioError,
    PortfolioNotFoundError,
    PortfolioUnavailableError,
    PortfolioVersionConflictError,
)
from sky_leap.domain.models.portfolio import PortfolioSection, Section
from sky_leap.services.admin_service import AdminService

router = APIRouter(
    prefix="/admin/portfolio", tags=["admin"], dependencies=[Depends(require_admin)]
)
AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]


@router.get("/access")
def get_admin_access(response: Response) -> dict[str, bool]:
    response.headers["Cache-Control"] = "no-store"
    return {"allowed": True}


@router.get("/{section}")
def get_section(
    section: Section, response: Response, service: AdminServiceDep
) -> PortfolioSection:
    try:
        data, version = service.get_section(section)
    except PortfolioNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail=f"{section.capitalize()} not found"
        ) from exc
    except InvalidPortfolioError as exc:
        raise HTTPException(status_code=500, detail=f"Invalid {section} data") from exc
    except PortfolioUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Portfolio unavailable") from exc
    response.headers["ETag"] = f'"{version}"'
    response.headers["Cache-Control"] = "no-store"
    return data


@router.put("/{section}", responses={201: {"description": "Section created"}})
def save_section(
    section: Section,
    payload: dict,
    response: Response,
    service: AdminServiceDep,
    if_match: Annotated[str | None, Header()] = None,
    if_none_match: Annotated[str | None, Header()] = None,
) -> PortfolioSection:
    if if_match is None and if_none_match is None:
        raise HTTPException(
            status_code=428,
            detail="A section version or creation precondition is required",
        )
    if if_none_match == "*" and if_match is None:
        expected_version = None
    elif (
        if_none_match is None
        and if_match
        and re.fullmatch(r'"(?:0|[1-9][0-9]{0,37})"', if_match)
    ):
        expected_version = int(if_match[1:-1])
    else:
        raise HTTPException(status_code=400, detail="Invalid section precondition")

    try:
        data, _ = service.save_section(section, payload, expected_version)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid {section} data") from exc
    except PortfolioVersionConflictError as exc:
        raise HTTPException(
            status_code=412, detail="The section changed since it was loaded"
        ) from exc
    except PortfolioUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Portfolio unavailable") from exc

    response.status_code = 201 if expected_version is None else 200
    return data
