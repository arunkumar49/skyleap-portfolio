from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import AwareDatetime

from sky_leap.api.v1.endpoints.contact import ContactServiceDep, read_history
from sky_leap.auth import require_admin
from sky_leap.domain.models.contact import (
    ContactMessage,
    InvalidConversationCursorError,
)
from sky_leap.schema.contact import AdminReplyRequest, ConversationPageResponse
from sky_leap.services.contact_service import (
    ChatUnavailableError,
    ConversationConflictError,
    ConversationNotFoundError,
    InvalidConversationError,
)

router = APIRouter(
    prefix="/admin/contact", tags=["admin"], dependencies=[Depends(require_admin)]
)


@router.get("/conversations")
async def get_conversations(
    service: ContactServiceDep,
    response: Response,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> ConversationPageResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        page = await service.get_conversations(cursor, limit)
    except InvalidConversationCursorError as exc:
        raise HTTPException(
            status_code=400, detail="Invalid conversation cursor"
        ) from exc
    except InvalidConversationError as exc:
        raise HTTPException(
            status_code=500, detail="Invalid conversation data"
        ) from exc
    except ChatUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Chat unavailable") from exc
    return ConversationPageResponse.model_validate(page)


@router.get("/messages/{user_id}")
async def get_messages(
    user_id: str, service: ContactServiceDep, response: Response
) -> list[ContactMessage]:
    return await read_history(user_id, service, response)


@router.post("/messages/{user_id}", status_code=201)
async def reply_to_user(
    user_id: str,
    body: AdminReplyRequest,
    service: ContactServiceDep,
    last_seen_at: AwareDatetime | None = None,
) -> ContactMessage:
    try:
        return await service.reply_to_user(user_id, body.message, last_seen_at)
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc
    except ConversationConflictError as exc:
        raise HTTPException(
            status_code=409, detail="Refresh the conversation before replying"
        ) from exc
    except ChatUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Chat unavailable") from exc
