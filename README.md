![Collegentic: your multi-agent research team for college applications](devpost/00-collegentic.gif)

# Collegentic

**Your multi-agent research team for college applications.** Collegentic takes a list of college names, has a set of Claude agents research each college's official admissions pages, and turns the results into sourced requirements, one prioritized task list, per-college readiness scores, an essay reuse map and cross-college conflict alerts.

| | |
|---|---|
| **Live site** | https://collegentic.vercel.app |
| **One-click demo** | https://collegentic.vercel.app/demo (bundled data, no server or API calls needed) |
| **Stack** | FastAPI + Claude API (server) · React 19 + TypeScript + Vite (client) · Render + Vercel |
| **Tests** | 14 pytest + 29 Vitest, plus Playwright end-to-end runs |

---

![Features](devpost/readme-features.gif)

## Features

| Feature | What it does | Where it runs |
|---|---|---|
| **College intake** | Resolves free text ("gt, uwash and rice") into official college names; flags ambiguous names instead of guessing | Server, Claude (fast model) |
| **Requirement research** | Searches each college's official pages and extracts deadlines, every essay prompt, testing policy, recommendation rules, branding and sources; 3 colleges in parallel | Server, Claude + web search |
| **Task planning** | One concrete task per actionable requirement, with a short title, description and time estimate | Server, Claude (fast model), with a rule-based fallback |
| **Priority ranking** | Deterministic 0–100 score per task with a one-line explanation | Browser |
| **Readiness scoring** | Deterministic 0–100% per college, broken into essays, letters, testing and time left | Browser |
| **Essay Map** | Classifies prompts and the student's drafts into themes and matches drafts to prompts across colleges | Browser |
| **Conflict detection** | Deadline clusters and recommender shortfalls (rules), plus clashing recommendation/testing/financial-aid rules (Claude) | Browser rules + server |
| **Essay Editor** | Grammar, spelling and punctuation only; every flagged span must exist verbatim in the essay | Server, Claude (fast model) |
| **Calendar export** | RFC 5545 `.ics` file with all-day events, stable UIDs and configurable reminders | Browser |
| **Agent Activity** | A log of every agent run: status, duration, summary, errors | Browser |
| **Demo mode** | A fictional student with 6 colleges, loaded from a bundled JSON file with dates shifted to stay current | Browser |

![Live research results for three colleges](devpost/screens/colleges-live.jpg)

---

![Architecture](devpost/readme-architecture.gif)

## Architecture

![Agent pipeline](devpost/diagram-pipeline.png)

```mermaid
flowchart LR
  subgraph Browser["Browser (React)"]
    UI[Pages] --> API[lib/api.ts]
    API --> Store[(localStorage workspace)]
    API --> Pipe[lib/pipeline.ts]
    Pipe --> Rules[scoring · essay matching · calendar]
  end
  subgraph Server["Server (FastAPI, stateless)"]
    Intake["/api/intake"] --> Claude
    Research["/api/research"] --> Claude
    Plan["/api/plan"] --> Claude
    Conf["/api/conflicts"] --> Claude
    Gram["/api/grammar"] --> Claude
    Research <--> Cache[(research cache)]
  end
  Pipe -- JSON over HTTPS --> Server
  Claude[(Claude API + web search)]
```

**Design rule: AI reads, code decides.** Claude does what needs language understanding (reading admissions pages, naming tasks, spotting rule clashes). Anything that must be consistent and explainable (scores, rankings, matching, calendar output) is deterministic code that runs in the browser.

**The server is stateless with respect to students.** No accounts and no database. Each request carries exactly what that step needs; the only server-side state is a per-college research cache and in-memory rate-limit counters.

### Pipeline

```mermaid
sequenceDiagram
  participant B as Browser (pipeline.ts)
  participant S as Server
  participant C as Claude
  B->>S: POST /api/intake {message, existing}
  S->>C: tool call save_colleges (fast model)
  S-->>B: {colleges, unclear}
  par up to 3 colleges at once
    B->>S: POST /api/research {name}
    S->>C: web_search, then save_research
    S-->>B: normalized college, requirements, sources
  end
  loop each researched college
    B->>S: POST /api/plan {college, requirements}
    S-->>B: {tasks}
  end
  Note over B: readiness, priority, essay matching (local)
  B->>S: POST /api/conflicts {colleges summary}
  S-->>B: {conflicts}
```

