from abc import ABC, abstractmethod
from datetime import datetime

from sky_leap.domain.models.contact import ContactMessage, ConversationPage


class ContactRepositoryInterface(ABC):
    @abstractmethod
    async def get_messages(self, user_id: str) -> list[ContactMessage]:
        """Return chat history for the given user."""

    @abstractmethod
    async def get_display_name(self, user_id: str) -> str | None:
        """Return the visitor's saved conversation name, if present."""

    @abstractmethod
    async def send_message(
        self,
        message: ContactMessage,
        user_name: str | None = None,
        *,
        last_seen_at: datetime | None = None,
    ) -> None:
        """Save the message and update its conversation summary atomically."""

    @abstractmethod
    async def get_conversations(
        self, cursor: str | None, limit: int = 10
    ) -> ConversationPage:
        """Return recent conversation summaries ordered by latest message."""

    @abstractmethod
    async def mark_as_read(self, user_id: str) -> None:
        """Reset the unread message count for the given conversation."""
