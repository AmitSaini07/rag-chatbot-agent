from pydantic import BaseModel, Field

class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    num_chunks: int
    uploaded_at: str

class UploadResponse(BaseModel):
    session_id: str
    documents: list[DocumentInfo]
    message: str

class ChatRequest(BaseModel):
    session_id: str
    question: str = Field(..., min_length=1)

class SourceChunk(BaseModel):
    doc_id: str
    filename: str
    snippet: str
    score: float

class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]
    grounded: bool  # False when we fell back to the "no context" message

class SessionResponse(BaseModel):
    session_id: str
    documents: list[DocumentInfo]

class DeleteResponse(BaseModel):
    session_id: str
    deleted_doc_id: str
    remaining_documents: list[DocumentInfo]

class ErrorResponse(BaseModel):
    detail: str