| Step | Agent run name | Implementation |
|---|---|---|
| 1 | `college_intake_agent` | `server/app/intake.py` |
| 2 | `research_agent` (one per college) | `server/app/research.py` |
| 3 | `task_planning_agent` | `server/app/planning.py` |
| 4 | `readiness_agent` | `frontend/src/lib/derive.ts` → `scoring.ts` |
| 5 | `priority_agent` | `frontend/src/lib/derive.ts` → `scoring.ts` |
| 6 | `essay_matching_agent` | `frontend/src/lib/essayMatching.ts` |
| 7 | `conflict_agent` | `server/app/conflicts.py` + `derive.ts` (context, merge) |

### Data model

Everything a student has lives in one `Workspace` object per session (`frontend/src/lib/store.ts`), stored under `collegentic.workspace.<sessionId>` in `localStorage`:

```ts
interface Workspace {
  colleges: College[];            // deadlines, branding, readiness, research state
  requirements: Requirement[];    // type, description, confidence, needsVerification, sourceIds
  researchSources: ResearchSource[];
  essayPrompts: EssayPrompt[];    // derived from essay requirements
  essayMatches: EssayMatch[];
  materials: StudentMaterial[];   // the student's own drafts
  recommendations: Recommendation[];
  conflicts: Conflict[];
  tasks: Task[];
  agentRuns: AgentRun[];
  testScores: TestScores;
  pipelineProgress: PipelineProgress | null;
}
```

Requirement types: `essay`, `recommendation`, `testing`, `deadline`, `financial_aid`, `portfolio`, `interview`, `major_specific`.

---

![Engineering](devpost/readme-engineering.gif)

## Engineering Details

### Structured tool use (`server/app/llm.py`)

Every AI step asks Claude to fill **one JSON schema through one tool**. `call_tool()`:

1. Forces `tool_choice` to that tool for single-shot steps.
2. For research, offers the `web_search` server tool alongside `save_research` with `tool_choice: auto`, so Claude can search first.
3. Collects every URL returned in `web_search_tool_result` blocks.
4. Continues on `stop_reason == "pause_turn"` (long search turns).
5. If Claude ends a turn without saving, appends a nudge and **forces** the save tool.
6. Gives up after 6 turns with `LLMError`.

`LLMError`, `LLMUnavailable` (no key) and `anthropic.APIError` form `llm.RECOVERABLE`, which steps with a rule-based fallback catch.

### Research normalization (`server/app/research.py`)

Claude's raw output is never trusted directly:

| Check | Behavior |
|---|---|
| Sources | Dropped unless the URL appeared in the search results Claude actually received; requirement → source indexes are remapped after filtering |
| Official flag | Recomputed from the URL host against the college's own domain, not taken from the model |
| Dates | Must parse as real `YYYY-MM-DD` dates; anything else becomes `null` |
| Colors | Must match `#RRGGBB` |
| Requirement types | Unknown types dropped; exact duplicates (type + description) dropped |
| Recommendation counts | Integer in `1..9`, defaulting to 1 |
| Text | Em dashes and markdown stripped, whitespace collapsed |
| Logo | Derived from the official domain |

Results are cached by the requested name, the official name and every alias, so "MIT" and "Massachusetts Institute of Technology" share one entry. `data/colleges.json` can ship a pre-researched dataset (`scripts/prewarm.py`).

### Client pipeline (`frontend/src/lib/pipeline.ts`)

