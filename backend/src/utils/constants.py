# File types the document ingestion pipeline understands.
ALLOWED_EXTENSIONS: tuple = (".pdf", ".docx")

# same string. `config.py` still allows overriding it via env var.
DEFAULT_NO_ANSWER_MESSAGE = (
    "I don't have enough context in the uploaded document(s) to answer that question."
)

# Supported LLM providers.
LLM_PROVIDER_OPENAI = "openai"
LLM_PROVIDER_ANTHROPIC = "anthropic"
LLM_PROVIDER_GEMINI = "gemini"
SUPPORTED_LLM_PROVIDERS = (LLM_PROVIDER_OPENAI, LLM_PROVIDER_ANTHROPIC, LLM_PROVIDER_GEMINI)

# Supported embedding providers. API-key based only (no local/offline
# inference) - keeps the dependency footprint small and matches the
# API-key-only LLM providers above. If you need free/offline embeddings,
# add "langchain-huggingface" + "sentence-transformers" back to
# pyproject.toml and reintroduce a HUGGINGFACE branch in
# core/vector_store.py's get_embeddings().
EMBEDDING_PROVIDER_OPENAI = "openai"
EMBEDDING_PROVIDER_GEMINI = "gemini"
SUPPORTED_EMBEDDING_PROVIDERS = (
    EMBEDDING_PROVIDER_OPENAI,
    EMBEDDING_PROVIDER_GEMINI,
)

# Default model names per provider.
DEFAULT_LLM_MODELS = {
    LLM_PROVIDER_OPENAI: "gpt-5-mini",
    LLM_PROVIDER_ANTHROPIC: "claude-sonnet-4-6",
    LLM_PROVIDER_GEMINI: "gemini-2.5-flash",
}
DEFAULT_EMBEDDING_MODELS = {
    EMBEDDING_PROVIDER_OPENAI: "text-embedding-3-small",
    EMBEDDING_PROVIDER_GEMINI: "models/text-embedding-004",
}


# without devcontainer: http://localhost:6333
# with devcontainer: http://host.docker.internal:6333
DEFAULT_QDRANT_URL = "http://localhost:6333"
DEFAULT_QDRANT_COLLECTION_PREFIX = "rag_session_"
