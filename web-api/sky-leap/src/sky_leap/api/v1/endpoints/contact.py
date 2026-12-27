from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from sky_leap.api.dependencies import get_contact_service
from sky_leap.auth import get_current_user
from sky_leap.domain.models.contact import ContactMessage
from sky_leap.schema.contact import DisplayNameResponse, SendMessageRequest
from sky_leap.services.contact_service import (
    ChatUnavailableError,
    ContactService,
    InvalidDisplayNameError,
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


def _profile_name(user: dict) -> str | None:
    name = user.get("name")
    if isinstance(name, str) and name.strip():
        return name.strip()
    parts = (user.get("given_name"), user.get("family_name"))
    return (
        " ".join(
            part.strip() for part in parts if isinstance(part, str) and part.strip()
        )
        or None
    )


@router.get("/display-name")
async def get_display_name(
    user: Annotated[dict, Depends(get_current_user)],
    service: ContactServiceDep,
    response: Response,
) -> DisplayNameResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        name = await service.get_display_name(user["sub"], _profile_name(user))
    except ChatUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Chat unavailable") from exc
    return DisplayNameResponse(user_name=name)


@router.post("/messages", status_code=201)
async def send_message(
    body: SendMessageRequest,
    user: Annotated[dict, Depends(get_current_user)],
    service: ContactServiceDep,
) -> ContactMessage:
    try:
        return await service.send_message(
            user["sub"], body.message, body.user_name, profile_name=_profile_name(user)
        )
    except InvalidDisplayNameError as exc:
        raise HTTPException(
            status_code=422, detail="Enter your full name to send a message"
        ) from exc
    except ChatUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Chat unavailable") from exc
