from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from sky_leap.domain.models.contact import SenderRole


class AdminReplyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=2000)


class SendMessageRequest(AdminReplyRequest):
    user_name: str | None = Field(default=None, min_length=1, max_length=100)


class DisplayNameResponse(BaseModel):
    user_name: str | None


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    user_name: str
    last_message: str
    last_message_at: datetime
    last_sender: SenderRole
    unread_count: int


class ConversationPageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conversations: list[ConversationResponse]
    next_cursor: str | None
