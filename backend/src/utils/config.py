import os
from dotenv import load_dotenv
from functools import lru_cache

from src.utils.constants import (
    DEFAULT_EMBEDDING_MODELS,
    DEFAULT_LLM_MODELS,
    DEFAULT_NO_ANSWER_MESSAGE,
    DEFAULT_QDRANT_COLLECTION_PREFIX,
    DEFAULT_QDRANT_URL,
    EMBEDDING_PROVIDER_GEMINI,
    EMBEDDING_PROVIDER_HUGGINGFACE,
    LLM_PROVIDER_GEMINI,
)

load_dotenv()

def _get_bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")

class Settings:
    # ---- General ---------------------------------------------------------
    APP_NAME: str = os.getenv("APP_NAME", "Document Q&A RAG Chatbot")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    CORS_ORIGINS: list = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]

    # ---- LLM provider: "openai" | "anthropic" | "gemini" -------------------
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", LLM_PROVIDER_GEMINI)
    LLM_MODEL: str = os.getenv("LLM_MODEL", DEFAULT_LLM_MODELS.get(LLM_PROVIDER, "gemini-2.5-flash"))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0"))

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", os.getenv("GEMINI_API_KEY", ""))

    # ---- Embeddings provider: "gemini" | "openai" | "huggingface" (local/free)
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", EMBEDDING_PROVIDER_GEMINI)
    EMBEDDING_MODEL: str = os.getenv(
        "EMBEDDING_MODEL",
        DEFAULT_EMBEDDING_MODELS.get(EMBEDDING_PROVIDER, DEFAULT_EMBEDDING_MODELS[EMBEDDING_PROVIDER_HUGGINGFACE]),
    )

    # ---- Chunking -----------------------------------------------------------
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "150"))

    # ---- Retrieval ------------------------------------------------------
    RETRIEVAL_TOP_K: int = int(os.getenv("RETRIEVAL_TOP_K", "4"))
    SIMILARITY_SCORE_THRESHOLD: float = float(os.getenv("SIMILARITY_SCORE_THRESHOLD", "0.2"))

    # ---- Storage --------------------------------------------------------
    STORAGE_DIR: str = os.getenv("STORAGE_DIR", os.path.join(os.path.dirname(__file__), "..", "storage"))
    # Controls TTL cleanup behavior only (Qdrant itself always persists data
    # remotely/on-disk). See session_manager.cleanup_expired().
    #   true  -> expired sessions are just forgotten in-memory; their Qdrant
    #            collection is left intact and can be recovered by session_id.
    #   false -> expired sessions have their Qdrant collection deleted too.
    PERSIST_SESSIONS: bool = _get_bool("PERSIST_SESSIONS", "true")
    SESSION_TTL_MINUTES: int = int(os.getenv("SESSION_TTL_MINUTES", "720"))  # 12 hours

    # ---- Vector store (Qdrant) ---------------------------------------------
    QDRANT_URL: str = os.getenv("QDRANT_URL", DEFAULT_QDRANT_URL)
    QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")
    QDRANT_COLLECTION_PREFIX: str = os.getenv("QDRANT_COLLECTION_PREFIX", DEFAULT_QDRANT_COLLECTION_PREFIX)

    # ---- Uploads ----------------------------------------------------------
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "25"))
    NO_ANSWER_MESSAGE: str = os.getenv("NO_ANSWER_MESSAGE", DEFAULT_NO_ANSWER_MESSAGE)

@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance. Use this in modules that need settings."""
    return Settings()

settings = get_settings()
os.makedirs(settings.STORAGE_DIR, exist_ok=True)