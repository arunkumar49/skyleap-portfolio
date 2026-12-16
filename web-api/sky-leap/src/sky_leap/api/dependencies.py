from functools import lru_cache
from typing import Annotated
import boto3
from fastapi import Depends
from sky_leap.core.config import Settings, get_settings
from sky_leap.infrastructure.db.dynamo_db import DynamoDb
from sky_leap.infrastructure.storage.s3_storage import S3Storage
from sky_leap.services.document_service import DocumentService
from sky_leap.services.owner_service import OwnerService
from sky_leap.services.rag.generation import GenerateAnswer


SettingsDep = Annotated[Settings, Depends(get_settings)]



def get_document_service(settings: SettingsDep) -> DocumentService:
    storage = S3Storage(boto3.client("s3"), settings.aws_s3_bucket)
    return DocumentService(storage=storage)


def get_generation_service() -> GenerateAnswer:
    return GenerateAnswer()


def get_owner_service(settings: SettingsDep) -> OwnerService:
    dynamodb = DynamoDb(boto3.resource('dynamodb', region_name=settings.aws_region))
    return OwnerService(dynamodb)