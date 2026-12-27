from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from sky_leap.api.dependencies import get_contact_service
from sky_leap.auth import get_current_user
from sky_leap.domain.models.contact import ContactMessage
from sky_leap.schema.contact import SendMessageRequest
from sky_leap.services.contact_service import (
    ChatUnavailableError,
    ContactService,
    InvalidMessageError,
)

router = APIRouter(prefix="/contact", tags=["contact"])
ContactServiceDep = Annotated[ContactService, Depends(get_contact_service)]


async def read_history(
    user_id: str, service: ContactService, response: Response
) -> list[ContactMessage]:
    response.headers["Cache-Control"] = "no-store"
    try:
        return await service.get_messages(user_id)
    except ChatUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Chat unavailable") from exc
    except InvalidMessageError as exc:
        raise HTTPException(status_code=500, detail="Invalid message data") from exc


@router.get("/messages")
async def get_messages(
    user: Annotated[dict, Depends(get_current_user)],
    service: ContactServiceDep,
    response: Response,
) -> list[ContactMessage]:
    return await read_history(user["sub"], service, response)


@router.post("/messages", status_code=201)
async def send_message(
    body: SendMessageRequest,
    user: Annotated[dict, Depends(get_current_user)],
    service: ContactServiceDep,
) -> ContactMessage:
    name = user.get("name")
    user_name = name.strip() if isinstance(name, str) else None
    try:
        return await service.send_message(user["sub"], body.message, user_name or None)
    except ChatUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Chat unavailable") from exc
