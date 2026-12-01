from typing import Annotated, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sky_leap.api.dependencies import get_owner_service
from sky_leap.domain.exceptions import OwnerNotFoundError
from sky_leap.schema.owner import OwnerResponse
from sky_leap.services.owner_service import OwnerService

router = APIRouter(
    prefix="/owner",
    tags=["owner"]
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