| Mechanism | Detail |
|---|---|
| Queue | Runs are chained on a promise queue, so a second submission waits for the first instead of interleaving writes |
| Concurrency | `RESEARCH_CONCURRENCY = 3` worker loops pull colleges from a shared index |
| Staged reveal | Branding, then deadlines, then requirements are saved `350 ms` apart so the table fills in visibly |
| Duplicate detection | If research returns an official name already on the list, the placeholder row is removed |
| Failure isolation | A failed college marks its run `failed` and the pipeline continues; `resumeResearch()` retries only colleges with zero requirements |
| Crash recovery | `recoverInterruptedRun()` runs once per page load: if a run was mid-flight when the page closed, spinners are cleared and running agent runs are marked failed |
| Re-planning | `upsertTasks()` matches by `sourceRequirementId`, refreshing wording while keeping each task's status |
| Conflict merge | Matched by `type + sorted collegeIds`; student-set status is preserved, resolved conflicts never reopen, undetected open ones auto-resolve |

### Sessions and demo isolation (`frontend/src/lib/store.ts`)

- Session ids are random UUIDs; demo sessions are prefixed `demo-`.
- Entering the demo saves the current session id and switches to a fresh demo workspace; leaving deletes the demo workspace and restores the student's own.
- A `storage` event listener invalidates the in-memory cache when another tab writes.
- Writes that fail (quota, private mode) fall back to in-memory state.

### Performance

| Technique | Detail |
|---|---|
| Parallel research | 3 colleges at a time |
| Research cache | Repeat colleges return instantly with `cached: true` |
| Model sizing | `ANTHROPIC_MODEL` (default `claude-sonnet-5-5`) for research; `ANTHROPIC_FAST_MODEL` (default `claude-haiku-5-5`) for intake, planning, conflicts and grammar |
| Local computation | Scoring, ranking, matching and `.ics` generation have no network round trip |
| Warm-up | `warmUp()` hits `/api/health` on page load so a sleeping free-tier server boots before the first submission |
| Bundle | About 0.4 MB compressed on first load; pdf.js is dynamically imported only when a PDF is uploaded |

### Security

- The Claude API key exists only on the server.
- Per-IP hourly limits (`RESEARCH_PER_HOUR`, `AI_CALLS_PER_HOUR`), using the first `X-Forwarded-For` hop behind a proxy.
- Pydantic input limits on every request (message length, list sizes, essay length).
- CORS restricted by `ALLOWED_ORIGINS` (default `*`, since no credentials or student data are involved).
- No tool can submit, send or modify anything outside the student's own browser.

---

![Scoring](devpost/readme-scoring.gif)

## Scoring

Implemented in `frontend/src/lib/scoring.ts`; both functions return the score plus a plain-text list of the facts behind it.

**Task priority** for a task due in $d$ days with $m$ estimated minutes:

$$
P = 0.40\,U + 0.20\,W + 0.15\,I + 0.15\,D + 0.10\,G
$$

$$
U = 100 \cdot \min\left(1,\ \max\left(0,\ 1 - \frac{d}{120}\right)\right), \qquad W = 100 \cdot \min\left(1,\ \frac{m}{400}\right)
$$

| Term | Values |
|---|---|
| $U$ urgency | Recommendation tasks use $d - 21$ (recommender lead time) |
| $I$ importance | 100 required, 40 optional |
| $D$ dependencies | 100 blocked, 40 has dependencies, 0 otherwise |
| $G$ progress | 100 not started, 75 blocked, 50 in progress, 0 done |

A task without its own deadline uses its college's **next upcoming** deadline (the earliest one not yet passed, or the latest one if all have passed).

**Readiness** for one college:

$$
R = 0.5\,E + 0.2\,L + 0.2\,T + 0.1\,(100 - U_{\text{next}})
$$

$$
E = \frac{\sum_i w_i\, c_i}{\sum_i w_i},\quad w_i \in \lbrace 3 \text{ required},\ 1 \text{ optional} \rbrace,\quad c_i \le 60 \text{ if needsVerification}
$$

$$
L = \min\left(100,\ \frac{\sum_j s_j}{n}\right),\quad s_j \in \lbrace 0, 50, 100 \rbrace
$$

Here $n$ is the total `recommendationCount` of the college's required letter requirements, and $T$ is 100 when test scores are marked submitted. A category with nothing required scores 100; a college with no requirements yet isn't scored.

