"""
Application configuration loaded from environment variables.

Single source of truth for paths, API keys, and search parameters.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings bound to environment / `.env` file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # OpenAI
    openai_api_key: str = Field(default="", description="OpenAI API key")
    embedding_model: str = Field(
        default="text-embedding-3-small",
        description="Embedding model name",
    )
    openai_chat_model: str = Field(
        default="gpt-4o-mini",
        description="Chat model (used by n8n; stored for reference)",
    )

    # Paths
    docs_dir: Path = Field(default=Path("./docs"), description="Corpus directory")
    data_dir: Path = Field(default=Path("./data"), description="Index artifacts directory")

    # Search
    min_score: float = Field(default=0.35, ge=0.0, le=1.0, description="Minimum hybrid score")
    hybrid_alpha: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Weight for dense vs sparse (1.0 = dense only)",
    )
    default_top_k: int = Field(default=3, ge=1, le=20, description="Default retrieval count")

    # API
    api_host: str = Field(default="0.0.0.0", description="Uvicorn bind host")
    api_port: int = Field(default=8000, ge=1, le=65535, description="Uvicorn bind port")
    log_level: str = Field(default="INFO", description="Logging level name")

    # Timeouts (seconds)
    embedding_timeout: float = Field(default=30.0, gt=0, description="OpenAI embedding timeout")
    search_http_timeout: float = Field(
        default=10.0,
        gt=0,
        description="Outbound HTTP timeout hint for n8n",
    )

    @property
    def chunks_path(self) -> Path:
        """Serialized chunks file produced by ingestion."""
        return self.data_dir / "chunks.jsonl"

    @property
    def embeddings_path(self) -> Path:
        """NumPy matrix of chunk embeddings."""
        return self.data_dir / "embeddings.npy"

    @property
    def index_meta_path(self) -> Path:
        """Index build metadata (model, dimension, timestamp)."""
        return self.data_dir / "index_meta.json"

    @property
    def tfidf_path(self) -> Path:
        """Persisted TF-IDF vectorizer for hybrid search."""
        return self.data_dir / "tfidf_vectorizer.pkl"

    def ensure_data_dir(self) -> Path:
        """Create data directory if missing; return resolved path."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return self.data_dir.resolve()


@lru_cache
def get_settings() -> Settings:
    """
    Return cached settings instance.

    Use this accessor instead of instantiating Settings repeatedly.
    """
    return Settings()
