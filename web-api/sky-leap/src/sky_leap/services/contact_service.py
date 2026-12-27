from botocore.exceptions import BotoCoreError, ClientError

from sky_leap.domain.interfaces.infrastructure.contact_repository_interface import (
    ContactRepositoryInterface,
)
from sky_leap.domain.models.contact import ContactMessage


class ChatUnavailableError(Exception):
    """The message store could not be reached."""


class InvalidMessageError(Exception):
    """A stored message could not be decoded."""


class ContactService:
    def __init__(self, repo: ContactRepositoryInterface) -> None:
        self.repo = repo

    async def get_messages(self, user_id: str) -> list[ContactMessage]:
        try:
            return await self.repo.get_messages(user_id)
        except (BotoCoreError, ClientError) as exc:
            raise ChatUnavailableError from exc
        except (TypeError, ValueError) as exc:
            raise InvalidMessageError from exc
