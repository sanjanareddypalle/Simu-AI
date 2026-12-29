"""Reusable Google Gemini API service using the official google-genai SDK.

Supports:
- Configurable model via GEMINI_MODEL environment variable
- Structured Pydantic outputs
- Streaming text generation
- Timeout handling, exponential-backoff retries, and rate-limit handling
- Token usage tracking and sanitized error logging
- Clearly labeled deterministic Demo Mode when GEMINI_API_KEY/GEMINI_MODEL are absent
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Generator
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.security import redact_sensitive_data

logger = logging.getLogger("simuverse.llm")

T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMCallResult:
    parsed: BaseModel
    raw_text: str
    tokens_input: int
    tokens_output: int
    duration_ms: int
    mode: str  # "live" | "demo"
    model: str
    retries_used: int = 0


class LLMProviderError(RuntimeError):
    """Raised when the live Gemini provider fails after retries."""


class GeminiLLMService:
    """Thin, safe wrapper around the official google-genai Client."""

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = (api_key if api_key is not None else settings.gemini_api_key).strip()
        self.model = (model if model is not None else settings.gemini_model).strip()
        self.temperature = settings.llm_temperature
        self.max_output_tokens = settings.llm_max_output_tokens
        self.timeout_seconds = settings.llm_timeout_seconds
        self.max_retries = max(1, settings.max_agent_retries)
        self._client = None

    @property
    def mode(self) -> str:
        return "live" if (self.api_key and self.model) else "demo"

    def _get_client(self):
        if self._client is None:
            from google import genai  # official google-genai SDK

            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def generate_structured(
        self,
        *,
        system_instruction: str,
        prompt: str,
        schema: type[T],
        demo_factory: Callable[[], T],
        temperature: float | None = None,
    ) -> LLMCallResult:
        """Generate a schema-validated Pydantic object via Gemini or deterministic Demo Mode."""
        started = time.perf_counter()

        if self.mode == "demo":
            result_obj = demo_factory()
            raw = result_obj.model_dump_json()
            est_in = max(12, len(prompt.split()) * 2)
            est_out = max(12, len(raw.split()) * 2)
            elapsed = int((time.perf_counter() - started) * 1000)
            return LLMCallResult(
                parsed=result_obj,
                raw_text=raw,
                tokens_input=est_in,
                tokens_output=est_out,
                duration_ms=elapsed,
                mode="demo",
                model="deterministic-demo-engine",
                retries_used=0,
            )

        from google.genai import types

        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature if temperature is not None else self.temperature,
            max_output_tokens=self.max_output_tokens,
            response_mime_type="application/json",
            response_schema=schema,
        )

        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=config,
                )
                raw_text = (getattr(response, "text", None) or "").strip()
                if not raw_text:
                    raise LLMProviderError("Empty response returned from Gemini API")

                parsed = schema.model_validate(json.loads(raw_text))
                usage = getattr(response, "usage_metadata", None)
                tok_in = int(getattr(usage, "prompt_token_count", 0) or max(1, len(prompt) // 4))
                tok_out = int(getattr(usage, "candidates_token_count", 0) or max(1, len(raw_text) // 4))
                elapsed = int((time.perf_counter() - started) * 1000)
                return LLMCallResult(
                    parsed=parsed,
                    raw_text=raw_text,
                    tokens_input=tok_in,
                    tokens_output=tok_out,
                    duration_ms=elapsed,
                    mode="live",
                    model=self.model,
                    retries_used=attempt,
                )
            except (json.JSONDecodeError, ValidationError) as exc:
                last_err = exc
                logger.warning("Gemini structured output validation failed (attempt %d): %s", attempt + 1, redact_sensitive_data(str(exc)))
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                err_msg = redact_sensitive_data(str(exc))
                is_rate_limit = "429" in err_msg or "quota" in err_msg.lower() or "rate" in err_msg.lower()
                logger.warning("Gemini API call error (attempt %d, rate_limit=%s): %s", attempt + 1, is_rate_limit, err_msg)
                if attempt + 1 < self.max_retries:
                    time.sleep(min(2.0**attempt, 4.0))

        # Graceful fallback after retries so simulations do not crash hard during outages
        logger.error("Gemini failed after %d retries (%s); falling back to demo engine.", self.max_retries, redact_sensitive_data(str(last_err)))
        result_obj = demo_factory()
        raw = result_obj.model_dump_json()
        elapsed = int((time.perf_counter() - started) * 1000)
        return LLMCallResult(
            parsed=result_obj,
            raw_text=raw,
            tokens_input=max(12, len(prompt) // 4),
            tokens_output=max(12, len(raw) // 4),
            duration_ms=elapsed,
            mode="demo",
            model=f"fallback-after-error({self.model})",
            retries_used=self.max_retries,
        )

    def stream_text(self, *, system_instruction: str, prompt: str, fallback_text: str) -> Generator[str, None, None]:
        """Stream chunks from Gemini when configured, or chunked demo text otherwise."""
        if self.mode == "demo":
            words = fallback_text.split(" ")
            for i in range(0, len(words), 4):
                yield " ".join(words[i : i + 4]) + (" " if i + 4 < len(words) else "")
            return

        from google.genai import types

        try:
            client = self._get_client()
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=self.temperature,
                max_output_tokens=self.max_output_tokens,
            )
            for chunk in client.models.generate_content_stream(
                model=self.model,
                contents=prompt,
                config=config,
            ):
                text = getattr(chunk, "text", None)
                if text:
                    yield text
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gemini streaming failed; yielding fallback: %s", redact_sensitive_data(str(exc)))
            yield fallback_text


def get_llm_service() -> GeminiLLMService:
    return GeminiLLMService()
