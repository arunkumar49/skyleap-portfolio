from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from enum import Enum


class SenderRole(Enum):
    USER = "USER"
    ADMIN = "ADMIN"

# One per user
@dataclass(frozen=True)
class ConversationSummary:
    user_id: str
    user_name: str
    last_message: str
    last_message_at: datetime
    last_sender: SenderRole
    unread_count: int


#One per message
@dataclass(frozen=True)
class ContactMessage:
    user_id: str
    sent_at: datetime
    message_id: UUID
    message: str
    sender: SenderRole