from fastapi import APIRouter,HTTPException

from src.core.session_manager import session_manager,DocumentRecord
from src.schemas.models import SessionResponse, DocumentInfo

router = APIRouter()

@router.post("/api/session", response_model=SessionResponse)
def create_session():
    session = session_manager.create_session()
    return SessionResponse(session_id=session.session_id, documents=[])

@router.get("/api/session/{session_id}", response_model=SessionResponse)
def get_session(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    docs = [_doc_record_to_info(r) for r in session.documents.values()]
    return SessionResponse(session_id=session_id, documents=docs)

def _doc_record_to_info(rec: DocumentRecord) -> DocumentInfo:
    return DocumentInfo(
        doc_id=rec.doc_id,
        filename=rec.filename,
        num_chunks=rec.num_chunks,
        uploaded_at=rec.uploaded_at.isoformat(),
    )