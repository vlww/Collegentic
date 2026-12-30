"""Cross-college conflict detection: problems that only exist because a
student is applying to several schools at once (deadlines bunched together,
not enough recommenders, clashing testing or financial aid rules).

The frontend sends a compact summary of the student's colleges. Two rules
run in code (deadline clusters and recommender gaps), and Claude reads the
testing, recommendation and financial aid rules for subtler clashes.
Without Claude, the rule-based conflicts are still returned.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from app import llm

CLUSTER_WINDOW_DAYS = 5
TYPES = ("recommendation", "deadline", "testing", "financialAid")

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "conflicts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": list(TYPES)},
                    "college_ids": {"type": "array", "items": {"type": "string"}},
                    "description": {"type": "string"},
                    "recommendation": {"type": "string"},
                    "severity": {"type": "string", "enum": ["low", "medium", "high"]},
                    "related_requirement_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["type", "college_ids", "description", "recommendation", "severity"],
            },
        }
    },
    "required": ["conflicts"],
}

SYSTEM = """You are Collegentic's conflict agent. Compare a student's colleges
and report only CROSS-COLLEGE conflicts: problems that exist because the
student applies to several schools at once. A single college's own rule is
never a conflict on its own.

Look for clashing recommendation rules (e.g. one school wants a STEM
teacher, another wants two teachers from different subjects), testing
policy clashes worth planning around, and financial aid tensions (e.g. a
CSS Profile at some schools, FAFSA only at others, or an aid deadline
earlier than the application deadline).

Do NOT report deadline clusters or recommender shortages; those are
already handled. Every college id and requirement id must be copied from
the data. A conflict needs at least 2 colleges. If there's nothing
genuine, return an empty list. Write short plain sentences, no markdown,
no em dashes."""


def _parse_day(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value[:10]) if value else None
    except ValueError:
        return None


def rule_based(colleges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []

    dated = sorted(
        ((c, d) for c in colleges if (d := _parse_day(c.get("earliestDeadline")))),
        key=lambda pair: pair[1],
    )
    cluster: list[tuple[dict[str, Any], date]] = []
    clusters: list[list[tuple[dict[str, Any], date]]] = []
    for entry in dated:
        if cluster and (entry[1] - cluster[-1][1]).days <= CLUSTER_WINDOW_DAYS:
            cluster.append(entry)
        else:
            if len(cluster) >= 2:
                clusters.append(cluster)
            cluster = [entry]
    if len(cluster) >= 2:
        clusters.append(cluster)
    for group in clusters:
        names = ", ".join(c["name"] for c, _ in group)
        span = (group[-1][1] - group[0][1]).days
        first = group[0][1].strftime("%B %-d")
        conflicts.append(
            {
                "type": "deadline",
                "collegeIds": [c["id"] for c, _ in group],
                "description": f"{names} are all due within {span or 1} day(s) of each other, starting {first}.",
                "recommendation": "Finish the shared pieces first and aim to submit the earliest one a week ahead.",
                "severity": "high" if len(group) >= 3 else "medium",
                "relatedRequirementIds": [],
            }
        )

    short = [c for c in colleges if int(c.get("recommendationGap") or 0) > 0]
    if len(short) >= 2:
        names = ", ".join(c["name"] for c in short)
        conflicts.append(
            {
                "type": "recommendation",
                "collegeIds": [c["id"] for c in short],
                "description": f"{names} each need more recommendation letters than you have recommenders lined up for.",
                "recommendation": "Ask your recommenders now and tell each one every school they'll be sent to.",
                "severity": "high",
                "relatedRequirementIds": [
                    r["id"] for c in short for r in c.get("recommendationRequirements") or [] if r.get("id")
                ],
            }
        )
    return conflicts


def detect_conflicts(colleges: list[dict[str, Any]]) -> dict[str, Any]:
    conflicts = rule_based(colleges)
    used_ai = False
    has_rules = any(
        c.get(key) for c in colleges for key in ("recommendationRequirements", "testingRequirements", "financialAidRequirements")
    )
    if llm.has_key() and len(colleges) >= 2 and has_rules:
        known_colleges = {c["id"] for c in colleges}
        known_requirements = {
            r["id"]
            for c in colleges
            for key in ("recommendationRequirements", "testingRequirements", "financialAidRequirements")
            for r in c.get(key) or []
            if r.get("id")
        }
        lines = []
        for c in colleges:
            lines.append(f"College id={c['id']} name={c['name']}")
            for key, label in (
                ("recommendationRequirements", "recommendation"),
                ("testingRequirements", "testing"),
                ("financialAidRequirements", "financial aid"),
            ):
                for r in c.get(key) or []:
                    lines.append(f"  - [{label}] requirement id={r.get('id')}: {r.get('description')}")
        try:
            result = llm.call_tool(
                system=SYSTEM,
                prompt="\n".join(lines),
                tool_name="save_conflicts",
                tool_description="Save the cross-college conflicts you found.",
                schema=SCHEMA,
                model=llm.FAST_MODEL,
                max_tokens=3000,
            )
            used_ai = True
            for item in result.data.get("conflicts") or []:
                ids = [cid for cid in item.get("college_ids") or [] if cid in known_colleges]
                kind = item.get("type")
                if len(set(ids)) < 2 or kind not in TYPES or kind == "deadline":
                    continue
                conflicts.append(
                    {
                        "type": kind,
                        "collegeIds": sorted(set(ids)),
                        "description": str(item.get("description") or "").strip(),
                        "recommendation": str(item.get("recommendation") or "").strip(),
                        "severity": item.get("severity") if item.get("severity") in ("low", "medium", "high") else "medium",
                        "relatedRequirementIds": [
                            rid for rid in item.get("related_requirement_ids") or [] if rid in known_requirements
                        ],
                    }
                )
        except llm.RECOVERABLE:
            used_ai = False
    return {"conflicts": conflicts, "usedAI": used_ai}
