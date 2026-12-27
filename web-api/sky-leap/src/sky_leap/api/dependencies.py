from typing import Annotated
from uuid import UUID

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Depends, HTTPException

from sky_leap.core.config import Settings, get_settings
from sky_leap.infrastructure.db.dynamo_db import DynamoDb
from sky_leap.infrastructure.storage.s3_storage import S3Storage
from sky_leap.services.admin_service import AdminService
from sky_leap.services.contact_service import ContactService
from sky_leap.services.document_service import DocumentService
from sky_leap.services.owner_service import OwnerService
from sky_leap.services.portfolio_service import PortfolioService
from sky_leap.services.rag.generation import GenerateAnswer

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_document_service(settings: SettingsDep) -> DocumentService:
    storage = S3Storage(boto3.client("s3"), settings.aws_s3_bucket)
    return DocumentService(storage=storage)


def get_generation_service() -> GenerateAnswer:
    return GenerateAnswer()


def get_owner_service(settings: SettingsDep) -> OwnerService:
    dynamodb = DynamoDb(
        boto3.resource("dynamodb", region_name=settings.aws_region),
        settings.aws_dynamodb_table,
    )
    return OwnerService(dynamodb)


def _portfolio_dependencies(settings: Settings) -> tuple[DynamoDb, UUID]:
    if settings.portfolio_owner_id is None:
        raise HTTPException(status_code=500, detail="Portfolio is not configured")
    try:
        resource = boto3.resource("dynamodb", region_name=settings.aws_region)
    except (BotoCoreError, ClientError) as exc:
        raise HTTPException(status_code=503, detail="Portfolio unavailable") from exc
    return DynamoDb(resource, settings.aws_dynamodb_table), settings.portfolio_owner_id


def get_portfolio_service(settings: SettingsDep) -> PortfolioService:
    repo, owner_id = _portfolio_dependencies(settings)
    return PortfolioService(repo, owner_id)


def get_admin_service(settings: SettingsDep) -> AdminService:
    repo, owner_id = _portfolio_dependencies(settings)
    return AdminService(repo, owner_id)


def get_contact_service(settings: SettingsDep) -> ContactService:
    table = settings.aws_dynamodb_chat_table.strip()
    if not table:
        raise HTTPException(status_code=500, detail="Chat is not configured")
    try:
        resource = boto3.resource("dynamodb", region_name=settings.aws_region)
    except (BotoCoreError, ClientError) as exc:
        raise HTTPException(status_code=503, detail="Chat unavailable") from exc
    return ContactService(DynamoDb(resource, table))
