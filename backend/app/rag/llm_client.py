import logging
from typing import Sequence

from fastapi import HTTPException, status
from groq import Groq

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

PLACEHOLDER_KEYS = {"", "your-groq-api-key-here", "changeme"}


class GroqLLMClient:
    """Thin wrapper around the Groq Chat Completions API."""

    def __init__(self) -> None:
        self.api_key = (settings.GROQ_API_KEY or "").strip()
        self.model = settings.GROQ_MODEL

    def ensure_configured(self) -> None:
        if self.api_key in PLACEHOLDER_KEYS:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Groq API key is not configured. Set GROQ_API_KEY in backend/.env "
                    "with a valid Groq key to generate AI answers."
                ),
            )

    def generate_chat_completion(
        self,
        messages: Sequence[dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 1800,
    ) -> str:
        """Send messages to the Groq Llama model and return assistant text."""
        self.ensure_configured()
        try:
            client = Groq(api_key=self.api_key)
            completion = client.chat.completions.create(
                model=self.model,
                messages=list(messages),
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = completion.choices[0].message.content
            return (content or "").strip()
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("Groq API call failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Groq AI service error: {exc}",
            ) from exc


def get_llm_client() -> GroqLLMClient:
    """Return a GroqLLMClient using current settings."""
    return GroqLLMClient()
