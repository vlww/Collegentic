"""Task planning: turns one college's requirements into a short list of
concrete tasks (one per actionable requirement).

Claude writes the titles and one-line descriptions. If Claude isn't
available, or skips a requirement, a plain rule-based task fills the gap,
so every actionable requirement always ends up with exactly one task.
"""

from __future__ import annotations

from typing import Any

from app import llm

ACTIONABLE = ("essay", "recommendation", "testing", "financial_aid", "portfolio", "interview", "major_specific")

_DEFAULT_TITLE = {
    "essay": "Essay",
    "recommendation": "Recommendations",
    "testing": "Test Scores",
    "financial_aid": "Financial Aid",
    "portfolio": "Portfolio",
    "interview": "Interview",
    "major_specific": "Major Requirement",
}
_DEFAULT_DESCRIPTION = {
    "essay": "Draft and polish this essay.",
    "recommendation": "Ask your recommenders early.",
    "testing": "Decide whether to send scores.",
    "financial_aid": "Submit the financial aid forms.",
    "portfolio": "Prepare and upload your portfolio.",
    "interview": "Schedule and prepare for the interview.",
    "major_specific": "Complete this program requirement.",
}
_DEFAULT_MINUTES = {
    "essay": 120,
    "recommendation": 15,
    "testing": 20,
    "financial_aid": 90,
    "portfolio": 240,
    "interview": 60,
    "major_specific": 60,
}

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "tasks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "source_requirement_id": {"type": "string"},
                    "title": {
                        "type": "string",
                        "description": "About 3 words: the college's short name plus a 1-2 word type, e.g. 'Georgia Tech Personal Statement', 'Texas A&M Short Answer 1'. No verbs, no colons.",
                    },
                    "description": {
                        "type": "string",
                        "description": "One plain sentence, 7 words or fewer, e.g. 'Explain briefly why you're applying.'",
                    },
                    "estimated_minutes": {"type": "integer"},
                },
                "required": ["source_requirement_id", "title", "description", "estimated_minutes"],
            },
        }
    },
    "required": ["tasks"],
}

SYSTEM = """You are Collegentic's task planning agent. Turn a college's
application requirements into concrete tasks a student can actually do.

Rules:
- Exactly ONE task per requirement you are given; never split one.
- source_requirement_id must be the exact id of that requirement.
- title: about 3 words, the college's short name plus a 1-2 word type
  (e.g. "Rice Why Rice Essay", "MIT Short Answer 2", "Baylor Recommendations").
- description: one plain sentence of 7 words or fewer. Never mention
  uncertainty or verification.
- estimated_minutes: a realistic focused-work estimate (an essay draft
  60-180, requesting a recommendation 10-20, most admin tasks are short)."""


def _fallback_task(requirement: dict[str, Any], short_name: str, number: int | None = None) -> dict[str, Any]:
    req_type = requirement["type"]
    suffix = f" {number}" if number else ""
    return {
        "title": f"{short_name} {_DEFAULT_TITLE[req_type]}{suffix}",
        "description": _DEFAULT_DESCRIPTION[req_type],
        "estimatedMinutes": _DEFAULT_MINUTES[req_type],
    }


def plan_tasks(college: dict[str, Any], requirements: list[dict[str, Any]]) -> dict[str, Any]:
    """Returns {"tasks": [...], "usedAI": bool}. Each task carries everything
    the frontend needs except its id and collegeId."""
    short_name = (college.get("shortName") or college.get("name") or "College").strip()
    actionable = [r for r in requirements if r.get("type") in ACTIONABLE and r.get("id")]
    if not actionable:
        return {"tasks": [], "usedAI": False}

    planned: dict[str, dict[str, Any]] = {}
    used_ai = False
    if llm.has_key():
        listing = "\n".join(
            f"- id={r['id']} | type={r['type']} | required={bool(r.get('required', True))} | {r.get('description', '')}"
            for r in actionable
        )
        try:
            result = llm.call_tool(
                system=SYSTEM,
                prompt=f"College: {college.get('name')} (short name: {short_name})\n\nREQUIREMENTS:\n{listing}",
                tool_name="save_tasks",
                tool_description="Save one task per requirement.",
                schema=SCHEMA,
                model=llm.FAST_MODEL,
                max_tokens=4000,
            )
            used_ai = True
            known = {r["id"] for r in actionable}
            for item in result.data.get("tasks") or []:
                rid = item.get("source_requirement_id")
                title = str(item.get("title") or "").strip().rstrip(".")
                if rid in known and rid not in planned and title:
                    minutes = item.get("estimated_minutes")
                    planned[rid] = {
                        "title": title.replace(":", ""),
                        "description": str(item.get("description") or "").strip() or None,
                        "estimatedMinutes": minutes if isinstance(minutes, int) and 0 < minutes <= 600 else None,
                    }
        except llm.RECOVERABLE:
            planned = {}

    # Number rule-based titles when a college has several of one type
    # ("Rice Essay 1", "Rice Essay 2").
    type_counts: dict[str, int] = {}
    for r in actionable:
        type_counts[r["type"]] = type_counts.get(r["type"], 0) + 1
    seen_types: dict[str, int] = {}
    tasks = []
    for requirement in actionable:
        seen_types[requirement["type"]] = seen_types.get(requirement["type"], 0) + 1
        number = seen_types[requirement["type"]] if type_counts[requirement["type"]] > 1 else None
        task = planned.get(requirement["id"]) or _fallback_task(requirement, short_name, number)
        tasks.append(
            {
                **task,
                "category": requirement["type"],
                "deadline": requirement.get("deadline"),
                "required": bool(requirement.get("required", True)),
                "sourceRequirementId": requirement["id"],
            }
        )
    return {"tasks": tasks, "usedAI": used_ai}
