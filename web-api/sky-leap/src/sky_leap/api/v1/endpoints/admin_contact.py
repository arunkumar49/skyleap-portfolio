from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from sky_leap.api.v1.endpoints.contact import ContactServiceDep, read_history
from sky_leap.auth import require_admin
from sky_leap.domain.models.contact import (
    ContactMessage,
    InvalidConversationCursorError,
)
from sky_leap.schema.contact import ConversationPageResponse
from sky_leap.services.contact_service import (
    ChatUnavailableError,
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
