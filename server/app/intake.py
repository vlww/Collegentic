"""College intake: turns whatever a student typed ("ut austin, georgia tech
and rice") into a clean list of college names to research."""

from __future__ import annotations

import re
from typing import Any

from app import llm

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "colleges": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Each US college the student named, as its common official name, in the order given. No duplicates.",
        },
        "unclear": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Anything the student typed that might be a college but you can't tell which one.",
        },
    },
    "required": ["colleges", "unclear"],
}

SYSTEM = """You read a high school student's message and list the US colleges
they want to apply to. Expand nicknames and abbreviations to the college's
common official name (e.g. "ut austin" -> "The University of Texas at
Austin", "gt" -> "Georgia Institute of Technology"). Ignore anything that
isn't a college. If a name is ambiguous (e.g. "Miami" could be several
schools), put it in `unclear` instead of guessing."""

_SPLIT_RE = re.compile(r"\s*(?:,|;|\n|\band\b|&(?=\s))\s*", re.IGNORECASE)


def split_names(message: str) -> list[str]:
    """Rule-based fallback: split on commas, semicolons, new lines and 'and'."""
    names: list[str] = []
    for part in _SPLIT_RE.split(message):
        name = part.strip(" .!?").strip()
        if len(name) >= 2 and name.lower() not in {n.lower() for n in names}:
            names.append(name)
    return names


def parse_colleges(message: str, existing: list[str] | None = None) -> dict[str, Any]:
    existing_lower = {e.lower() for e in existing or []}
    colleges: list[str] = []
    unclear: list[str] = []
    used_ai = False
    if llm.has_key():
        try:
            result = llm.call_tool(
                system=SYSTEM,
                prompt=message,
                tool_name="save_colleges",
                tool_description="Save the colleges the student named.",
                schema=SCHEMA,
                model=llm.FAST_MODEL,
                max_tokens=1000,
            )
            colleges = [str(c).strip() for c in result.data.get("colleges") or [] if str(c).strip()]
            unclear = [str(c).strip() for c in result.data.get("unclear") or [] if str(c).strip()]
            used_ai = True
        except llm.RECOVERABLE:
            colleges = []
    if not used_ai:
        colleges = split_names(message)

    seen: set[str] = set()
    fresh: list[str] = []
    for name in colleges:
        key = name.lower()
        if key in seen or key in existing_lower:
            continue
        seen.add(key)
        fresh.append(name)
    return {"colleges": fresh[:12], "unclear": unclear, "usedAI": used_ai}
