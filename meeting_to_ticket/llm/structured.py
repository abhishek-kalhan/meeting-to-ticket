"""Get a validated Pydantic object back from Claude, using forced tool use + retries.

How it works:
1. The Pydantic schema becomes the input format of a single "tool".
2. tool_choice forces Claude to answer by calling that tool, so the reply is structured data.
3. Pydantic validates the data. If it fails, the error is sent back to Claude as a
   tool_result with is_error=True, and Claude gets another try (up to max_retries).
"""

from __future__ import annotations

import copy
import logging
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ..config import get_settings
from .client import get_client

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class StructuredOutputError(RuntimeError):
    """Claude did not return valid data after all retries."""


def schema_for_tool(model: type[BaseModel]) -> dict[str, Any]:
    """Pydantic's JSON schema with $defs references inlined, so the tool schema is self-contained."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {})

    def resolve(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                target = resolve(copy.deepcopy(defs[node["$ref"].split("/")[-1]]))
                extras = {k: resolve(v) for k, v in node.items() if k != "$ref"}
                return {**target, **extras}
            return {k: resolve(v) for k, v in node.items()}
        if isinstance(node, list):
            return [resolve(item) for item in node]
        return node

    return resolve(schema)


def call_with_schema(
    *,
    prompt: str,
    schema: type[T],
    tool_name: str,
    tool_description: str,
    system: str | None = None,
    max_tokens: int = 2000,
    client: Any | None = None,
    model: str | None = None,
    max_retries: int | None = None,
) -> T:
    settings = get_settings()
    client = client or get_client()
    model = model or settings.claude_model
    max_retries = max_retries or settings.max_retries

    tool = {"name": tool_name, "description": tool_description, "input_schema": schema_for_tool(schema)}
    messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
    request: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "tools": [tool],
        "tool_choice": {"type": "tool", "name": tool_name},
    }
    if system:
        request["system"] = system

    last_error = "no attempts made"
    for attempt in range(1, max_retries + 1):
        response = client.messages.create(messages=messages, **request)
        tool_use = next((block for block in response.content if block.type == "tool_use"), None)

        if tool_use is None:
            last_error = "Claude did not call the tool"
            logger.warning("Attempt %d/%d: %s", attempt, max_retries, last_error)
            continue

        try:
            return schema.model_validate(tool_use.input)
        except ValidationError as err:
            last_error = str(err)
            logger.warning("Attempt %d/%d: invalid %s output, retrying", attempt, max_retries, schema.__name__)
            messages.append({"role": "assistant", "content": response.content})
            messages.append({
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "is_error": True,
                    "content": f"Validation failed:\n{err}\n\nCall {tool_name} again with corrected input.",
                }],
            })

    raise StructuredOutputError(f"No valid {schema.__name__} after {max_retries} attempts. Last error: {last_error}")
