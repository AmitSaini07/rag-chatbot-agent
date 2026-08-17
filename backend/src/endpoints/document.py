import os
import tempfile

from fastapi import APIRouter,HTTPException,File, Form, UploadFile

from src.schemas.models import UploadResponse, DeleteResponse,DocumentInfo
from src.core.session_manager import session_manager,DocumentRecord
from src.utils.constants import ALLOWED_EXTENSIONS
from src.utils.logger import get_logger
from src.utils.config import settings
from src.core.document_processor import load_and_split, new_doc_id
from src.utils.exceptions import DocumentProcessingError

router = APIRouter()
logger = get_logger(__name__)

def _doc_record_to_info(rec: DocumentRecord) -> DocumentInfo:
    return DocumentInfo(
        doc_id=rec.doc_id,
        filename=rec.filename,
        num_chunks=rec.num_chunks,
        uploaded_at=rec.uploaded_at.isoformat(),
    )

@router.post("/api/upload", response_model=UploadResponse)
async def upload_documents(
    session_id: str = Form(...),
    files: list[UploadFile] = File(...),
):
    session = session_manager.get_session(session_id, create_if_missing=True)

    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    processed_errors = []

    for upload in files:
        filename = upload.filename or "unnamed"
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            processed_errors.append(f"{filename}: unsupported file type '{ext}'.")
            continue

        contents = await upload.read()
        size_mb = len(contents) / (1024 * 1024)
        if size_mb > settings.MAX_FILE_SIZE_MB:
            processed_errors.append(
                f"{filename}: file too large ({size_mb:.1f}MB > {settings.MAX_FILE_SIZE_MB}MB limit)."
            )
            continue

        doc_id = new_doc_id()
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        try:
            chunks = load_and_split(tmp_path, filename, doc_id)
            session.vector_store.add_documents(chunks)
            record = DocumentRecord(doc_id=doc_id, filename=filename, num_chunks=len(chunks))
            session_manager.add_document_record(session, record)
        except DocumentProcessingError as e:
            processed_errors.append(str(e))
        except Exception as e:  # noqa: BLE001
            logger.exception("Failed processing %s", filename)
            processed_errors.append(f"{filename}: failed to process ({e}).")
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    docs = [_doc_record_to_info(r) for r in session.documents.values()]

    if not docs and processed_errors:
        raise HTTPException(status_code=422, detail="; ".join(processed_errors))

    message = "Documents processed successfully."
    if processed_errors:
        message += " Some files had issues: " + "; ".join(processed_errors)

    return UploadResponse(session_id=session.session_id, documents=docs, message=message)

@router.delete("/api/documents/{session_id}/{doc_id}", response_model=DeleteResponse)
def delete_document(session_id: str, doc_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if doc_id not in session.documents:
        raise HTTPException(status_code=404, detail="Document not found in this session.")

    session_manager.delete_document(session_id, doc_id)
    remaining = [_doc_record_to_info(r) for r in session.documents.values()]
    return DeleteResponse(session_id=session_id, deleted_doc_id=doc_id, remaining_documents=remaining)
