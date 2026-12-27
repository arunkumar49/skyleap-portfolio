import re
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


class InvalidDisplayNameError(Exception):
    """A visitor must provide a display name before sending."""


def _display_name(value: object, user_id: str) -> str | None:
    if not isinstance(value, str):
        return None
    name = value.strip()
    if not name or len(name) > 100 or name == user_id:
        return None
    if re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", name):
        return None
    return name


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

    async def get_display_name(
        self, user_id: str, profile_name: str | None
    ) -> str | None:
        name = _display_name(profile_name, user_id)
        if name:
            return name
        try:
            saved = await self.repo.get_display_name(user_id)
        except (BotoCoreError, ClientError) as exc:
            raise ChatUnavailableError from exc
        return _display_name(saved, user_id)

    async def send_message(
        self,
        user_id: str,
        text: str,
        user_name: str | None = None,
        *,
        profile_name: str | None = None,
    ) -> ContactMessage:
        name = _display_name(profile_name, user_id)
        if not name and user_name is not None:
            name = _display_name(user_name, user_id)
        elif not name:
            name = await self.get_display_name(user_id, None)
        if not name:
            raise InvalidDisplayNameError
        message = ContactMessage(
            user_id=user_id,
            sent_at=datetime.now(UTC),
            message_id=uuid4(),
            message=text,
            sender=SenderRole.USER,
        )
        try:
            await self.repo.send_message(message, name)
        except (BotoCoreError, ClientError) as exc:
            raise ChatUnavailableError from exc
        return message
