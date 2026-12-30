"""Thin wrapper around the Claude API.

Every AI step in Collegentic asks Claude to fill in one JSON schema, using a
single tool whose input is that schema. That gives us structured output
without parsing free text. Research also gets Claude's web search tool, so
it can read official admissions pages before filling the schema in.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import anthropic

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
FAST_MODEL = os.getenv("ANTHROPIC_FAST_MODEL", "claude-haiku-5-5")
WEB_SEARCH_TOOL = os.getenv("ANTHROPIC_WEB_SEARCH_TOOL", "web_search_20250305")
MAX_TURNS = 6


class LLMUnavailable(RuntimeError):
    """No API key is configured, so AI steps can't run."""


class LLMError(RuntimeError):
    """Claude answered, but never filled in the schema we asked for."""


# Anything that means "no usable AI answer this time": callers with a
# rule-based fallback catch these and use it instead.
RECOVERABLE: tuple[type[Exception], ...] = (LLMError, LLMUnavailable, anthropic.APIError)


@dataclass
class ToolResult:
    data: dict[str, Any]
    seen_urls: dict[str, str] = field(default_factory=dict)  # url -> page title


def has_key() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))


_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if not has_key():
        raise LLMUnavailable("ANTHROPIC_API_KEY is not set")
    if _client is None:
        _client = anthropic.Anthropic(timeout=180.0, max_retries=2)
    return _client


def _collect_search_urls(content: list[Any], seen: dict[str, str]) -> None:
    for block in content:
        if getattr(block, "type", None) != "web_search_tool_result":
            continue
        results = getattr(block, "content", None)
        if not isinstance(results, list):
            continue  # an error result, not a list of pages
        for result in results:
            url = getattr(result, "url", None)
            if url:
                seen[url] = getattr(result, "title", "") or url


def call_tool(
    *,
    system: str,
    prompt: str,
    tool_name: str,
    tool_description: str,
    schema: dict[str, Any],
    model: str | None = None,
    web_search: bool = False,
    max_searches: int = 6,
    max_tokens: int = 8000,
) -> ToolResult:
    """Runs one conversation until Claude calls `tool_name`, and returns the
    tool input. With `web_search`, Claude may search first; the URLs it
    actually saw are returned too, so callers can drop any source it didn't
    really read."""
    tools: list[dict[str, Any]] = [
        {"name": tool_name, "description": tool_description, "input_schema": schema}
    ]
    if web_search:
        tools.insert(
            0, {"type": WEB_SEARCH_TOOL, "name": "web_search", "max_uses": max_searches}
        )
        tool_choice: dict[str, Any] = {"type": "auto"}
    else:
        tool_choice = {"type": "tool", "name": tool_name}

    messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
    seen: dict[str, str] = {}
    for _ in range(MAX_TURNS):
        response = client().messages.create(
            model=model or MODEL,
            max_tokens=max_tokens,
            system=system,
            tools=tools,
            tool_choice=tool_choice,
            messages=messages,
        )
        _collect_search_urls(response.content, seen)
        for block in response.content:
            if getattr(block, "type", None) == "tool_use" and block.name == tool_name:
                return ToolResult(data=dict(block.input), seen_urls=seen)

        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "pause_turn":
            continue  # a long search turn; let Claude carry on
        # Claude stopped without filling the schema: ask it to now, and force it.
        messages.append(
            {
                "role": "user",
                "content": f"Now call {tool_name} with everything you found.",
            }
        )
        tool_choice = {"type": "tool", "name": tool_name}
    raise LLMError(f"Claude never called {tool_name}")
