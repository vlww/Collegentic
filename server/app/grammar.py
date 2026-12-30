"""Grammar check for the Essay Editor: grammar, spelling and punctuation
only, never style or content. Every issue's `original` must appear verbatim
in the essay, because the editor finds and highlights it by exact match."""

from __future__ import annotations

from typing import Any

from app import llm

MAX_CHARS = 20000

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "original": {"type": "string", "description": "The exact mistaken text, copied character for character from the essay."},
                    "suggestion": {"type": "string", "description": "The corrected replacement text."},
                    "explanation": {"type": "string", "description": "One short sentence on why it's a mistake."},
                },
                "required": ["original", "suggestion", "explanation"],
            },
        }
    },
    "required": ["issues"],
}

SYSTEM = """You are a careful grammar checker for college application essays.
Read the essay sentence by sentence and report every grammar, spelling and
punctuation mistake, including simple typos, wrong verb tense,
subject-verb agreement and missing or wrong punctuation. Never comment on
tone, content, structure or word choice unless it is a real grammatical
error. Keep each `original` short (just the mistaken words plus a little
context if needed) and copy it exactly from the essay. If there are no
mistakes, return an empty list."""


def grounded(issues: list[dict[str, Any]], text: str) -> list[dict[str, Any]]:
    """Keeps only issues the editor can actually highlight and fix."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for issue in issues:
        original = str(issue.get("original") or "")
        suggestion = str(issue.get("suggestion") or "")
        if not original.strip() or original == suggestion or original not in text or original in seen:
            continue
        seen.add(original)
        out.append(
            {
                "original": original,
                "suggestion": suggestion,
                "explanation": str(issue.get("explanation") or "").strip(),
            }
        )
    return out


def check_grammar(text: str) -> list[dict[str, Any]]:
    text = text[:MAX_CHARS]
    if not text.strip():
        return []
    result = llm.call_tool(
        system=SYSTEM,
        prompt=f"ESSAY:\n{text}",
        tool_name="report_issues",
        tool_description="Report the grammar, spelling and punctuation mistakes.",
        schema=SCHEMA,
        model=llm.FAST_MODEL,
        max_tokens=4000,
    )
    return grounded(result.data.get("issues") or [], text)
