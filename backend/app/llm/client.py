"""One small interface for every LLM the project uses.

The rest of the code calls get_llm() and never imports a vendor SDK directly.
Switching between the mock, Gemini, OpenAI or Claude is one setting in .env.
"""

import os
from typing import Protocol, TypeVar

import litellm
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from app.llm.mock import mock_triage
from app.llm.schemas import MaintenanceTriage

load_dotenv()  # reads backend/.env if it exists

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
        raise NotImplementedError(f"MockLLM has no rule for {schema.__name__}")


class LiteLLMClient:
    """Calls a real model through LiteLLM, which speaks to 100+ providers."""

    def __init__(self, model: str, max_retries: int = 2):
        self.name = model
        self.model = model
        self.max_retries = max_retries

    def structured(self, system: str, user: str, schema: type[T]) -> T:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        last_error: Exception | None = None
        for _ in range(self.max_retries + 1):
            response = litellm.completion(
                model=self.model,
                messages=messages,
                response_format=schema,  # ask for JSON matching the Pydantic model
                temperature=0,  # as repeatable as possible
            )
            content = response.choices[0].message.content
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
    return LiteLLMClient(model=os.getenv("LLM_MODEL", "gemini/gemini-2.5-flash"))
