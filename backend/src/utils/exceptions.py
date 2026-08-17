class AppError(Exception):
    """Base class for all application-specific errors."""

class DocumentProcessingError(AppError):
    """Raised when a document cannot be loaded, parsed, or split."""

class UnsupportedFileTypeError(DocumentProcessingError):
    """Raised when an uploaded file's extension isn't supported."""

class EmptyDocumentError(DocumentProcessingError):
    """Raised when a document contains no extractable text."""

class FileTooLargeError(DocumentProcessingError):
    """Raised when an uploaded file exceeds the configured size limit."""

class SessionNotFoundError(AppError):
    """Raised when a session_id does not correspond to a known session."""

class DocumentNotFoundError(AppError):
    """Raised when a doc_id does not exist within a given session."""

class GenerationError(AppError):
    """Raised when the LLM call itself fails (timeout, provider error, etc.)."""
