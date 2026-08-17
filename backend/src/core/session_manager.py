import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from src.utils.config import settings
from src.utils.logger import get_logger
from src.core.vector_store import SessionVectorStore

logger = get_logger(__name__)

@dataclass
class DocumentRecord:
    doc_id: str
    filename: str
    num_chunks: int
    uploaded_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class Session:
    session_id: str
    vector_store: SessionVectorStore
    documents: dict[str, DocumentRecord] = field(default_factory=dict)
    last_active: datetime = field(default_factory=datetime.utcnow)

    def touch(self):
        self.last_active = datetime.utcnow()


class SessionManager:
    def __init__(self):
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create_session(self) -> Session:
        session_id = uuid.uuid4().hex
        session = Session(session_id=session_id, vector_store=SessionVectorStore(session_id))
        with self._lock:
            self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str, create_if_missing: bool = False) -> Optional[Session]:
        with self._lock:
            session = self._sessions.get(session_id)

        if session is None and settings.PERSIST_SESSIONS and session_id:
            # Try to recover from Qdrant (e.g. the backend process restarted
            # but the session's collection still exists there).
            vs = SessionVectorStore(session_id)
            try:
                recovered = vs.load_from_remote()
            except Exception:
                logger.exception("Failed to check Qdrant for session '%s'", session_id)
                recovered = False

            if recovered:
                session = Session(session_id=session_id, vector_store=vs)
                for doc_id, point_ids in vs.doc_id_to_point_ids.items():
                    session.documents[doc_id] = DocumentRecord(
                        doc_id=doc_id,
                        filename=vs.doc_filenames.get(doc_id, "unknown"),
                        num_chunks=len(point_ids),
                    )
                with self._lock:
                    self._sessions[session_id] = session

        if session is None and create_if_missing:
            session = self.create_session()

        if session:
            session.touch()
        return session

    def delete_document(self, session_id: str, doc_id: str) -> Optional[Session]:
        session = self.get_session(session_id)
        if not session:
            return None
        if session.vector_store.delete_document(doc_id):
            session.documents.pop(doc_id, None)
        return session

    def add_document_record(self, session: Session, record: DocumentRecord):
        session.documents[record.doc_id] = record

    def cleanup_expired(self):
        """
        Forget sessions inactive longer than SESSION_TTL_MINUTES from the
        in-memory registry. If PERSIST_SESSIONS is false, their Qdrant
        collection is also deleted; otherwise the data stays in Qdrant and
        the session can still be recovered later via its session_id.
        """
        cutoff = datetime.utcnow() - timedelta(minutes=settings.SESSION_TTL_MINUTES)
        with self._lock:
            expired = [sid for sid, s in self._sessions.items() if s.last_active < cutoff]
            for sid in expired:
                if not settings.PERSIST_SESSIONS:
                    try:
                        self._sessions[sid].vector_store.delete_session_collection()
                    except Exception:
                        logger.exception("Failed to delete Qdrant collection for session '%s'", sid)
                del self._sessions[sid]
        return expired

    def list_documents(self, session_id: str) -> list[DocumentRecord]:
        session = self.get_session(session_id)
        if not session:
            return []
        return list(session.documents.values())

session_manager = SessionManager()
