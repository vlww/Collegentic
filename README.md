# Collegentic

Collegentic is an AI college-application planner for high school students.
Tell it the colleges you're applying to, and AI agents research every
school's official admissions pages, turn the deadlines and requirements into
one prioritized task list, flag clashes between schools, and show which of
your existing essays you can reuse. Instead of dozens of admissions tabs, you
get **one clear next step**.

## Try it

- **Live site:** https://collegentic.vercel.app (demo: https://collegentic.vercel.app/demo)
- **Demo:** click **Try the demo** on the first screen, the bar at the top of
  any page, or go straight to `/demo`. It loads a fictional student with 6
  colleges, essays in progress, mixed recommender status and a real
  cross-college conflict, instantly, with no typing and no wait.
- **Your own colleges:** type them in plain words ("ut austin, georgia tech
  and rice") and watch the research fill in the table live.

No account is needed. A student's data is saved only in their own browser;
the server never stores anything about them.

## How it works

```mermaid
flowchart LR
  B[Browser<br/>React app + all student data] -- college names --> S[API server<br/>FastAPI]
  S -- Claude + web search --> C[(Claude API)]
  S -- research, tasks, conflicts, grammar --> B
```

When a student adds colleges, the app runs a pipeline and logs each step on
the **Agent Activity** page:

| Step | What it does | Runs on |
|---|---|---|
| College intake | Turns the student's message into official college names ("gt" becomes Georgia Institute of Technology) | Claude |
| Research | Searches each college's official admissions pages and records every deadline, essay prompt, testing policy and recommendation rule, with sources. Three colleges at a time. | Claude + web search |
| Task planning | Turns each college's requirements into one concrete task each | Claude |
| Readiness | Scores how ready each application is (essays 50%, recommenders 20%, testing 20%, time left 10%) | Rules, in the browser |
| Priorities | Ranks every task by deadline, workload, importance and blockers | Rules, in the browser |
| Essay matching | Finds essays the student can adapt for new prompts | Rules, in the browser |
| Conflicts | Flags clashes across schools: bunched deadlines, too few recommenders, clashing rules | Rules + Claude |

Design choices:

- **Sources you can check.** Every requirement links to the pages it came
  from, and the server drops any source Claude didn't actually open.
  Uncertain findings are marked "to verify" instead of guessed.
- **Scores you can explain.** Priority and readiness are plain formulas (see
  [`frontend/src/lib/scoring.ts`](frontend/src/lib/scoring.ts)), and every
  score comes with the facts behind it.
- **Research is cached.** Each college is researched once per server, and
  [`server/scripts/prewarm.py`](server/scripts/prewarm.py) can fill a
  ready-made dataset of popular colleges so they load instantly.
- **Calendar export.** Every deadline downloads as an `.ics` file with
  reminders, for Google Calendar, Apple Calendar or Outlook.
- **Grammar check.** The Essay Editor flags grammar, spelling and
  punctuation only, never tone or content. Collegentic never writes essays.

## Project layout

```
frontend/          React + TypeScript + Vite (deployed on Vercel)
  src/lib/
    store.ts         the student's data, saved in the browser
    pipeline.ts      the research pipeline above
    scoring.ts       priority and readiness formulas
    essayMatching.ts essay reuse matching
    calendar.ts      .ics export
    demo.ts          the demo student
server/            FastAPI + Claude API (deployed on Render)
  app/
    research.py      college research with web search
    planning.py      task planning
    intake.py        reading the student's list of colleges
    conflicts.py     cross-college conflicts
    grammar.py       Essay Editor grammar check
  data/colleges.json ready-made research dataset (optional)
render.yaml        Render blueprint for the server
```

## Run it locally

You need Python 3.11+, Node.js 20+ and a Claude API key from
[console.anthropic.com](https://console.anthropic.com).

Server:

```bash
cd server
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then paste your ANTHROPIC_API_KEY into .env
uvicorn app.main:app --reload --port 8000
```

Frontend (new terminal):

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173). The demo works
even without the server; adding your own colleges needs it.

## Tests

```bash
cd server && pip install -r requirements-dev.txt && pytest   # server: research cleanup, fallbacks, caching, rate limits
cd frontend && npm test                                       # scoring, essay matching, calendar, demo data
```

The server tests never call Claude: every AI answer is faked, so they check
what the server does with Claude's output.

## Deploy

**Server on Render.** In the Render dashboard choose **New > Blueprint**,
pick this repo (it reads [`render.yaml`](render.yaml)), and paste your
`ANTHROPIC_API_KEY`. Optionally set `ALLOWED_ORIGINS` to your Vercel URL.
Free Render servers sleep when idle; the site pings the server as soon as it
opens, so it's usually awake by the time a student submits.

**Frontend on Vercel.** Import the repo, set the root directory to
`frontend`, and add the environment variable `VITE_API_URL` with your Render
URL (e.g. `https://collegentic-api.onrender.com`).

Optional settings for the server: `ANTHROPIC_MODEL` (default
`claude-sonnet-5-5`, used for research), `ANTHROPIC_FAST_MODEL` (default
`claude-haiku-5-5`, used for the other steps), `RESEARCH_PER_HOUR` and
`AI_CALLS_PER_HOUR` (per-network limits that keep API costs in check).
