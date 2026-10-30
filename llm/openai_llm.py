from openai import OpenAI
from src.llm.base import BaseLLM


class OpenAILLM(BaseLLM):

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-5.5",
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

        return response.output_text