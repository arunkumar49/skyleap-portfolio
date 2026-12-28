import asyncio
import base64
import json
from dataclasses import asdict, fields
from datetime import UTC, datetime
from uuid import UUID

from boto3.dynamodb.conditions import Attr, Key
from boto3.resources.base import ServiceResource
from botocore.exceptions import BotoCoreError, ClientError
from pydantic import TypeAdapter

from sky_leap.domain.exceptions import (
    InvalidEmailError,
    InvalidPortfolioError,
    InvalidProfileError,
    OwnerAlreadyExistsError,
    OwnerNotFoundError,
    PortfolioUnavailableError,
    PortfolioVersionConflictError,
)
from sky_leap.domain.interfaces.infrastructure.admin_repository_interface import (
    AdminRepositoryInterface,
)
from sky_leap.domain.interfaces.infrastructure.contact_repository_interface import (
    ContactRepositoryInterface,
)
from sky_leap.domain.interfaces.infrastructure.owner_repository_interface import (
    OwnerRepositoryInterface,
)
from sky_leap.domain.models.contact import (
    ContactMessage,
    ConversationPage,
    ConversationSummary,
    InvalidConversationCursorError,
    SenderRole,
)
from sky_leap.domain.models.owner import (
    Education,
    Email,
    Experience,
    ExperienceEntry,
    Links,
    Owner,
    Profile,
    SkillCategory,
    WritingPost,
)
from sky_leap.domain.models.portfolio import PortfolioProfile, PortfolioSection, Section
from sky_leap.schema.admin import SECTION_ADAPTERS


def _to_owner(item: dict) -> Owner:
    """Map a stored DynamoDB item to the Owner aggregate."""
    profile = item["profile"]
    return Owner(
        owner_id=UUID(item["id"]),
        first_name=item["first_name"],
        last_name=item["last_name"],
        email=Email(item["email"]),
        profile=Profile(
            headline=profile["headline"],
            public_email=profile.get("public_email"),
            portrait_url=profile.get("portrait_url"),
            resume_url=profile.get("resume_url"),
            about_secondary=profile.get("about_secondary"),
            writing=tuple(WritingPost(**post) for post in profile.get("writing") or []),
            bio=profile["bio"],
            role=profile["role"],
            company=profile["company"],
            open_to=profile["open_to"],
            education=Education(**profile["education"]),
            experience=Experience(**profile["experience"]),
            experience_history=tuple(
                ExperienceEntry(**entry) for entry in profile.get("experience_history", [])
            ),
            languages=tuple(profile["languages"]),
            skills=tuple(
                SkillCategory(category=s["category"], skills=tuple(s["skills"]))
                for s in profile["skills"]
            ),
            # Items saved before these fields existed lack them.
            location=profile.get("location", ""),
            timezone=profile.get("timezone", ""),
            focus_areas=tuple(profile.get("focus_areas", [])),
            links=Links(**profile.get("links", {})),
        ),
    )


def _to_item(owner: Owner) -> dict:
    """Map the Owner aggregate to the stored DynamoDB item."""
    profile = owner.profile
    return {
        "id": str(owner.owner_id),
        "first_name": owner.first_name,
        "last_name": owner.last_name,
        "email": owner.email.value,
        "profile": {
            "headline": profile.headline,
            "public_email": profile.public_email,
            "portrait_url": profile.portrait_url,
            "resume_url": profile.resume_url,
            "about_secondary": profile.about_secondary,
            "writing": [asdict(post) for post in profile.writing],
            "bio": profile.bio,
            "role": profile.role,
            "company": profile.company,
            "open_to": profile.open_to,
            "education": {
                "college": profile.education.college,
                "course": profile.education.course,
                "stream": profile.education.stream,
            },
            "experience": {
                "period": profile.experience.period,
                "summary": profile.experience.summary,
            },
            "languages": list(profile.languages),
            "experience_history": [
                {
                    "start_date": entry.start_date,
                    "end_date": entry.end_date,
                    "job_title": entry.job_title,
                    "company": entry.company,
                    "description": entry.description,
                }
                for entry in profile.experience_history
            ],
            "skills": [
                {"category": skill.category, "skills": list(skill.skills)}
                for skill in profile.skills
            ],
            "location": profile.location,
            "timezone": profile.timezone,
            "focus_areas": list(profile.focus_areas),
            "links": {"linkedin": profile.links.linkedin, "github": profile.links.github},
        },
    }


