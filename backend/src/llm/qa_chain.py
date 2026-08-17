from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate

from src.utils.config import settings
from src.utils.constants import LLM_PROVIDER_ANTHROPIC, LLM_PROVIDER_GEMINI
from src.utils.exceptions import GenerationError
from src.utils.logger import get_logger
from src.utils.token_tracker import token_tracker
from src.core.vector_store import SessionVectorStore

logger = get_logger(__name__)

SYSTEM_PROMPT = f"""You are a precise document Q&A assistant.

                Rules you MUST follow at all times:
                1. Answer the user's question using ONLY the information contained in the
                "Context" section below. The context comes from documents the user
                uploaded.
                2. Do not use any outside knowledge, assumptions, or information you were
                trained on. Do not guess or infer facts that are not explicitly stated
                in the context.
                3. If the context does not contain enough information to answer the
                question, respond with EXACTLY this sentence and nothing else:
                "{settings.NO_ANSWER_MESSAGE}"
                4. When you do answer, be concise and accurate, and stay strictly grounded
                in the provided context. You may quote or paraphrase the context.
                5. If the question is a general greeting or meta question about the chat
                itself (not about document content), you may still respond helpfully,
                but you must not fabricate document content.

                Context:
                {{context}}
            """

USER_PROMPT = "Question: {question}"


def _get_llm():
    if settings.LLM_PROVIDER == LLM_PROVIDER_ANTHROPIC:
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            api_key=settings.ANTHROPIC_API_KEY,
        )

    if settings.LLM_PROVIDER == LLM_PROVIDER_GEMINI:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            google_api_key=settings.GOOGLE_API_KEY,
        )

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        api_key=settings.OPENAI_API_KEY,
    )

def _format_context(scored_docs: list[tuple[Document, float]]) -> str:
    parts = []
    for i, (doc, _score) in enumerate(scored_docs, start=1):
        source = doc.metadata.get("filename", "unknown")
        page = doc.metadata.get("page", "?")
        parts.append(f"[Source {i}: {source}, page {page}]\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


class RAGQAService:
    def __init__(self):
        self._llm = None
        self._prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("human", USER_PROMPT)]
        )

    @property
    def llm(self):
        if self._llm is None:
            self._llm = _get_llm()
        return self._llm

    def answer(
        self, vector_store: SessionVectorStore, question: str
    ) -> tuple[str, list[tuple[Document, float]], bool]:
        """
        Returns (answer_text, source_chunks, grounded)
        grounded=False means we returned the fallback "no context" message.
        """
        if vector_store.is_empty:
            return settings.NO_ANSWER_MESSAGE, [], False

        scored_docs = vector_store.similarity_search_with_score(
            question, k=settings.RETRIEVAL_TOP_K
        )

        # Filter out chunks that are too dissimilar to be useful.
        relevant = [
            (doc, score)
            for doc, score in scored_docs
            if score >= settings.SIMILARITY_SCORE_THRESHOLD
        ]

        if not relevant:
            return settings.NO_ANSWER_MESSAGE, [], False

        context = _format_context(relevant)
        messages = self._prompt.format_messages(context=context, question=question)

        try:
            response = self.llm.invoke(messages)
        except Exception as e:  # noqa: BLE001
            logger.exception("LLM invocation failed")
            raise GenerationError(str(e)) from e

        # Token tracking is best-effort: any failure here is caught inside
        # token_tracker.track() itself, logged as a warning, and never
        # propagates - it must not affect the chat response.
        token_tracker.track(response, context=f"chat:{settings.LLM_PROVIDER}:{settings.LLM_MODEL}")

        answer_text = response.content.strip()

        grounded = settings.NO_ANSWER_MESSAGE.lower() not in answer_text.lower()
        return answer_text, (relevant if grounded else []), grounded


rag_service = RAGQAService()
