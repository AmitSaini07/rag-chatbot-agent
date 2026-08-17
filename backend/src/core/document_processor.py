import os
import uuid

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader

from src.utils.config import settings
from src.utils.constants import ALLOWED_EXTENSIONS
from src.utils.exceptions import EmptyDocumentError, UnsupportedFileTypeError
from src.utils.logger import get_logger

logger = get_logger(__name__)

def _get_loader(file_path: str):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return PyPDFLoader(file_path)
    if ext == ".docx":
        return Docx2txtLoader(file_path)
    raise UnsupportedFileTypeError(
        f"Unsupported file type '{ext}'. Only {', '.join(ALLOWED_EXTENSIONS)} are supported."
    )

def load_and_split(file_path: str, filename: str, doc_id: str) -> list[Document]:
    loader = _get_loader(file_path)
    raw_docs = loader.load()

    if not raw_docs or all(not d.page_content.strip() for d in raw_docs):
        raise EmptyDocumentError(
            f"No extractable text found in '{filename}'. "
            "The file may be empty, image-only, or corrupted."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(raw_docs)

    for i, chunk in enumerate(chunks):
        chunk.metadata["doc_id"] = doc_id
        chunk.metadata["filename"] = filename
        chunk.metadata["chunk_id"] = f"{doc_id}_{i}"
        chunk.metadata.setdefault("page", chunk.metadata.get("page", 0))

    logger.info("Processed '%s' -> %d chunks (doc_id=%s)", filename, len(chunks), doc_id)
    return chunks

def new_doc_id() -> str:
    return uuid.uuid4().hex[:12]
