"""Settings for ingestion and search, read from environment variables.

Locally they come from .env (``uv run --env-file .env ...``). Ingestion and
search both import from here, so they always agree on the embedding model,
dimensions, index and namespace.
"""
from functools import lru_cache
from uuid import UUID

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Required: no default, so startup fails if it is missing or blank.
    pinecone_api_key: str = Field(min_length=1)

    aws_s3_bucket: str = ""
    aws_dynamodb_table: str = "skyleap-portfolio"
    aws_dynamodb_chat_table: str = Field(
        default="",
        validation_alias=AliasChoices("aws_dynamodb_chat_table", "aws_dynmodb_chat_table"),
    )
    aws_region: str = "ap-south-1"
    portfolio_owner_id: UUID | None = None
    owner_admin_token: SecretStr | None = None
    bedrock_llm_model_id: str = Field(
        default="amazon.nova-pro-v1:0", validation_alias="LLM_MODEL_ID"
    )
    judge_model_id: str = "qwen.qwen3-vl-235b-a22b"
    embed_model_id: str = "amazon.titan-embed-text-v2:0"
    embed_dimensions: int = Field(default=1024, gt=0)
    pinecone_index: str = "portfolio-rag"
    pinecone_namespace: str = "v1"
    chunk_name: str = ""
    chunk_num: int = 10
    retrieval_candidates: int = 20
    rrf_k: int = 60
    reranker: str = ""
    client_id: str = ""
    user_pool_id: str = ""
    jwks_url: str = ""
    cognito_admin_group: str = Field(default="admin", min_length=1)

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",  # .env also holds boto3 vars (AWS_PROFILE, ...)
        env_ignore_empty=True,  # treat KEY= as unset, like the old _env()
    )


@lru_cache
def get_settings() -> Settings:
    # Fields come from the environment at runtime; Pylance can't see that.
    return Settings()  # pyright: ignore[reportCallIssue]
