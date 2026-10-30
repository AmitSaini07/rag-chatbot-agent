"""
Gemini client.

Bug fixed: the original mixed two incompatible SDKs. It imported the *old*
package (`import google.generativeai as genai`) but then called the *new*
google-genai API surface (`genai.Client(...)`, `client.models.generate_content`).
The old package has no `Client` attribute, so construction raised
`AttributeError` immediately. This targets the current `google-genai` SDK and
falls back to the legacy one if only that is installed.
"""

from __future__ import annotations

from src.llm.base import BaseLLM


class GeminiLLM(BaseLLM):
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.model = model
        self._legacy = False
        try:
            from google import genai

            self.client = genai.Client(api_key=api_key)
        except ImportError:
            try:
                import google.generativeai as legacy

                legacy.configure(api_key=api_key)
                self.client = legacy.GenerativeModel(model)
                self._legacy = True
            except ImportError as exc:
                raise ImportError(
                    "Install the Gemini SDK: pip install google-genai"
                ) from exc

    def generate(
        self, prompt: str, temperature: float = 0.7, max_tokens: int = 1024
    ) -> str:
        if self._legacy:
            response = self.client.generate_content(
                prompt,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                },
            )
            return response.text

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={"temperature": temperature, "max_output_tokens": max_tokens},
        )
        return response.text
