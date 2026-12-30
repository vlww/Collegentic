"""College research: one Claude call with web search per college.

Claude reads the college's official admissions pages and fills in one
schema: deadlines, school colors, website, and every discrete requirement
(each essay prompt, the testing policy, each recommendation rule...).

Results are cached by college name. `data/colleges.json` ships with the
server as a ready-made dataset (fill it with `scripts/prewarm.py`), and
anything researched at runtime is added to the in-memory cache, so the
same college is only ever researched once per server.
"""

from __future__ import annotations

import json
import os
import re
import threading
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app import llm

DATASET_PATH = Path(
    os.getenv("COLLEGE_DATASET", Path(__file__).resolve().parent.parent / "data" / "colleges.json")
)

REQUIREMENT_TYPES = (
    "essay",
    "recommendation",
    "testing",
    "deadline",
    "financial_aid",
    "portfolio",
    "interview",
    "major_specific",
)
APPLICATION_TYPES = ("CommonApp", "Coalition", "Direct")
CONFIDENCE = ("high", "medium", "low")
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "official_name": {
            "type": "string",
            "description": "The college's common official name, e.g. 'Georgia Institute of Technology'.",
        },
        "short_name": {
            "type": "string",
            "description": "What students call it, e.g. 'Georgia Tech'. Used for task titles.",
        },
        "aliases": {"type": "array", "items": {"type": "string"}},
        "website_domain": {
            "type": "string",
            "description": "The college's main domain, e.g. 'gatech.edu'.",
        },
        "application_type": {
            "type": ["string", "null"],
            "enum": [*APPLICATION_TYPES, None],
            "description": "CommonApp if it accepts the Common App, else Coalition or Direct.",
        },
        "primary_color_hex": {"type": ["string", "null"], "description": "#RRGGBB or null."},
        "secondary_color_hex": {"type": ["string", "null"], "description": "#RRGGBB or null."},
        "deadlines": {
            "type": "object",
            "description": "YYYY-MM-DD for the upcoming application cycle, or null if the college has none or you couldn't confirm it.",
            "properties": {
                "early_action": {"type": ["string", "null"]},
                "early_decision": {"type": ["string", "null"]},
                "regular_decision": {"type": ["string", "null"]},
                "financial_aid": {"type": ["string", "null"]},
            },
            "required": ["early_action", "early_decision", "regular_decision", "financial_aid"],
        },
        "requirements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": list(REQUIREMENT_TYPES)},
                    "description": {
                        "type": "string",
                        "description": "Concrete and specific: the exact essay prompt with its word limit, 'Regular Decision deadline: January 5', the testing policy, etc.",
                    },
                    "required": {"type": "boolean"},
                    "deadline": {"type": ["string", "null"], "description": "YYYY-MM-DD if this item has its own due date."},
                    "recommendation_count": {
                        "type": ["integer", "null"],
                        "description": "Only for type=recommendation: total letters this item covers.",
                    },
                    "confidence": {"type": "string", "enum": list(CONFIDENCE)},
                    "needs_verification": {
                        "type": "boolean",
                        "description": "True only if sources contradict each other or the info looks outdated.",
                    },
                    "source_indexes": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "0-based indexes into `sources` that back this item.",
                    },
                },
                "required": ["type", "description", "required", "confidence", "needs_verification", "source_indexes"],
            },
        },
        "sources": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "url": {"type": "string"},
                    "title": {"type": "string"},
                    "official": {"type": "boolean", "description": "True if it's on the college's own website."},
                    "excerpt": {"type": ["string", "null"], "description": "A short supporting snippet, in your own words."},
                },
                "required": ["url", "title", "official"],
            },
        },
    },
    "required": ["official_name", "short_name", "website_domain", "deadlines", "requirements", "sources"],
}

SYSTEM = """You are Collegentic's college research agent. You help high school
students applying to US colleges by finding the exact application
requirements for one college, from the college's own official pages.

Rules:
- Search the college's official admissions pages first (its own .edu site).
  Use other sites only to fill gaps, and mark them official=false.
- Record each discrete requirement separately: each essay or short-answer
  prompt is its own item (with its exact wording and word limit), each
  deadline is its own item, the testing policy is one item, each
  recommendation rule is one item, plus any portfolio, interview, financial
  aid or major-specific requirement.
- Dates are for the upcoming application cycle. Pages often say just
  "November 1"; fill in the year from today's date (this cycle's year if
  that date hasn't passed yet, otherwise next year's).
- Never invent a requirement, prompt, date or number. If you couldn't confirm
  something, leave it out or mark it confidence=low and needs_verification=true.
- Write descriptions as plain sentences: no markdown, no em dashes.
- Only list sources you actually opened in your searches."""


_lock = threading.Lock()
_cache: dict[str, dict[str, Any]] | None = None


