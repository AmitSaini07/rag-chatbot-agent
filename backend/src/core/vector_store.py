import uuid
from typing import Optional

from langchain_core.documents import Document
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from src.utils.config import settings
from src.utils.constants import (
    EMBEDDING_PROVIDER_GEMINI,
    EMBEDDING_PROVIDER_OPENAI,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)

_SCROLL_PAGE_SIZE = 256


def get_embeddings():
    """Factory for the configured embeddings backend."""
    if settings.EMBEDDING_PROVIDER == EMBEDDING_PROVIDER_OPENAI:
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(model=settings.EMBEDDING_MODEL, api_key=settings.OPENAI_API_KEY)

    if settings.EMBEDDING_PROVIDER == EMBEDDING_PROVIDER_GEMINI:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        return GoogleGenerativeAIEmbeddings(
            model=settings.EMBEDDING_MODEL, google_api_key=settings.GOOGLE_API_KEY
        )

    # Default: local, free, no API key required.
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL)


def get_qdrant_client() -> QdrantClient:
    """
    Factory for the Qdrant client. Interprets QDRANT_URL flexibly:
      - "http://..." / "https://..." -> connect to a real Qdrant server
      - ":memory:"                    -> ephemeral in-process instance
      - anything else                 -> local, file-persisted embedded mode
    """
    url = settings.QDRANT_URL.strip()

    if url in (":memory:", "memory"):
        logger.info("Using in-memory Qdrant instance (data is NOT persisted).")
        return QdrantClient(location=":memory:")

    if url.startswith("http://") or url.startswith("https://"):
        return QdrantClient(url=url, api_key=settings.QDRANT_API_KEY or None)

    logger.info("Using embedded, file-persisted Qdrant at path='%s'.", url)
    return QdrantClient(path=url)


class SessionVectorStore:
    """Wraps a single Qdrant collection that belongs to one chat session."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.collection_name = f"{settings.QDRANT_COLLECTION_PREFIX}{session_id}"
        self._embeddings = None
        self._client: Optional[QdrantClient] = None
        self._collection_ready = False

        # doc_id -> list of Qdrant point ids, needed for per-document deletion
        self.doc_id_to_point_ids: dict[str, list[str]] = {}
        # doc_id -> original filename, needed to rebuild DocumentRecord on recovery
        self.doc_filenames: dict[str, str] = {}

    # Lazy resources
    @property
    def embeddings(self):
        """Lazily instantiate the embeddings client on first real use."""
        if self._embeddings is None:
            self._embeddings = get_embeddings()
        return self._embeddings

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            self._client = get_qdrant_client()
        return self._client

    def _ensure_collection(self, vector_size: int):
        if self._collection_ready:
            return
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=qmodels.VectorParams(
                    size=vector_size, distance=qmodels.Distance.COSINE
                ),
            )
        self._collection_ready = True

    # ------------------------------------------------------------------ #
    # Recovery / cleanup
    # ------------------------------------------------------------------ #
    def load_from_remote(self) -> bool:
        """
        Rebuild this session's in-memory doc index by reading back whatever
        is already stored in Qdrant for this session's collection. Used to
        recover a session after a backend restart.
        """
        if not self.client.collection_exists(self.collection_name):
            return False

        self._collection_ready = True
        self.doc_id_to_point_ids = {}
        self.doc_filenames = {}

        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=_SCROLL_PAGE_SIZE,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            for point in points:
                metadata = (point.payload or {}).get("metadata", {})
                doc_id = metadata.get("doc_id")
                if not doc_id:
                    continue
                self.doc_id_to_point_ids.setdefault(doc_id, []).append(str(point.id))
                self.doc_filenames.setdefault(doc_id, metadata.get("filename", "unknown"))
            if offset is None:
                break

        return True

    def delete_session_collection(self):
        """Permanently remove this session's collection from Qdrant."""
        if self.client.collection_exists(self.collection_name):
            self.client.delete_collection(self.collection_name)

    # ------------------------------------------------------------------ #
    # Mutations
    # ------------------------------------------------------------------ #
    def add_documents(self, chunks: list[Document]) -> None:
        if not chunks:
            return

        texts = [c.page_content for c in chunks]
        vectors = self.embeddings.embed_documents(texts)
        self._ensure_collection(vector_size=len(vectors[0]))

        points = []
        for chunk, vector in zip(chunks, vectors):
            point_id = str(uuid.uuid4())
            points.append(
                qmodels.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={"page_content": chunk.page_content, "metadata": chunk.metadata},
                )
            )
            doc_id = chunk.metadata.get("doc_id")
            self.doc_id_to_point_ids.setdefault(doc_id, []).append(point_id)
            self.doc_filenames.setdefault(doc_id, chunk.metadata.get("filename", "unknown"))

        self.client.upsert(collection_name=self.collection_name, points=points)
        logger.info(
            "Upserted %d chunks into Qdrant collection '%s'.", len(points), self.collection_name
        )

    def delete_document(self, doc_id: str) -> bool:
        if doc_id not in self.doc_id_to_point_ids:
            return False

        point_ids = self.doc_id_to_point_ids.pop(doc_id)
        self.doc_filenames.pop(doc_id, None)
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=qmodels.PointIdsList(points=point_ids),
        )
        return True

    # ------------------------------------------------------------------ #
    # Retrieval
    # ------------------------------------------------------------------ #
    def similarity_search_with_score(
        self, query: str, k: int
    ) -> list[tuple[Document, float]]:
        if self.is_empty:
            return []

        query_vector = self.embeddings.embed_query(query)
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=k,
            with_payload=True,
        )

        scored_docs = []
        for point in response.points:
            payload = point.payload or {}
            doc = Document(
                page_content=payload.get("page_content", ""),
                metadata=payload.get("metadata", {}),
            )
            # COSINE distance -> score is already a 0-1-ish similarity value,
            # consistent with the SIMILARITY_SCORE_THRESHOLD semantics.
            scored_docs.append((doc, float(point.score)))

        return scored_docs

    @property
    def is_empty(self) -> bool:
        return len(self.doc_id_to_point_ids) == 0