**Essay matching** (`essayMatching.ts`) classifies text by distinctive phrases first, then by word-stem overlap, into seven themes. A same-theme match starts at 60 and a related-theme match at 45, plus 7 per shared significant word, capped at 95. Each (draft, college) pair keeps only its best match, and each prompt keeps its best draft plus a close second within 90%.

---

![API Reference](devpost/readme-api.gif)

## API Reference

All endpoints take and return JSON. None of them store anything about the caller.

| Endpoint | Body | Returns | Rate bucket |
|---|---|---|---|
| `GET /api/health` | | `{ok, ai, model}` | none |
| `POST /api/intake` | `{message, existing: string[]}` | `{colleges: string[], unclear: string[], usedAI}` | `ai` |
| `POST /api/research` | `{name}` | `{college, requirements, sources, researchedAt, cached}` | `research` |
| `POST /api/plan` | `{college: {name, shortName}, requirements: [{id, type, description, required, deadline}]}` | `{tasks, usedAI}` | `ai` |
| `POST /api/conflicts` | `{colleges: [{id, name, earliestDeadline, recommendationGap, recommendationRequirements, testingRequirements, financialAidRequirements}]}` | `{conflicts, usedAI}` | `ai` |
| `POST /api/grammar` | `{text}` | `{issues: [{original, suggestion, explanation}]}` | `ai` |

Errors: `429` over the hourly limit, `503` when no API key is configured or the model is overloaded, `502` for other AI failures. `/api/intake`, `/api/plan` and `/api/conflicts` don't fail on AI errors; they fall back to rules.

<details>
<summary>Example <code>/api/research</code> response (trimmed)</summary>

```json
{
  "college": {
    "name": "Rice University",
    "shortName": "Rice",
    "aliases": ["Rice"],
    "applicationType": "CommonApp",
    "website": "rice.edu",
    "logoUrl": "https://www.google.com/s2/favicons?domain=rice.edu&sz=128",
    "schoolColors": {"primary": "#00205B", "secondary": null},
    "deadlines": {"ea": null, "ed": "2027-01-04T00:00:00Z", "rd": "2027-01-04T00:00:00Z", "financialAid": "2027-02-01T00:00:00Z"}
  },
  "requirements": [
    {
      "type": "essay",
      "description": "Rice short answer 1 (150 word limit): Please explain what draws you to the academic areas you selected...",
      "required": true,
      "deadline": null,
      "recommendationCount": null,
      "confidence": "high",
      "needsVerification": false,
      "sourceIndexes": [0, 1]
    }
  ],
  "sources": [
    {"url": "https://admission.rice.edu/...", "title": "First-Year Domestic Applicants | Rice Admission", "official": true, "confidence": "high", "excerpt": null}
  ],
  "researchedAt": "2026-12-30T11:16:02Z",
  "cached": false
}
```

</details>

---

![Testing](devpost/readme-testing.gif)

## Testing

```bash
cd server && pip install -r requirements-dev.txt && pytest -q     # 14 tests
cd frontend && npm test                                          # 29 tests
```

| Suite | Covers |
|---|---|
| `server/tests/test_server.py` | Research normalization (dates, colors, types, duplicates, unopened sources, index remapping), caching by alias, 503 without a key, rate limiting, planning fallback and numbering, AI task validation, intake fallback, rule-based and AI conflicts, grammar grounding, health, and the `call_tool` loop (pause_turn, URL collection, forced save) with a fake Anthropic client |
| `frontend/src/lib/__tests__/scoring.test.ts` | Effective-deadline fallback (including passed deadlines), urgency bounds, lead time, readiness weighting, verification cap, letter counts |
| `essayMatching.test.ts` | Theme classification, material classification precedence, prompt/match generation and id stability |
| `calendar.test.ts` | Reminder parsing, event collection and ordering, task filtering, escaping, line folding, alarms |
| `derive.test.ts` | Demo date shifting, delete cascade, re-plan preserving status, conflict merge rules, ranking order |

The server tests never call Claude: `llm.call_tool` (or the Anthropic client) is replaced with fakes, so they test what the server does with model output, including bad output. End-to-end runs used Playwright against the dev server, with a server that returns canned AI responses.