def normalize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9& ]+", " ", name.lower())
    cleaned = re.sub(r"\b(the|of|at)\b", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _load_cache() -> dict[str, dict[str, Any]]:
    global _cache
    if _cache is None:
        try:
            _cache = json.loads(DATASET_PATH.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            _cache = {}
    return _cache


def cached(name: str) -> dict[str, Any] | None:
    with _lock:
        return _load_cache().get(normalize_name(name))


def remember(name: str, result: dict[str, Any]) -> None:
    keys = {normalize_name(name), normalize_name(result["college"]["name"])}
    keys.update(normalize_name(a) for a in result["college"].get("aliases", []))
    with _lock:
        cache = _load_cache()
        for key in keys:
            if key:
                cache[key] = result


def save_dataset() -> None:
    with _lock:
        DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
        DATASET_PATH.write_text(json.dumps(_load_cache(), indent=1, sort_keys=True))


def _iso_date(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    match = _DATE_RE.match(value.strip())
    if not match:
        return None
    try:
        day = date(int(match[1]), int(match[2]), int(match[3]))
    except ValueError:
        return None
    return f"{day.isoformat()}T00:00:00Z"


def _hex(value: Any) -> str | None:
    return value.upper() if isinstance(value, str) and _HEX_RE.match(value) else None


def _domain(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    host = urlparse(raw if "//" in raw else f"//{raw}").hostname or ""
    host = host.removeprefix("www.")
    return host if "." in host else None


def _same_site(url: str, domain: str | None) -> bool:
    host = (urlparse(url).hostname or "").removeprefix("www.")
    return bool(domain) and (host == domain or host.endswith(f".{domain}"))


def _clean_text(value: Any) -> str:
    text = str(value or "").replace("\u2014", ", ").replace("**", "")
    return re.sub(r"\s+", " ", text).strip()


def normalize(raw: dict[str, Any], seen_urls: dict[str, str] | None, requested_name: str) -> dict[str, Any]:
    """Turns Claude's raw schema output into the shape the frontend stores,
    dropping anything malformed: bad dates, bad colors, unknown requirement
    types, and sources Claude didn't actually see in its searches."""
    domain = _domain(raw.get("website_domain"))

    sources_out: list[dict[str, Any]] = []
    index_map: dict[int, int] = {}
    for i, src in enumerate(raw.get("sources") or []):
        url = str((src or {}).get("url") or "").strip()
        if not url.startswith("http"):
            continue
        if seen_urls is not None and url not in seen_urls:
            continue  # never cite a page Claude didn't actually open
        index_map[i] = len(sources_out)
        # Trust the URL over Claude's own label when we know the college's domain.
        official = _same_site(url, domain) if domain else bool(src.get("official"))
        sources_out.append(
            {
                "url": url,
                "title": _clean_text(src.get("title") or (seen_urls or {}).get(url) or url),
                "official": official,
                "confidence": "high" if official else "medium",
                "excerpt": _clean_text(src.get("excerpt")) or None,
            }
        )

    requirements: list[dict[str, Any]] = []
    seen_descriptions: set[str] = set()
    for item in raw.get("requirements") or []:
        req_type = str(item.get("type") or "").strip().lower()
        description = _clean_text(item.get("description"))
        if req_type not in REQUIREMENT_TYPES or not description:
            continue
        key = f"{req_type}:{description.lower()}"
        if key in seen_descriptions:
            continue
        seen_descriptions.add(key)
        confidence = item.get("confidence") if item.get("confidence") in CONFIDENCE else "medium"
        count = item.get("recommendation_count")
        requirements.append(
            {
                "type": req_type,
                "description": description,
                "required": bool(item.get("required", True)),
                "deadline": _iso_date(item.get("deadline")),
                "recommendationCount": int(count)
                if req_type == "recommendation" and isinstance(count, int) and 0 < count < 10
                else (1 if req_type == "recommendation" else None),
                "confidence": confidence,
                "needsVerification": bool(item.get("needs_verification", False)),
                "sourceIndexes": sorted(
                    {index_map[i] for i in item.get("source_indexes") or [] if isinstance(i, int) and i in index_map}
                ),
            }
        )

    deadlines_raw = raw.get("deadlines") or {}
    app_type = raw.get("application_type")
    name = _clean_text(raw.get("official_name")) or requested_name.strip()
    short = _clean_text(raw.get("short_name")) or name
    aliases = {_clean_text(a) for a in raw.get("aliases") or [] if _clean_text(a)}
    aliases.update({short, requested_name.strip()})
    aliases.discard(name)

    return {
        "college": {
            "name": name,
            "shortName": short,
            "aliases": sorted(a for a in aliases if a),
            "applicationType": app_type if app_type in APPLICATION_TYPES else None,
            "website": domain,
            "logoUrl": f"https://www.google.com/s2/favicons?domain={domain}&sz=128" if domain else None,
            "schoolColors": {
                "primary": _hex(raw.get("primary_color_hex")),
                "secondary": _hex(raw.get("secondary_color_hex")),
            },
            "deadlines": {
                "ea": _iso_date(deadlines_raw.get("early_action")),
                "ed": _iso_date(deadlines_raw.get("early_decision")),
                "rd": _iso_date(deadlines_raw.get("regular_decision")),
                "financialAid": _iso_date(deadlines_raw.get("financial_aid")),
            },
        },
        "requirements": requirements,
        "sources": sources_out,
        "researchedAt": datetime.now(UTC).isoformat(),
    }


def research_college(name: str, *, use_cache: bool = True) -> dict[str, Any]:
    if use_cache and (hit := cached(name)) is not None:
        return {**hit, "cached": True}
    today = date.today().isoformat()
    result = llm.call_tool(
        system=SYSTEM,
        prompt=(
            f"Today's date is {today}. Research the application requirements for: {name}\n\n"
            "Search its official admissions pages, then call save_research with everything you found."
        ),
        tool_name="save_research",
        tool_description="Save the structured research for this college.",
        schema=SCHEMA,
        web_search=True,
        max_tokens=12000,
    )
    normalized = normalize(result.data, result.seen_urls, name)
    remember(name, normalized)
    return {**normalized, "cached": False}
