"""Application configuration, loaded from environment / backend/.env.

All settings have sensible defaults so the API boots even before the manuals
(or a real Groq key) are available.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/  (this file is backend/app/config.py)
BASE_DIR = Path(__file__).resolve().parent.parent

# The literal placeholder shipped in .env.example — treated as "not configured".
_PLACEHOLDER_KEY = "gsk_your-key-here"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- LLM: Groq (official SDK) ----------------------------------------------
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 2048

    # --- Vector store & embeddings --------------------------------------------
    # Embeddings use ChromaDB's local default model (ONNX all-MiniLM-L6-v2),
    # so no embeddings API key is required.
    chroma_dir: str = str(BASE_DIR / "data" / "chroma")
    manuals_dir: str = str(BASE_DIR / "data" / "manuals")
    collection_name: str = "factory_manuals"

    # --- Chunking --------------------------------------------------------------
    chunk_size: int = 1000
    chunk_overlap: int = 150

    # --- Retrieval -------------------------------------------------------------
    top_k: int = 5

    # --- Semantic layer (PostgreSQL) -------------------------------------------
    # Company-specific knowledge graph: machines -> PLC/tags/alarms/parameters.
    # Degrades gracefully to PDF-only RAG if Postgres is unreachable.
    postgres_uri: str = "postgresql://postgres:postgres@127.0.0.1:5432/factory_semantic"
    semantic_enabled: bool = True

    # --- Server / CORS ---------------------------------------------------------
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Also allow any localhost port (Vite may fall back to 5174, 5175, …).
    cors_origin_regex: str = r"https?://(localhost|127\.0\.0\.1)(:\d+)?"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def llm_configured(self) -> bool:
        """True once a real Groq key is present (not empty / placeholder)."""
        key = self.groq_api_key.strip()
        return bool(key) and key != _PLACEHOLDER_KEY


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
