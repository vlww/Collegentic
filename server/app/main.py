"""Collegentic API server.

Stateless on purpose: students' data lives in their own browser, so every
request carries what it needs and nothing about a student is stored here.
The server's only jobs are the AI steps (intake, research, task planning,
conflict detection, grammar) and keeping the Claude API key off the client.
"""

from __future__ import annotations

import logging
import os
import time
from collections import defaultdict, deque
from typing import Any

import anthropic
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app import conflicts, grammar, intake, llm, planning, research

logger = logging.getLogger("collegentic")

app = FastAPI(title="Collegentic API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# --- rate limiting --------------------------------------------------------
# Each AI call costs real money, so every IP gets a per-hour budget.

_LIMITS = {
    "research": int(os.getenv("RESEARCH_PER_HOUR", "40")),
    "ai": int(os.getenv("AI_CALLS_PER_HOUR", "200")),
}
_hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def limit(bucket: str):
    def check(request: Request) -> None:
        now = time.monotonic()
        window = _hits[(bucket, _client_ip(request))]
        while window and now - window[0] > 3600:
            window.popleft()
        if len(window) >= _LIMITS[bucket]:
            raise HTTPException(429, "Too many requests from this network. Please try again in a while.")
        window.append(now)

    return check


def _ai_error(exc: Exception) -> HTTPException:
    if isinstance(exc, llm.LLMUnavailable):
        return HTTPException(503, "AI isn't configured on this server yet (missing ANTHROPIC_API_KEY).")
    logger.exception("AI step failed")
    if isinstance(exc, anthropic.RateLimitError):
        return HTTPException(503, "The AI service is busy right now. Please try again in a minute.")
    return HTTPException(502, "The AI step hit an error. Please try again.")


# --- routes -----------------------------------------------------------------


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "ai": llm.has_key(), "model": llm.MODEL}


class IntakeRequest(BaseModel):
    message: str = Field(max_length=2000)
    existing: list[str] = Field(default_factory=list, max_length=50)


@app.post("/api/intake", dependencies=[Depends(limit("ai"))])
def intake_route(body: IntakeRequest) -> dict[str, Any]:
    return intake.parse_colleges(body.message, body.existing)


class ResearchRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)


@app.post("/api/research", dependencies=[Depends(limit("research"))])
def research_route(body: ResearchRequest) -> dict[str, Any]:
    try:
        return research.research_college(body.name)
    except llm.RECOVERABLE as exc:
        raise _ai_error(exc) from exc


class PlanRequest(BaseModel):
    college: dict[str, Any]
    requirements: list[dict[str, Any]] = Field(max_length=80)


@app.post("/api/plan", dependencies=[Depends(limit("ai"))])
def plan_route(body: PlanRequest) -> dict[str, Any]:
    return planning.plan_tasks(body.college, body.requirements)


class ConflictRequest(BaseModel):
    colleges: list[dict[str, Any]] = Field(max_length=30)


@app.post("/api/conflicts", dependencies=[Depends(limit("ai"))])
def conflicts_route(body: ConflictRequest) -> dict[str, Any]:
    return conflicts.detect_conflicts(body.colleges)


class GrammarRequest(BaseModel):
    text: str = Field(max_length=grammar.MAX_CHARS)


@app.post("/api/grammar", dependencies=[Depends(limit("ai"))])
def grammar_route(body: GrammarRequest) -> dict[str, Any]:
    try:
        return {"issues": grammar.check_grammar(body.text)}
    except llm.RECOVERABLE as exc:
        raise _ai_error(exc) from exc
