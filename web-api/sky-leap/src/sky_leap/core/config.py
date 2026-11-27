"""Settings for ingestion and search, read from environment variables.

Locally they come from .env (``uv run --env-file .env ...``). Ingestion and
search both import from here, so they always agree on the embedding model,
dimensions, index and namespace.
"""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    pinecone_api_key: str
    aws_s3_bucket: str
    bedrock_llm_model_id: str
    pinecone_index: str
    pinecone_namespace: str
    embed_model_id: str
    chunk_name: str
    reranker: str
    judge_model_id: str = "qwen.qwen3-vl-235b-a22b"
    aws_region: str = "ap-south-1"
    embed_dimensions: int = 1024
    chunk_num: int = 10
    retrieval_candidates: int = 20
    rrf_k: int = 60
    


def _env(name: str, default: str) -> str:
    """Return the variable's value, or the default when unset or blank."""
    value = os.environ.get(name, "").strip()
    return value or default


@lru_cache
def get_settings() -> Settings:
    api_key = os.environ.get("PINECONE_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "PINECONE_API_KEY is not set. Copy .env.example to .env, fill it in, "
            "and run with: uv run --env-file .env <command>"
        )

    dimensions_raw = _env("EMBED_DIMENSIONS", "1024")
    try:
        dimensions = int(dimensions_raw)
    except ValueError:
        raise RuntimeError(
            f"EMBED_DIMENSIONS must be an integer, got {dimensions_raw!r}."
        ) from None
    if dimensions <= 0:
        raise RuntimeError(f"EMBED_DIMENSIONS must be positive, got {dimensions}.")

    return Settings(
        pinecone_api_key=api_key,
        pinecone_index=_env("PINECONE_INDEX", "portfolio-rag"),
        pinecone_namespace=_env("PINECONE_NAMESPACE", "v1"),
        aws_region=_env("AWS_REGION", "ap-south-1"),
        embed_model_id=_env("EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0"),
        bedrock_llm_model_id=_env("LLM_MODEL_ID", "amazon.nova-pro-v1:0"),
        judge_model_id=_env("JUDGE_MODEL_ID", "qwen.qwen3-vl-235b-a22b"),
        embed_dimensions=dimensions,
        chunk_name=_env("CHUNK_NAME", ""),
        chunk_num=int(_env("CHUNK_NUM", "10")),
        aws_s3_bucket=_env("AWS_S3_BUCKET", ""),
        retrieval_candidates=int(_env("RETRIEVAL_CANDIDATES", "20")),
        rrf_k=int(_env("RRF_K", "60")),
        reranker=(_env("RERANKER", ""))
    )
