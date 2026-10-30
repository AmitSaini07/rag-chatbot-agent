from src.llm.gemini_llm import GeminiLLM
from src.llm.openai_llm import OpenAILLM


class LLMFactory:

    @staticmethod
    def create(
        provider: str,
        api_key: str,
        model: str,
    ):

        provider = provider.lower()

        if provider == "gemini":
            return GeminiLLM(api_key, model)

        elif provider == "openai":
            return OpenAILLM(api_key, model)

        raise ValueError(f"Unsupported provider: {provider}")