def _to_contact_message(item: dict) -> ContactMessage:
    for field in ("user_id", "sent_at", "message_id", "message", "sender"):
        if not isinstance(item.get(field), str):
            raise TypeError(field)
    return ContactMessage(
        user_id=item["user_id"],
        sent_at=datetime.fromisoformat(item["sent_at"]),
        message_id=UUID(item["message_id"]),
        message=item["message"],
        sender=SenderRole(item["sender"]),
    )


_summary = TypeAdapter(ConversationSummary)


def _to_summary(item: dict) -> ConversationSummary:
    if (
        item.get("sent_at") != ConversationSummary.sent_at
        or item.get("inbox_pk") != ConversationSummary.inbox_pk
    ):
        raise ValueError("Unexpected inbox item")
    name = item.get("user_name") or ""
    if not isinstance(name, str):
        raise TypeError("user_name")
    summary = _summary.validate_python(
        {**item, "user_name": name.strip() or item.get("user_id")}
    )
    if not summary.user_id or summary.unread_count < 0:
        raise ValueError("Invalid conversation summary")
    return summary


def _encode_cursor(key: dict) -> str:
    data = json.dumps(key, sort_keys=True, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(data).decode()


def _decode_cursor(cursor: str) -> dict:
    if not cursor or len(cursor) > 4096:
        raise InvalidConversationCursorError
    try:
        key = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
        if (
            not isinstance(key, dict)
            or key.keys() != {"user_id", "sent_at", "inbox_pk", "last_message_at"}
            or not all(isinstance(value, str) and value for value in key.values())
            or key["sent_at"] != ConversationSummary.sent_at
            or key["inbox_pk"] != ConversationSummary.inbox_pk
            or len(key["user_id"].encode()) > 2048
            or len(key["last_message_at"].encode()) > 1024
            or _encode_cursor(key) != cursor
        ):
            raise InvalidConversationCursorError
        datetime.fromisoformat(key["last_message_at"])
    except (ValueError, RecursionError) as exc:
        raise InvalidConversationCursorError from exc
    return key


_portfolio = TypeAdapter(PortfolioProfile)
_sections = {field.name for field in fields(PortfolioProfile)}


class DynamoDb(OwnerRepositoryInterface, AdminRepositoryInterface, ContactRepositoryInterface):

    def __init__(self, resource: ServiceResource, table_name: str) -> None:
        self.db = resource
        self.table_name = table_name

    def get_section(self, user_id: UUID, section: Section) -> tuple[PortfolioSection, int] | None:
        section = Section(section)
        adapter = SECTION_ADAPTERS[section]
        try:
            table = self.db.Table(self.table_name)  # type: ignore
            response = table.get_item(
                Key={"id": str(user_id), "section": section.value},
                ConsistentRead=True,
            )
        except (BotoCoreError, ClientError) as exc:
            raise PortfolioUnavailableError() from exc

        item = response.get("Item")
        if item is None:
            return None
        try:
            version = int(item.get("version", 0))
            return adapter.validate_python(item.get("data")), version
        except (ValueError, InvalidEmailError, InvalidProfileError) as exc:
            raise InvalidPortfolioError() from exc

    def save_section(
        self, user_id: UUID, section: Section, data: PortfolioSection, expected_version: int | None
    ) -> int:
        version = (expected_version or 0) + 1
        names = {"#data": "data", "#version": "version"}
        values = {
            ":data": SECTION_ADAPTERS[section].dump_python(data, mode="json"),
            ":version": version,
        }
        if expected_version is None:
            names["#id"] = "id"
            condition = "attribute_not_exists(#id)"
        elif expected_version == 0:
            names["#id"] = "id"
            condition = "attribute_exists(#id) AND attribute_not_exists(#version)"
        else:
            condition = "#version = :expected"
            values[":expected"] = expected_version
        try:
            table = self.db.Table(self.table_name)  # type: ignore
            table.update_item(
                Key={"id": str(user_id), "section": section.value},
                UpdateExpression="SET #data = :data, #version = :version",
                ConditionExpression=condition,
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=values,
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise PortfolioVersionConflictError() from exc
            raise PortfolioUnavailableError() from exc
        except BotoCoreError as exc:
            raise PortfolioUnavailableError() from exc
        return version

    def get_portfolio(self, owner_id: UUID) -> PortfolioProfile | None:
        table = self.db.Table(self.table_name)  # type: ignore
        params = {
            "KeyConditionExpression": "#id = :id",
            "ExpressionAttributeNames": {"#id": "id"},
            "ExpressionAttributeValues": {":id": str(owner_id)},
            "ConsistentRead": True,
        }
        sections = {}
        try:
            while True:
                page = table.query(**params)
                for item in page["Items"]:
                    section = item["section"]
                    if section in _sections:
                        if not isinstance(item.get("data"), dict):
                            raise InvalidPortfolioError()
                        sections[section] = item["data"]
                if not page.get("LastEvaluatedKey"):
                    break
                params["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        except (BotoCoreError, ClientError) as exc:
            raise PortfolioUnavailableError() from exc

        if not sections:
            return None
        try:
            return _portfolio.validate_python(sections)
        except (ValueError, InvalidEmailError, InvalidProfileError) as exc:
            raise InvalidPortfolioError() from exc

    async def get_by_id(self, owner_id: UUID) -> Owner | None:
        table = self.db.Table(self.table_name)  # type: ignore

        try:
            response = table.get_item(
                Key={
                    "id": str(owner_id)
                },
                ConsistentRead=True,
            )
        except ClientError as err:
            raise err

        item = response.get("Item")
        if item is None:
            return None
        return _to_owner(item)


    async def get_by_email(self, email: str) -> Owner | None:
        return await super().get_by_email(email)

    async def insert(self, owner: Owner) -> None:
        table = self.db.Table(self.table_name)  # type: ignore
        try:
            table.put_item(
                Item=_to_item(owner),
                ConditionExpression=Attr("id").not_exists(),
            )
        except table.meta.client.exceptions.ConditionalCheckFailedException as exc:
            raise OwnerAlreadyExistsError(owner.owner_id) from exc

    async def update_by_id(
        self, owner: Owner, *, omitted_fields: frozenset[str] = frozenset()
    ) -> None:
        table = self.db.Table(self.table_name)  # type: ignore
        item = _to_item(owner)
        names = {
            "#first_name": "first_name",
            "#last_name": "last_name",
            "#email": "email",
            "#profile": "profile",
        }
        values = {
            ":first_name": item["first_name"],
            ":last_name": item["last_name"],
            ":email": item["email"],
        }
        assignments = [
            "#first_name = :first_name",
            "#last_name = :last_name",
            "#email = :email",
        ]
        for field, value in item["profile"].items():
            if field in omitted_fields:
                continue
            field_alias = f"#profile_{field}"
            value_alias = f":profile_{field}"
            names[field_alias] = field
            values[value_alias] = value
            assignments.append(f"#profile.{field_alias} = {value_alias}")

        try:
            table.update_item(
                Key={"id": item["id"]},
                ConditionExpression=Attr("id").exists(),
                UpdateExpression="SET " + ", ".join(assignments),
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=values,
            )
        except table.meta.client.exceptions.ConditionalCheckFailedException as exc:
            raise OwnerNotFoundError(owner.owner_id) from exc

    async def get_messages(self, user_id: str) -> list[ContactMessage]:
        """Return the user's chat history in sort key order."""
        return await asyncio.to_thread(self._query_messages, user_id)

    def _query_messages(self, user_id: str) -> list[ContactMessage]:
        table = self.db.Table(self.table_name)  # type: ignore
        query = {
            "KeyConditionExpression": Key("user_id").eq(user_id)
            & Key("sent_at").lt(ConversationSummary.sent_at)
        }
        messages: list[ContactMessage] = []

        while True:
            response = table.query(**query)
            messages.extend(_to_contact_message(item) for item in response["Items"])
            last_key = response.get("LastEvaluatedKey")
            if not last_key:
                return messages
            query["ExclusiveStartKey"] = last_key

    async def get_display_name(self, user_id: str) -> str | None:
        table = self.db.Table(self.table_name)  # type: ignore
        response = await asyncio.to_thread(
            table.get_item,
            Key={"user_id": user_id, "sent_at": ConversationSummary.sent_at},
            ProjectionExpression="user_name",
            ConsistentRead=True,
        )
        return response.get("Item", {}).get("user_name")

    async def send_message(
        self,
        message: ContactMessage,
        user_name: str | None = None,
        *,
        last_seen_at: datetime | None = None,
    ) -> None:
        await asyncio.to_thread(self._write_message, message, user_name, last_seen_at)

    def _write_message(
        self,
        message: ContactMessage,
        user_name: str | None,
        last_seen_at: datetime | None,
    ) -> None:
        timestamp = message.sent_at.isoformat(timespec="microseconds").replace(
            "+00:00", "Z"
        )
        put = {
            "TableName": self.table_name,
            "Item": {
                "user_id": message.user_id,
                "sent_at": timestamp,
                "message_id": str(message.message_id),
                "message": message.message,
                "sender": message.sender.value,
            },
            "ConditionExpression": "attribute_not_exists(user_id)",
        }
        values: dict[str, str | int] = {
            ":text": message.message,
            ":at": timestamp,
            ":sender": message.sender.value,
        }
        preview = "last_message = :text, last_message_at = :at, last_sender = :sender"
        if message.sender is SenderRole.ADMIN:
            condition = "attribute_exists(user_id) AND last_message_at < :at"
            if last_seen_at is not None:
                seen = last_seen_at.astimezone(UTC)
                values[":seen"] = seen.isoformat(timespec="microseconds").replace(
                    "+00:00", "Z"
                )
                if seen.microsecond:
                    condition += " AND last_message_at = :seen"
                else:
                    condition += (
                        " AND (last_message_at = :seen OR last_message_at = :seconds)"
                    )
                    values[":seconds"] = seen.isoformat().replace("+00:00", "Z")
            expression = f"SET {preview}, unread_count = :zero"
            values[":zero"] = 0
        else:
            if not user_name:
                raise ValueError("Visitor name required")
            condition = "attribute_not_exists(last_message_at) OR last_message_at < :at"
            expression = f"SET inbox_pk = :inbox, user_name = :name, {preview} ADD unread_count :one"
            values.update(
                {":inbox": ConversationSummary.inbox_pk, ":name": user_name, ":one": 1}
            )
        update = {
            "TableName": self.table_name,
            "Key": {"user_id": message.user_id, "sent_at": ConversationSummary.sent_at},
            "ConditionExpression": condition,
            "UpdateExpression": expression,
            "ExpressionAttributeValues": values,
        }
        if message.sender is SenderRole.ADMIN:
            update["ReturnValuesOnConditionCheckFailure"] = "ALL_OLD"
        client = self.db.meta.client  # type: ignore
        try:
            client.transact_write_items(
                TransactItems=[{"Put": put}, {"Update": update}],
                ClientRequestToken=str(message.message_id),
            )
        except client.exceptions.TransactionCanceledException as exc:
            if message.sender is SenderRole.ADMIN:
                raise
            reasons = exc.response.get("CancellationReasons", [])
            if [reason.get("Code") for reason in reasons] != [
                "None",
                "ConditionalCheckFailed",
            ]:
                raise
            # A newer message arrived first. Count this one without replacing its preview.
            client.transact_write_items(
                TransactItems=[
                    {"Put": put},
                    {
                        "Update": {
                            "TableName": self.table_name,
                            "Key": update["Key"],
                            "ConditionExpression": "last_message_at > :at",
                            "UpdateExpression": "ADD unread_count :one",
                            "ExpressionAttributeValues": {":one": 1, ":at": timestamp},
                        }
                    },
                ],
            )

    async def get_conversations(
        self, cursor: str | None, limit: int = 10
    ) -> ConversationPage:
        params = {
            "IndexName": "inbox-index",
            "KeyConditionExpression": Key("inbox_pk").eq(ConversationSummary.inbox_pk),
            "ScanIndexForward": False,
            "Limit": limit,
        }
        if cursor is not None:
            params["ExclusiveStartKey"] = _decode_cursor(cursor)
        table = self.db.Table(self.table_name)  # type: ignore
        page = await asyncio.to_thread(table.query, **params)
        last_key = page.get("LastEvaluatedKey")
        return ConversationPage(
            conversations=[_to_summary(item) for item in page["Items"]],
            next_cursor=_encode_cursor(last_key) if last_key else None,
        )

    async def mark_as_read(self, user_id: str) -> None:
        return await super().mark_as_read(user_id)
