from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from RIP_* environment variables (or backend/.env). No secrets live in code."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="RIP_", extra="ignore")

    mode: Literal["local", "aws"] = "local"            # local = no AWS needed; aws = real Bedrock/S3/S3 Vectors
    auth_mode: Literal["local", "cognito"] = "local"
    aws_region: str = "ap-south-1"
    data_dir: Path = Path("./data")

    s3_bucket: str = ""
    s3_vector_bucket: str = ""
    s3_vector_index: str = "chunks"
    embed_model_id: str = "amazon.titan-embed-text-v2:0"
    embed_dim: int = 1024
    llm_model_id: str = "apac.amazon.nova-lite-v1:0"   # availability in ap-south-1 is UNVERIFIED; change as needed
    local_embed_dim: int = 512

    rerank_enabled: bool = True
    top_k: int = 5
    candidate_k: int = 20
    min_score: Optional[float] = None                   # support threshold; needs calibration per embedder
    chunk_size: int = 900
    chunk_overlap: int = 150
    max_upload_mb: int = 25
    max_pages: int = 500
    max_question_chars: int = 2000
    history_messages: int = 6

    cors_origins: str = "http://localhost:5173"
    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""

    @property
    def effective_min_score(self) -> float:
        if self.min_score is not None:
            return self.min_score
        return 0.25 if self.mode == "local" else 0.30

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"
