from fastapi import APIRouter, Depends, Response

from sky_leap.api.v1.endpoints.contact import ContactServiceDep, read_history
from sky_leap.auth import require_admin
from sky_leap.domain.models.contact import ContactMessage

router = APIRouter(
    prefix="/admin/contact", tags=["admin"], dependencies=[Depends(require_admin)]
)


@router.get("/messages/{user_id}")
async def get_messages(
    user_id: str, service: ContactServiceDep, response: Response
) -> list[ContactMessage]:
    return await read_history(user_id, service, response)
