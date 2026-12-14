"""A deterministic stand-in for Gemini inside Google ADK.

It plays the same role as MockLLM: tests and offline demos run without an API key,
and every run behaves identically. It follows simple rules:

  1. On a new question, it "decides" which tool to call:
       - mentions of available units / bedrooms / vacancies -> list_available_units
       - anything else                                      -> search_policies
  2. After the tool returns, it writes an answer from the tool result,
     always citing the policy section it used.
"""

import json
import re
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

UNIT_WORDS = [
    "available",
    "vacant",
    "vacancy",
    "vacancies",
    "bedroom",
    "bedrooms",
    "units",
    "apartments",
    "floor plan",
]


# A mock uses no tokens; reporting zero keeps ADK's usage tracking quiet.
NO_USAGE = types.GenerateContentResponseUsageMetadata(
    prompt_token_count=0, candidates_token_count=0, total_token_count=0
)


def _response(part: types.Part) -> LlmResponse:
    return LlmResponse(content=types.Content(role="model", parts=[part]), usage_metadata=NO_USAGE)


def _text_response(text: str) -> LlmResponse:
    return _response(types.Part(text=text))


def _tool_call(name: str, args: dict) -> LlmResponse:
    return _response(types.Part(function_call=types.FunctionCall(name=name, args=args)))


class MockAdkLlm(BaseLlm):
    model: str = "mock"

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        last = llm_request.contents[-1]
        tool_result = next((p.function_response for p in last.parts if p.function_response), None)

        if tool_result is None:
            question = " ".join(p.text for p in last.parts if p.text)
            yield self._choose_tool(question)
        else:
            yield _text_response(self._answer(tool_result.name, tool_result.response))

    @staticmethod
    def _choose_tool(question: str) -> LlmResponse:
        text = question.lower()
        if any(w in text for w in UNIT_WORDS):
            args = {}
            match = re.search(r"(\d)\s*(?:-|\s)?(?:bed|br|bedroom)", text)
            if match:
                args["bedrooms"] = int(match.group(1))
            return _tool_call("list_available_units", args)
        return _tool_call("search_policies", {"query": question})

    @staticmethod
    def _answer(tool_name: str, response: dict) -> str:
        result = response.get("result", response)
        if isinstance(result, str):
            result = json.loads(result)

        if tool_name == "list_available_units":
            if not result:
                return "We don't have units matching that right now."
            lines = [
                f"Unit {u['id']}: {u['bedrooms']} bed / {u['bathrooms']:g} bath, "
                f"{u['sqft']} sq ft, ${u['rent']}/month, available {u['available_from']}"
                for u in result
            ]
            return "Here's what's available:\n" + "\n".join(lines)

        if not result:
            return (
                "I couldn't find that in our community policies. "
                "The leasing office can help: please call or stop by."
            )
        top = result[0]
        return f"{top['text']} [Source: {top['citation']}]"
