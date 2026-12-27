from datetime import UTC, datetime
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError

from sky_leap.domain.interfaces.infrastructure.contact_repository_interface import (
    ContactRepositoryInterface,
)
from sky_leap.domain.models.contact import ContactMessage, ConversationPage, SenderRole


class ChatUnavailableError(Exception):
    """The message store could not be reached."""


class InvalidMessageError(Exception):
    """A stored message could not be decoded."""


class InvalidConversationError(Exception):
    """A stored conversation summary could not be decoded."""


class ContactService:
    def __init__(self, repo: ContactRepositoryInterface) -> None:
        self.repo = repo

    async def get_conversations(
        self, cursor: str | None, limit: int = 10
    ) -> ConversationPage:
        try:
            return await self.repo.get_conversations(cursor, limit)
        except (BotoCoreError, ClientError) as exc:
            raise ChatUnavailableError from exc
        except (TypeError, ValueError, KeyError) as exc:
            raise InvalidConversationError from exc

    async def get_messages(self, user_id: str) -> list[ContactMessage]:
        try:
            return await self.repo.get_messages(user_id)
        except (BotoCoreError, ClientError) as exc:
            raise ChatUnavailableError from exc
        except (TypeError, ValueError) as exc:
            raise InvalidMessageError from exc

    async def send_message(
        self, user_id: str, text: str, user_name: str | None = None
    ) -> ContactMessage:
        message = ContactMessage(
            user_id=user_id,
            sent_at=datetime.now(UTC),
            message_id=uuid4(),
            message=text,
            sender=SenderRole.USER,
        )
        try:
            await self.repo.send_message(message, user_name)
        except (BotoCoreError, ClientError) as exc:
            raise ChatUnavailableError from exc
        return message
