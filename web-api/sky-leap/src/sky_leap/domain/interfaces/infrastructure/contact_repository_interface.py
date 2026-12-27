from abc import ABC, abstractmethod
from typing import Any
from sky_leap.domain.models.contact import ContactMessage, ConversationSummary

class ContactRepositoryInterface(ABC):
    
    @abstractmethod
    async def get_messages(self, user_id: str) -> list[ContactMessage]:
        """Return chat history for the given user."""
    
    @abstractmethod
    async def send_message(self, message: ContactMessage, user_name: str | None = None) -> None:
        """Save the message and update its conversation summary atomically."""
        
    @abstractmethod
    async def get_conversations(self, cursor: str | None, limit: int = 10) -> list[ConversationSummary]:
        """Return recent conversation summaries ordered by latest message."""
        
    @abstractmethod
    async def mark_as_read(self, user_id: str) -> None:
        """Reset the unread message count for the given conversation."""