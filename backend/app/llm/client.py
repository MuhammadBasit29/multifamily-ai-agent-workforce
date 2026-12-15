"""One small interface for every LLM the project uses.

The rest of the code calls get_llm() and never imports a vendor SDK directly.
Switching between the mock, Gemini, OpenAI or Claude is one setting in .env.
"""

import os
from typing import Protocol, TypeVar

import litellm
from pydantic import BaseModel, ValidationError

import app.config  # noqa: F401  (loads .env and settings first)
from app.llm.mock import mock_scope_check, mock_triage
from app.llm.schemas import MaintenanceTriage, ScopeCheck

T = TypeVar("T", bound=BaseModel)


class LLM(Protocol):
    name: str

    def structured(self, system: str, user: str, schema: type[T]) -> T:
        """Return an instance of `schema` filled in by the model."""
        ...


class MockLLM:
    name = "mock"

    def structured(self, system: str, user: str, schema: type[T]) -> T:
        if schema is MaintenanceTriage:
            return mock_triage(user)  # type: ignore[return-value]
        if schema is ScopeCheck:
            return mock_scope_check(user)  # type: ignore[return-value]
        raise NotImplementedError(f"MockLLM has no rule for {schema.__name__}")


class LiteLLMClient:
    """Calls a real model through LiteLLM, which speaks to 100+ providers.

    Resilience built in:
      - num_retries: retries temporary errors (503 overloaded, 429 rate limit)
        with exponential backoff.
      - fallbacks: if the main model keeps failing, try the backup models in order.
    """

    def __init__(
        self,
        model: str,
        fallbacks: list[str] | None = None,
        max_retries: int = 2,
        num_retries: int = 3,
    ):
        self.name = model
        self.model = model
        self.fallbacks = fallbacks or []
        self.max_retries = max_retries  # retries for invalid JSON
        self.num_retries = num_retries  # retries for API errors

    def _call(self, messages: list[dict], schema: type[BaseModel]) -> str:
        kwargs = {
            "model": self.model,
            "messages": messages,
            "response_format": schema,  # ask for JSON matching the Pydantic model
            "num_retries": self.num_retries,
        }
        if self.fallbacks:
            kwargs["fallbacks"] = self.fallbacks
        # Gemini 3+ models prefer default sampling; older models get temperature=0
        # so their answers are as repeatable as possible.
        if not self.model.startswith(("gemini/gemini-3", "gemini/gemini-4")):
            kwargs["temperature"] = 0
        response = litellm.completion(**kwargs)
        return response.choices[0].message.content

    def structured(self, system: str, user: str, schema: type[T]) -> T:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        last_error: Exception | None = None
        for _ in range(self.max_retries + 1):
            content = self._call(messages, schema)
            try:
                return schema.model_validate_json(content)
            except ValidationError as e:
                # Show the model its mistake and let it try again.
                last_error = e
                messages += [
                    {"role": "assistant", "content": content},
                    {"role": "user", "content": f"That JSON was invalid: {e}. Fix it."},
                ]
        raise RuntimeError(f"Model never returned valid {schema.__name__}") from last_error


def get_llm() -> LLM:
    provider = os.getenv("LLM_PROVIDER", "mock")
    if provider == "mock":
        return MockLLM()
    fallbacks = [m.strip() for m in os.getenv("LLM_FALLBACK_MODELS", "").split(",") if m.strip()]
    return LiteLLMClient(
        model=os.getenv("LLM_MODEL", "gemini/gemini-3.5-flash-lite"),
        fallbacks=fallbacks,
    )
