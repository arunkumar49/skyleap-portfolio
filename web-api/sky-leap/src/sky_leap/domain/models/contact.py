from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import UUID


class SenderRole(Enum):
    USER = "USER"
    ADMIN = "ADMIN"


@dataclass(frozen=True)
class ConversationSummary:
    user_id: str
    user_name: str
    last_message: str
    last_message_at: datetime
    last_sender: SenderRole
    unread_count: int
    inbox_pk: str = field(default="INBOX", init=False)
    sent_at: str = field(default="SUMMARY", init=False)


@dataclass(frozen=True)
class ConversationPage:
    conversations: list[ConversationSummary]
    next_cursor: str | None


class InvalidConversationCursorError(Exception):
    """The supplied cursor cannot identify an inbox page."""


@dataclass(frozen=True)
class ContactMessage:
    user_id: str
    sent_at: datetime
    message_id: UUID
    message: str
    sender: SenderRole
