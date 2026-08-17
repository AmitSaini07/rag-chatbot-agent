import os
from fastapi import APIRouter,HTTPException

from src.utils.logger import get_logger
from src.core.session_manager import session_manager
from src.utils.exceptions import GenerationError
from src.utils.config import settings
from src.llm.qa_chain import rag_service
from src.schemas.models import (
    ChatRequest,
    ChatResponse,
    SourceChunk,
)

router = APIRouter()
logger = get_logger(__name__)

@router.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    session = session_manager.get_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found. Upload documents first.")

    if session.vector_store.is_empty:
        return ChatResponse(answer=settings.NO_ANSWER_MESSAGE, sources=[], grounded=False)

    try:
        answer_text, relevant_docs, grounded = rag_service.answer(
            session.vector_store, payload.question
        )
    except GenerationError as e:
        raise HTTPException(status_code=502, detail=f"The language model provider failed: {e}")
    except Exception as e:  # noqa: BLE001
        logger.exception("Chat failed")
        raise HTTPException(status_code=500, detail=f"Failed to generate an answer: {e}")

    sources = [
        SourceChunk(
            doc_id=doc.metadata.get("doc_id", ""),
            filename=doc.metadata.get("filename", "unknown"),
            snippet=(doc.page_content[:280] + ("..." if len(doc.page_content) > 280 else "")),
            score=round(float(score), 4),
        )
        for doc, score in relevant_docs
    ]

    return ChatResponse(answer=answer_text, sources=sources, grounded=grounded)
