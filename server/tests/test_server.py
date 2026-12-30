"""Server tests. Claude is never called: every AI step is faked, so these
check what we do with Claude's answers (validation, fallbacks, caching)."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import conflicts, grammar, intake, llm, main, planning, research


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(research, "DATASET_PATH", tmp_path / "colleges.json")
    monkeypatch.setattr(research, "_cache", None)
    main._hits.clear()
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def fake_tool(monkeypatch, data, seen_urls=None):
    calls = []

    def call_tool(**kwargs):
        calls.append(kwargs)
        return llm.ToolResult(data=data, seen_urls=seen_urls or {})

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(llm, "call_tool", call_tool)
    return calls


RAW_RESEARCH = {
    "official_name": "Rice University",
    "short_name": "Rice",
    "aliases": ["Rice"],
    "website_domain": "https://www.rice.edu/",
    "application_type": "CommonApp",
    "primary_color_hex": "#00205b",
    "secondary_color_hex": "blue",
    "deadlines": {
        "early_action": None,
        "early_decision": "2026-11-01",
        "regular_decision": "2027-01-04",
        "financial_aid": "not a date",
    },
    "requirements": [
        {"type": "essay", "description": "Why Rice? 150 words maximum.", "required": True,
         "confidence": "high", "needs_verification": False, "source_indexes": [0, 1]},
        {"type": "essay", "description": "Why Rice? 150 words maximum.", "required": True,
         "confidence": "high", "needs_verification": False, "source_indexes": [0]},
        {"type": "recommendation", "description": "Two teacher letters \u2014 one from math or science.",
         "required": True, "recommendation_count": 2, "confidence": "high",
         "needs_verification": False, "source_indexes": [0]},
        {"type": "vibes", "description": "Be cool.", "required": True,
         "confidence": "high", "needs_verification": False, "source_indexes": []},
    ],
    "sources": [
        {"url": "https://admission.rice.edu/apply", "title": "Apply", "official": True},
        {"url": "https://made-up.example.com/rice", "title": "Never opened", "official": False},
    ],
}


def test_research_normalizes_and_drops_bad_data(monkeypatch):
    fake_tool(monkeypatch, RAW_RESEARCH, {"https://admission.rice.edu/apply": "Apply | Rice"})
    result = research.research_college("rice")

    college = result["college"]
    assert college["name"] == "Rice University"
    assert college["website"] == "rice.edu"
    assert college["schoolColors"] == {"primary": "#00205B", "secondary": None}
    assert college["deadlines"]["ed"] == "2026-11-01T00:00:00Z"
    assert college["deadlines"]["financialAid"] is None
    assert "rice.edu" in college["logoUrl"]

    # The duplicate essay and the unknown "vibes" type are dropped.
    assert [r["type"] for r in result["requirements"]] == ["essay", "recommendation"]
    assert result["requirements"][1]["recommendationCount"] == 2
    assert "\u2014" not in result["requirements"][1]["description"]

    # A source Claude never opened is dropped, and indexes are remapped.
    assert [s["url"] for s in result["sources"]] == ["https://admission.rice.edu/apply"]
    assert result["sources"][0]["official"] is True
    assert result["requirements"][0]["sourceIndexes"] == [0]


def test_research_is_cached_by_name_and_alias(monkeypatch):
    calls = fake_tool(monkeypatch, RAW_RESEARCH, {"https://admission.rice.edu/apply": "Apply"})
    first = research.research_college("Rice University")
    second = research.research_college("rice")
    assert len(calls) == 1
    assert first["cached"] is False and second["cached"] is True


def test_research_route_without_key_is_503():
    response = TestClient(main.app).post("/api/research", json={"name": "Rice University"})
    assert response.status_code == 503


def test_research_route_rate_limited(monkeypatch):
    fake_tool(monkeypatch, RAW_RESEARCH, {"https://admission.rice.edu/apply": "Apply"})
    monkeypatch.setitem(main._LIMITS, "research", 2)
    client = TestClient(main.app)
    codes = [client.post("/api/research", json={"name": "Rice"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


REQUIREMENTS = [
    {"id": "r1", "type": "essay", "description": "Why Rice? 150 words.", "required": True},
    {"id": "r2", "type": "recommendation", "description": "Two teacher letters.", "required": True},
    {"id": "r3", "type": "deadline", "description": "RD deadline January 4.", "required": True},
]


def test_plan_without_ai_makes_one_task_per_actionable_requirement():
    plan = planning.plan_tasks({"name": "Rice University", "shortName": "Rice"}, REQUIREMENTS)
    assert plan["usedAI"] is False
    assert [t["sourceRequirementId"] for t in plan["tasks"]] == ["r1", "r2"]
    assert plan["tasks"][0]["title"] == "Rice Essay"


def test_plan_fallback_numbers_repeated_types():
    reqs = REQUIREMENTS + [{"id": "r4", "type": "essay", "description": "Another essay.", "required": False}]
    plan = planning.plan_tasks({"name": "Rice University", "shortName": "Rice"}, reqs)
    assert [t["title"] for t in plan["tasks"]] == ["Rice Essay 1", "Rice Recommendations", "Rice Essay 2"]


def test_plan_keeps_ai_titles_and_fills_gaps(monkeypatch):
    fake_tool(
        monkeypatch,
        {"tasks": [
            {"source_requirement_id": "r1", "title": "Rice Why Rice Essay", "description": "Say why Rice fits you.", "estimated_minutes": 90},
            {"source_requirement_id": "invented", "title": "Nope", "description": "x", "estimated_minutes": 5},
        ]},
    )
    plan = planning.plan_tasks({"name": "Rice University", "shortName": "Rice"}, REQUIREMENTS)
    titles = {t["sourceRequirementId"]: t["title"] for t in plan["tasks"]}
    assert titles == {"r1": "Rice Why Rice Essay", "r2": "Rice Recommendations"}


def test_intake_fallback_splits_names():
    result = intake.parse_colleges("MIT, Rice and Georgia Tech\nRice", existing=["mit"])
    assert result["colleges"] == ["Rice", "Georgia Tech"]


def test_intake_uses_ai_names(monkeypatch):
    fake_tool(monkeypatch, {"colleges": ["The University of Texas at Austin"], "unclear": ["Miami"]})
    result = intake.parse_colleges("ut austin and miami")
    assert result == {"colleges": ["The University of Texas at Austin"], "unclear": ["Miami"], "usedAI": True}


COLLEGES = [
    {"id": "a", "name": "A", "earliestDeadline": "2027-01-01", "recommendationGap": 1,
     "recommendationRequirements": [{"id": "ra", "description": "2 teacher letters"}]},
    {"id": "b", "name": "B", "earliestDeadline": "2027-01-04", "recommendationGap": 2,
     "recommendationRequirements": [{"id": "rb", "description": "1 STEM teacher letter"}]},
    {"id": "c", "name": "C", "earliestDeadline": "2027-03-01", "recommendationGap": 0},
]


def test_rule_based_conflicts():
    found = conflicts.rule_based(COLLEGES)
    kinds = {c["type"]: c for c in found}
    assert kinds["deadline"]["collegeIds"] == ["a", "b"]
    assert kinds["recommendation"]["collegeIds"] == ["a", "b"]
    assert kinds["recommendation"]["relatedRequirementIds"] == ["ra", "rb"]


def test_ai_conflicts_are_validated(monkeypatch):
    fake_tool(monkeypatch, {"conflicts": [
        {"type": "recommendation", "college_ids": ["a", "b"], "description": "Different recommender asks.",
         "recommendation": "Pick one STEM teacher.", "severity": "medium", "related_requirement_ids": ["ra", "zzz"]},
        {"type": "testing", "college_ids": ["a", "ghost"], "description": "x", "recommendation": "y", "severity": "low"},
    ]})
    result = conflicts.detect_conflicts(COLLEGES)
    ai = [c for c in result["conflicts"] if c["description"] == "Different recommender asks."]
    assert len(ai) == 1 and ai[0]["relatedRequirementIds"] == ["ra"]
    assert not any("ghost" in c["collegeIds"] for c in result["conflicts"])


def test_grammar_keeps_only_highlightable_issues():
    text = "I has a dream. Their going home."
    issues = grammar.grounded(
        [
            {"original": "I has", "suggestion": "I have", "explanation": "Agreement."},
            {"original": "Their going", "suggestion": "They're going", "explanation": "Wrong word."},
            {"original": "not in essay", "suggestion": "x", "explanation": "x"},
            {"original": "I has", "suggestion": "I have", "explanation": "Duplicate."},
        ],
        text,
    )
    assert [i["original"] for i in issues] == ["I has", "Their going"]


def test_health_reports_ai_status():
    assert TestClient(main.app).get("/api/health").json()["ai"] is False


# --- the Claude loop itself, with a fake Anthropic client --------------------


def _block(**kwargs):
    return SimpleNamespace(**kwargs)


def test_call_tool_follows_pause_turn_and_collects_search_urls(monkeypatch):
    responses = [
        SimpleNamespace(stop_reason="pause_turn", content=[
            _block(type="web_search_tool_result", content=[_block(url="https://x.edu/a", title="A")]),
        ]),
        SimpleNamespace(stop_reason="end_turn", content=[_block(type="text", text="done")]),
        SimpleNamespace(stop_reason="tool_use", content=[
            _block(type="tool_use", name="save", input={"ok": True}),
        ]),
    ]
    sent = []

    def create(**kwargs):
        sent.append(kwargs["tool_choice"])
        return responses.pop(0)

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(llm, "_client", SimpleNamespace(messages=SimpleNamespace(create=create)))
    result = llm.call_tool(system="s", prompt="p", tool_name="save", tool_description="d",
                           schema={"type": "object"}, web_search=True)
    assert result.data == {"ok": True}
    assert result.seen_urls == {"https://x.edu/a": "A"}
    # Auto while searching, then forced once Claude stopped without saving.
    assert [c["type"] for c in sent] == ["auto", "auto", "tool"]
