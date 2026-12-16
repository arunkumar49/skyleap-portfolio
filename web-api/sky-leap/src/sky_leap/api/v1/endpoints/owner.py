from secrets import compare_digest
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sky_leap.api.dependencies import SettingsDep, get_owner_service
from sky_leap.domain.exceptions import (
    InvalidEmailError,
    InvalidProfileError,
    OwnerAlreadyExistsError,
    OwnerNotFoundError,
)
from sky_leap.schema.owner import (
    OwnerInsertRequest,
    OwnerResponse,
    OwnerUpdateRequest,
    omitted_profile_fields,
)
from sky_leap.services.owner_service import OwnerService

router = APIRouter(
    prefix="/owner",
    tags=["owner"]
)
owner_bearer = HTTPBearer(auto_error=False)


def require_owner_admin(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(owner_bearer)],
    settings: SettingsDep,
) -> None:
    configured_token = settings.owner_admin_token
    if configured_token and credentials and compare_digest(
        credentials.credentials.encode(), configured_token.get_secret_value().encode()
    ):
        return

    raise HTTPException(
        status_code=401,
        detail="Owner authorization required",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.get("/{owner_id}")
async def get_owner(
    owner_id: Annotated[UUID, Optional],
    service: Annotated[OwnerService, Depends(get_owner_service)]
) -> OwnerResponse:
    
    try:
        owner = await service.get_owner_details(owner_id)
        return OwnerResponse.from_domain(owner)
    except OwnerNotFoundError:
        raise HTTPException(status_code=404, detail="Owner not found")


@router.post("", status_code=201, dependencies=[Depends(require_owner_admin)])
async def insert_owner(
    request: OwnerInsertRequest,
    service: Annotated[OwnerService, Depends(get_owner_service)],
) -> OwnerResponse:
    try:
        owner = await service.insert(request.to_domain(request.owner_id))
    except OwnerAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Owner already exists") from None
    except (InvalidEmailError, InvalidProfileError):
        raise HTTPException(status_code=422, detail="Invalid owner details") from None
    return OwnerResponse.from_domain(owner)


@router.put("/{owner_id}", dependencies=[Depends(require_owner_admin)])
async def update_owner(
    owner_id: UUID,
    request: OwnerUpdateRequest,
    service: Annotated[OwnerService, Depends(get_owner_service)],
) -> OwnerResponse:
    try:
        owner = await service.update_by_id(
            request.to_domain(owner_id),
            omitted_fields=omitted_profile_fields(request.profile),
        )
    except OwnerNotFoundError:
        raise HTTPException(status_code=404, detail="Owner not found") from None
    except (InvalidEmailError, InvalidProfileError):
        raise HTTPException(status_code=422, detail="Invalid owner details") from None
    return OwnerResponse.from_domain(owner)