---

![Run It Locally](devpost/readme-setup.gif)

## Run It Locally

Requirements: Python 3.11+, Node.js 20+, and a Claude API key from [console.anthropic.com](https://console.anthropic.com).

```bash
# Server
cd server
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # set ANTHROPIC_API_KEY
uvicorn app.main:app --reload --port 8000

# Client (new terminal)
cd frontend
npm install
npm run dev                       # Vite proxies /api to 127.0.0.1:8000
```

The demo works without the server. Optionally pre-research colleges into the bundled dataset:

```bash
cd server
python scripts/prewarm.py "MIT" "Stanford University"      # or --file names.txt, --refresh
```

### Configuration

| Variable | Where | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | server | | Required for AI steps |
| `ANTHROPIC_MODEL` | server | `claude-sonnet-5-5` | Research model |
| `ANTHROPIC_FAST_MODEL` | server | `claude-haiku-5-5` | Intake, planning, conflicts, grammar |
| `ANTHROPIC_WEB_SEARCH_TOOL` | server | `web_search_20250305` | Web search tool version |
| `ALLOWED_ORIGINS` | server | `*` | Comma-separated CORS origins |
| `RESEARCH_PER_HOUR` | server | `40` | Research calls per IP per hour |
| `AI_CALLS_PER_HOUR` | server | `200` | Other AI calls per IP per hour |
| `COLLEGE_DATASET` | server | `data/colleges.json` | Research cache file |
| `VITE_API_URL` | client (build time) | empty (same origin) | API server URL in production |

---

![Deployment](devpost/readme-deploy.gif)

## Deployment

**Server on Render.** `render.yaml` is a Blueprint (New → Blueprint) that builds `server/` with `pip install -r requirements.txt`, starts `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, and health-checks `/api/health`. Set `ANTHROPIC_API_KEY` (and optionally `ALLOWED_ORIGINS`) when prompted.

**Client on Vercel.** Import the repo with root directory `frontend` (Vite preset) and set `VITE_API_URL` to the Render URL. `frontend/vercel.json` rewrites every non-asset path to `index.html` for client-side routing.

Both redeploy automatically on push to `main`.

## Project Layout

```
server/
  app/
    main.py          FastAPI app, routes, CORS, rate limiting
    llm.py           Claude tool-calling loop and error types
    intake.py        college name resolution
    research.py      research prompt/schema, normalization, cache
    planning.py      task planning + rule-based fallback
    conflicts.py     rule-based + AI conflict detection
    grammar.py       grammar check + grounding
  data/colleges.json research dataset / cache
  scripts/prewarm.py
  tests/
frontend/src/
  lib/
    api.ts           data layer used by every page
    store.ts         workspace, sessions, demo isolation
    pipeline.ts      agent pipeline, queue, recovery
    derive.ts        priorities, readiness, cascades, merges
    scoring.ts       priority and readiness formulas
    essayMatching.ts theme classification and matching
    calendar.ts      .ics export
    demo.ts          demo profile loader (demoProfile.json)
    server.ts        HTTP client and warm-up
  pages/  components/
devpost/             banners, diagram, screenshots, banner generator
render.yaml          Render blueprint
```

---

![Limitations](devpost/readme-limitations.gif)

## Limitations

- **The research cache is per server instance** and in memory, plus whatever is in `data/colleges.json`. A restart on the free tier clears runtime additions.
- **No cross-device sync.** Data is per browser by design; there are no accounts.
- **Essay matching is lexical**, not semantic, so it can miss thematically similar text with different wording.
- **Rate limiting is in memory and per instance**; running several instances would need a shared store.
- **Requirements can change after research**; there's no scheduled re-research yet.
- **No full screen-reader audit yet**; keyboard-only navigation has been smoke-tested.

## Credits

Claude API (Anthropic) for the agent steps; FastAPI, React, Vite, Tailwind CSS, Radix UI, d3-force and pdf.js; the "Maintanker" font by Salamahtype (personal-use license) for the logo and titles.
