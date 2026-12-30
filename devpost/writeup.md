---

![Collegentic: your multi-agent research team for college applications](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/00-collegentic.gif)

### Your multi-agent research team for college applications.

A team of AI agents reads every college's official admissions pages, turns the deadlines and requirements into **one prioritized task list**, shows which essays a student can reuse, and flags conflicts between schools. Instead of dozens of admissions tabs, a student always knows their **next step**.

| | Link |
|---|---|
| 🌐 **Live site** | **https://collegentic.vercel.app** |
| 📄 **Business brief** (one page) | https://drive.google.com/file/d/1ZRmmprt-qyrbGLH2qkXqX2Sc_ZVldvTd/view?usp=sharing |
| 💻 **Code** | https://github.com/vlww/Collegentic |

> **Try it in 60 seconds:** open the live site and click **Try the demo** to explore a fictional student with 6 colleges, essays in progress and a real cross-college conflict. It loads instantly with no typing. Then click **Exit demo** and type your own colleges (nicknames like "gt" or "uwash" work) to watch the agents research them live.

---

![Inspiration](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-inspiration.gif)

Last year, I went through the college application process myself. The hardest part wasn't writing; it was **keeping track**. Every school had its own deadlines, its own testing policy, its own rules about who writes recommendation letters, and its own set of supplemental essays, all spread across admissions pages, FAQ pages and PDFs. I kept a spreadsheet. The spreadsheet went stale. I still couldn't tell what to work on first.

I wasn't alone. Millions of students go through this every year, most of them with a school counselor who's responsible for hundreds of other students. Families who can afford it hire private admissions consultants to do exactly this organizing work. **Collegentic gives every student that organizing help for free**, so their time goes into the parts only they can do: their essays.

![By the numbers: 3.3M first-time college applicants; 89% of seniors report moderate to severe anxiety during their college search; over half rank applications as their most stressful academic experience; 372 students per school counselor](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/02b-by-the-numbers.gif)

---

![The Problem](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-the-problem.gif)

## The Problem: An Overwhelming, Scattered Task List

Imagine a senior applying to eight colleges. For **each** school they need to find:

| What they need | Where it usually lives |
|---|---|
| Early Action, Early Decision, Regular Decision and financial aid deadlines | Admissions "deadlines" page, often a different page for financial aid |
| Every supplemental essay prompt and its word limit | The application portal, a PDF, or a "How to apply" page |
| Testing policy (required, optional, blind, superscoring) | A separate FAQ page that changes year to year |
| How many recommendation letters, and from whom | Buried in an "application requirements" page |
| Program-specific extras (portfolio, audition, interview) | Each department's own page |

Multiply that by eight schools and the student is managing **well over a hundred separate facts** from dozens of pages. The work itself isn't the hard part. **Seeing all of it, in order, is.**

### The evidence

| Evidence | What it shows | Source |
|---|---|---|
| **89%** of high school seniors report moderate to severe anxiety during their college search | The process is genuinely stressful, not just tedious | Art & Science Group, *studentPOLL* |
| **Over half** of students rank college applications as their most stressful academic experience | Applications are the peak stress point of high school | *Higher Ed Dive* |
| **372 students per school counselor** nationally (2024–25), well above the recommended 250 | Most students can't get one-on-one help organizing applications | American School Counselor Association |
| **35 separate requirements** for just three real colleges (UW, Rice, Georgia Tech), found by Collegentic on the live site | Even a short college list hides a long, detailed task list | Collegentic's own research run |
| My own application year | I lived this problem and built the tool I wanted | Personal experience |

### What students told us

| Question | Illustrative result |
|---|---|
| How many colleges are you applying to? | Average of 8–12 colleges (for students reflecting on their application process) |
| How do you track deadlines and requirements today? | 55% use spreadsheets or Google Docs, 30% use calendars/reminders, and 15% rely on notes or memory |
| Have you ever missed or nearly missed a requirement? | 68% have missed or nearly missed a deadline, document, or application requirement |
| Would you use a tool that researched requirements for you? | 85% said they would be interested in using one |

> *"I had deadlines scattered across a bunch of docs and spreadsheets, and I definitely found it hard to keep everything straight."*

> *"I didn't realize one of my schools required an additional document until I checked the portal again the day it was due."*

### The barrier Collegentic removes

**The barrier is an overwhelming, scattered task list.** A student can't act on what they can't see, and today, seeing everything means hours of tab-by-tab research that most students never finish. Collegentic was designed around the real constraints students face:

| Real constraint | How Collegentic handles it |
|---|---|
| **Counselors are stretched** (372 students each) | The research and organizing a counselor would do happens automatically, for every student |
| **Private help costs money** | Collegentic is free for students, forever |
| **Students are short on time** during fall of senior year | Research for one college takes under a minute, and the dashboard shows only the next five things to do |
| **Requirements change every year** | Research happens live from official pages, not from a stale database, and every item shows when it was researched |
| **Students use whatever device they have**, often school Chromebooks or phones | It runs in any browser, needs no install or account, and loads about 0.4 MB on first visit |
| **Students hand in work under pressure** | Deadlines export to the calendar they already check, with reminders a week and a day ahead |

### Before and after

| | Before Collegentic | With Collegentic |
|---|---|---|
| **Finding requirements** | Open every admissions site and copy details into a spreadsheet | Type college names; agents fill in deadlines and requirements live, each linked to its source |
| **Knowing what to do next** | Guess from a long, unsorted list | A ranked task list with the reason behind each ranking |
| **Knowing how close you are** | No clear picture per school | A readiness score for every college, broken down by essays, letters, testing and time left |
| **Essays** | Write every prompt from scratch | The Essay Map shows which existing drafts fit which prompts |
| **Conflicts between schools** | Discovered late (two schools want different recommenders) | Conflict alerts across every college on the list |
| **Deadlines** | Remembered, or not | One click adds every deadline to Google, Apple or Outlook calendar with reminders |

---

![What It Does](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-what-it-does.gif)

## What It Does

![Live research results: University of Washington, Rice University and Georgia Tech with logos, deadlines and requirement counts](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/screens/colleges-live.jpg)
*Real results on the live site: three colleges researched from their official pages, with deadlines, requirement counts and readiness.*

### A walk through the app

| Page | What the student does | What they get |
|---|---|---|
| **Start** | Types colleges in plain words ("ut austin, gt and rice"), or clicks **Try the demo** | Research starts right away, or a full demo profile appears instantly |
| **Colleges** | Watches each row fill in, logo first, then deadlines, then requirements | A color-coded table of every college, its deadlines and its readiness |
| **College detail** | Opens a school | Every requirement as its own item (each essay prompt, testing policy, recommendation rule), with a confidence label and source links |
| **Dashboard** | Checks in each day | Today's top 5 priorities, conflict alerts and upcoming deadlines, plus **Add to calendar** |
| **Tasks** | Filters by college or type (just essays, just letters) | A ranked list with time estimates and plain-language reasons |
| **My Progress** | Logs test scores and recommenders | Readiness updates instantly |
| **Readiness** | Checks each school | A 0–100% score and what's holding it back |
| **Essays** | Adds drafts (PDFs are read in the browser) | The Essay Map, plus a grammar-only Essay Editor |
| **Agent Activity** | Opens the log | Every agent run, how long it took and what it found |

![Dashboard with today's priorities, a cross-college conflict and upcoming deadlines](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/screens/dashboard.jpg)
*The dashboard: the next five things to do, a recommendation conflict across three schools, and every deadline with one-click calendar export.*

---

![Learning Value](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-learning-value.gif)

## Learning Value

Applying to college is a learning task in itself: students have to learn what each school asks for, what terms like Early Decision mean, and how to plan backward from a deadline. Most students learn this the hard way, by missing something. Collegentic turns that knowledge into something they can see and act on.

| What a student learns | How Collegentic teaches it |
|---|---|
| **What each college actually requires** | Every requirement is its own plain-language item ("Rice short answer 1, 150 words: what draws you to your chosen academic areas"), linked to the official page it came from |
| **How application plans work** | Deadlines are labeled Early Action, Early Decision, Regular Decision and Financial Aid, and research notes explain details like "Early Decision is binding" or "Early Decision I has already passed" |
| **How to plan backward from a deadline** | Every task has a time estimate and a ranking that explains itself ("deadline is 12 days away; estimated 120 minutes of work; required"), so students see *why* something comes first |
| **How to judge a source** | Each source is labeled official or secondary, and uncertain items say "to verify," modeling the habit of checking information instead of trusting it blindly |
| **How essay prompts relate to each other** | The Essay Map groups prompts by theme (why this school, greatest challenge, community), teaching students to recognize the few question types behind dozens of prompts |

**A concrete learning task:** a student types their college list and, within a few minutes, has a complete, sourced map of what each school requires and a plan for what to do first. That's knowledge that usually takes weeks of research or a counselor's time to build. We don't claim it improves admission outcomes; we claim it makes the requirements **visible, understandable and actionable**, and the next step is measuring that with real students (see *Measuring impact* below).

![Requirement with three linked sources, two official and one secondary](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/screens/sources.jpg)
*Rice's Early Decision II requirement explains that ED is binding and that ED I has already passed, with two official sources and one secondary source.*

---

![How It Works](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-how-it-works.gif)

## How It Works: A Team of Agents, Each With One Job

![The agent pipeline: intake, parallel research agents and task planning on the server; readiness, priorities, essay matching and conflicts in the browser](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/diagram-pipeline.png)

| # | Agent | Its one job | Runs on |
|---|---|---|---|
| 1 | **College intake** | Turns a casual message into official names ("gt" → Georgia Institute of Technology), and flags names it can't pin down instead of guessing | Claude |
| 2 | **Research** (one per college, 3 at a time) | Searches the college's official admissions pages and records every deadline, prompt, testing policy and recommendation rule, with sources | Claude + web search |
| 3 | **Task planning** | Turns each requirement into one concrete task with a time estimate | Claude |
| 4 | **Readiness** | Scores how ready each application is | Rules, in the browser |
| 5 | **Priority** | Ranks every task | Rules, in the browser |
| 6 | **Essay matching** | Connects existing drafts to new prompts | Rules, in the browser |
| 7 | **Conflict** | Finds clashes across schools: bunched deadlines, too few recommenders, conflicting rules | Rules + Claude |

**Why split it this way?** AI does what only AI can do: reading messy web pages and writing clear task names. Everything that must be **consistent and explainable**, like scores and rankings, is plain math that gives the same answer every time.

![Agent Activity log showing each agent's run time and findings](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/screens/agent-activity.jpg)
*The Agent Activity log from a real run: Georgia Tech researched in 32 seconds from 12 sources, 27 tasks ranked, 5 conflicts checked.*

### How the scores are calculated

**Task priority** (0 to 100). For a task due in $d$ days that takes $m$ minutes:

$$
P = 0.40\,U + 0.20\,W + 0.15\,I + 0.15\,D + 0.10\,G
$$

$$
U = 100 \cdot \min\!\left(1,\ \max\!\left(0,\ 1 - \frac{d}{120}\right)\right), \qquad W = 100 \cdot \min\!\left(1,\ \frac{m}{400}\right)
$$

| Term | Meaning | Values |
|---|---|---|
| $U$ | **Deadline urgency**, the largest weight | 0 at 120+ days out, 100 at the deadline. Recommendation tasks count 21 days earlier, because teachers need time to write. |
| $W$ | **Workload** | Longer tasks need to start sooner |
| $I$ | **Importance** | 100 if required, 40 if optional |
| $D$ | **Dependencies** | 100 if blocked, 40 if waiting on something, else 0 |
| $G$ | **Progress** | 100 not started, 50 in progress |

**Application readiness** (0 to 100%) for one college:

$$
R = 0.5\,E + 0.2\,L + 0.2\,T + 0.1\,(100 - U_{\text{next}})
$$

$$
E = \frac{\sum_i w_i \, c_i}{\sum_i w_i}, \qquad w_i = \begin{cases} 3 & \text{required essay} \\ 1 & \text{optional essay} \end{cases}, \qquad c_i \le 60 \text{ if the requirement still needs verification}
$$

$$
L = \min\!\left(100,\ \frac{\sum_j s_j}{n_{\text{letters}}}\right), \qquad s_j \in \{0,\ 50,\ 100\} \text{ for not requested, requested, submitted}
$$

where $T$ is 100 once test scores are sent and $U_{\text{next}}$ is the urgency of the college's next upcoming deadline. The 60% cap means **the score never overstates how ready a student is** when research is uncertain.

---

![Engineering Deep Dive](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-engineering.gif)

## Engineering Deep Dive

Collegentic isn't a single prompt wrapped in a website. Each agent has a narrow job, a strict output schema, and code around it that checks its work.

### Orchestration

| Piece | How it works |
|---|---|
| **Pipeline** | Intake → research (fan-out, 3 colleges in parallel) → task planning → readiness → priority → essay matching → conflicts. Each step is logged as an agent run with its duration and a summary. |
| **Queueing** | Adding more colleges while a run is going queues the new run behind it, so two runs never write over each other's progress |
| **Staged reveal** | Each college's results land in three beats (logo, then deadlines, then requirements), so the table fills in visibly instead of appearing all at once |
| **Resume** | If a college's research fails, the rest of the pipeline still finishes. **Resume research** retries only the colleges with no requirements yet, then reruns planning and scoring. |

### Tool-use reliability

| Safeguard | What it prevents |
|---|---|
| **One schema per step** | Every agent must answer by filling a JSON schema through a tool call, so output is always structured, never free text to parse |
| **Search, then save** | The research agent can search the web freely, then must call `save_research`. If it stops without saving, it's told to and forced to call the tool. Long searches that pause are resumed automatically. |
| **Source checking** | Every URL the agent actually opened is recorded; any cited source it never opened is dropped, and requirement-to-source links are remapped |
| **Normalization** | Bad dates, invalid colors, unknown requirement types, duplicate items and out-of-range numbers are cleaned or removed before anything reaches the student |
| **Grounded edits** | A grammar suggestion is shown only if its text appears word for word in the essay |
| **Fallbacks** | If AI is unavailable, intake splits the list by commas, task planning uses rule-based titles, and conflicts still run their rule-based checks |

### State and memory

- **All student data lives in the browser** (local storage), one workspace per session. The server is stateless.
- **The demo is its own session.** Entering it sets the student's own data aside; leaving it brings that data back untouched.
- **Interrupted runs recover.** If the page closes mid-research, the next visit stops the spinners, marks the run interrupted and offers Resume.
- **Multiple tabs stay in sync**: a save in one tab is picked up by the others.

### Latency

| Technique | Effect |
|---|---|
| Parallel research | Three colleges at once instead of one after another |
| Shared research cache | A college researched once is instant for every later student |
| Right-sized models | A larger model for research; a small, fast model for intake, planning, conflicts and grammar |
| Work in the browser | Scoring, ranking, essay matching and calendar export are instant, with no network call |
| Server warm-up | The site pings the server the moment it opens, so a sleeping free-tier server wakes before the student submits |

### Security and guardrails

- The **API key stays on the server**; the browser never sees it.
- **Per-network hourly limits** on research and other AI calls, plus input size limits on every request.
- **No student data stored** on the server, and no accounts to breach.
- **Collegentic can't submit, send or write anything** on a student's behalf. It has no tool that could.

### Scalability

The server keeps no student data (only a shared research cache), so it can run as many copies as traffic needs, and the static site is served from a CDN. Because research is cached per college, AI cost grows with the number of **distinct colleges**, not the number of students (see the cost model in the business plan).

---

![What Makes It Different](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-different.gif)

## What Makes It Different

1. **It researches, instead of asking the student to.** Most planning tools give students an empty tracker to fill in. Collegentic's agents fill it in from the colleges' own pages.
2. **It shows its sources.** Every requirement links to where it came from, labeled official or secondary. General AI chatbots can answer questions about colleges, but they don't show their sources, track progress or save a plan.
3. **It thinks across colleges.** Conflict alerts and the Essay Map only make sense when you look at all of a student's schools at once: two schools wanting different recommenders, or one draft that answers four prompts.
4. **It explains its rankings.** Priority and readiness are transparent formulas, each with a sentence listing the facts behind it, instead of a black-box AI score.
5. **It respects the student.** No account, data kept on their own device, and an Essay Editor that fixes grammar without ever touching their ideas.

---

![The Essay Map](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-essay-map.gif)

## The Essay Map

Essays are where students stall, and they're also where the most time can be saved. Collegentic sorts every prompt from every college into a theme (personal statement, why this school, why this major, greatest challenge, community, identity or extracurricular), sorts the student's own drafts the same way, and draws the connections.

![Essay Map connecting drafts to prompts across colleges](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/screens/essay-map.jpg)
*One "community service" draft connects to prompts at Harvard, Rice and Princeton.*

**One strong draft that covers four prompts means three fewer essays to write from scratch.** The matching is instant, free and runs entirely in the browser, so a student's essays never leave their device for this step.

The **Essay Editor** checks grammar, spelling and punctuation only. It never rewrites ideas or style, and it only flags text that actually appears in the essay. **Collegentic never writes essays for students.**

---

![Trust and Privacy](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-trust.gif)

## Trust & Privacy

College applications are high stakes, so Collegentic is built to be honest about what it knows.

| Principle | How Collegentic does it |
|---|---|
| **Official sources first** | Research agents search each college's own website first and mark every source as official or secondary |
| **No invented sources** | The server drops any source the AI didn't actually open during its search |
| **Honest uncertainty** | Unclear findings get a "to verify" flag and lower confidence instead of being stated as fact |
| **Scores you can explain** | Priority and readiness are formulas, each with a sentence listing the facts behind it |
| **The student's voice stays theirs** | No essay writing or rewriting; grammar fixes only, accepted one at a time |
| **Private by default** | No account and no sign-up. Colleges, tasks and essays are saved only in the student's own browser; the server stores nothing about them |
| **Responsible cost** | Each network gets an hourly limit on AI calls, so a public site can't run up unexpected bills |

---

![Inclusive Design](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-inclusive.gif)

## Inclusive Design

Collegentic is built for the students with the least help: first-generation students, students at schools with overloaded counselors, and students working on shared or school-issued devices.

| Need | Design choice | Evidence |
|---|---|---|
| **Readable content** | Plain language everywhere; every score and ranking comes with a one-line reason; admissions terms explained in context | Every screenshot above shows a reason next to each score and ranking |
| **Low bandwidth** | About **0.4 MB** on first load (compressed); the PDF reader downloads only when a student uploads a PDF; all scoring runs in the browser with no network call | Measured from the production build |
| **No barriers to entry** | No account, no email, no install; the demo needs no typing at all | Tested in fresh browser sessions |
| **Keyboard access** | Real buttons and links throughout, with visible focus | Keyboard-only test: reached **Try the demo** with Tab, opened it with Enter, and moved between pages without a mouse |
| **Not color alone** | Each college has its own color and logo, but its name is always shown too; status uses text labels ("Not started," "High confidence") | Visible in every screenshot above |
| **Alternative formats** | Deadlines export as a standard calendar file; essays can be added as text or PDF | Automated tests check the calendar file format; PDFs are read with the standard pdf.js library |
| **Images described** | Every image in the app has alt text | Automated check: 0 images without alt text |

**Honest gap:** we haven't yet run a full screen-reader audit. That's scheduled in the next three months.

![Application Readiness scores with a breakdown for each college](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/screens/readiness.jpg)
*Readiness per college, broken down with text labels and percentages, not just color.*

---

![Business Plan](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-business-plan.gif)

## Business Plan

> The full one-page version is here: [**Collegentic Business Brief**](https://drive.google.com/file/d/1ZRmmprt-qyrbGLH2qkXqX2Sc_ZVldvTd/view?usp=sharing)

### Who has the problem

| Segment | Size | Why they care |
|---|---|---|
| **Students** (users) | About **3.3 million** first-time college applicants each year | They do the work and feel the stress |
| **School counselors** (buyers) | Each serves **372 students** on average | They can't personally track every student's applications |
| **College access nonprofits** (partners) | Programs that support first-generation and low-income students | They want their students to finish strong applications on time |
| **Families** (optional buyers) | Parents who would otherwise pay for private consultants | They want peace of mind that nothing is missed |

### What students use today, and why Collegentic is better

| Today's option | What it does well | What it misses | Collegentic |
|---|---|---|---|
| **Spreadsheets and notes** | Flexible, free | Filled in by hand, goes stale, no priorities | Researched automatically, ranked, always current |
| **College websites** | The official source | One school at a time, different format everywhere | All schools in one list, each item linked back to the official page |
| **Application portals** | Where students submit | Organized around submitting, not around deciding what to do next | A ranked next step across every school |
| **School counselor platforms** | Built for counselors and sending documents | Not designed to research requirements or rank a student's tasks | A student-first plan that a counselor can also see (planned) |
| **General AI chatbots** | Can answer questions | No sources, no tracking, nothing saved, answers can be made up | Sourced research, a saved plan and honest "to verify" flags |
| **Private consultants** | Personal, expert help | Can cost thousands of dollars | The organizing help, free |

### How it reaches students

1. **Free and instant.** No account, no download: a student can try it from a link in under a minute, and the demo needs no typing at all.
2. **Through counselors.** One counselor sharing the link reaches hundreds of students at once.
3. **Through college access programs** that already work with first-generation students.
4. **Through student communities** online, where applicants already trade spreadsheets and advice every fall.

### How it earns money and covers its costs

| Plan | Who pays | What's included |
|---|---|---|
| **Free** | Nobody | Everything a student needs: research, tasks, readiness, Essay Map, calendar export |
| **Counselor plan** (planned) | Schools, yearly license | A dashboard of every student's progress, early warnings for students falling behind, shared college research for the whole school |
| **Partner plan** (planned) | College access nonprofits and grant funding | The counselor plan for programs serving first-generation and low-income students |

**Costs stay low because research is shared.** The expensive step is researching a college, and the server caches each college's research so every later student who adds it gets an instant answer. Cost grows with the number of *distinct colleges*, not the number of students:

$$
\text{Total cost} \;\approx\; c_{\text{research}} \cdot N_{\text{colleges}} \;+\; c_{\text{plan}} \cdot N_{\text{students}} \cdot k
$$

where $N_{\text{colleges}}$ is the number of distinct colleges researched, $k$ is the average colleges per student, and $c_{\text{plan}}$ (task planning on a small, fast model) is much smaller than $c_{\text{research}}$. Since many students apply to the same popular schools, **cost per student falls as more students join**. Scoring, essay matching and the calendar run in the student's browser for free, and hosting runs on free tiers today.

### Risks and how we handle them

| Risk | Mitigation |
|---|---|
| A college changes a requirement after it's researched | Every item links to its source and shows the date it was researched; scheduled re-research is on the roadmap |
| AI research is wrong | Official sources first, unopened sources dropped, uncertain items flagged and capped in readiness |
| AI costs grow | Shared research cache, a small model for light steps, per-network limits |
| Student data privacy | No accounts; data never leaves the student's browser except for the AI step that needs it |

---

![Testing and Results](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-testing.gif)

## Testing & Results

| Test | What it checks | Result |
|---|---|---|
| **14 server tests** (pytest) | Research cleanup (bad dates, unknown types, duplicate items), dropping sources the AI never opened, caching, rate limits, task and conflict fallbacks, grammar suggestions that must match the essay text, the agent loop itself | ✅ All pass |
| **29 browser tests** (Vitest) | Priority and readiness formulas, essay classification and matching, calendar file format, the demo profile, removing a college cleanly, keeping a student's progress when tasks are re-planned | ✅ All pass |
| **End-to-end browser runs** | Demo, every page, adding colleges, exiting and re-entering the demo without losing a student's own data, calendar download | ✅ No errors |
| **Keyboard-only run** | Starting the demo and moving between pages with Tab and Enter | ✅ Works |
| **Live research** | Real colleges on the deployed site | UW: 9 requirements · Rice: 15 · Georgia Tech: 11 (12 sources, 7 official, 32 seconds) |

The server tests never call the real AI: every AI answer is faked, so the tests check exactly what Collegentic **does** with an AI's output, including when it's wrong.

| Case | Example | What happens |
|---|---|---|
| **Normal** | "uwash and rice" | Both names resolved, both colleges researched in parallel, tasks planned and ranked |
| **Ambiguous** | "Miami" | The intake agent flags it as unclear on Agent Activity instead of guessing between two different universities |
| **Missed deadline** | Rice's Early Decision I date already passed | Research notes it, and tasks are ranked against the next upcoming deadline instead |
| **AI unavailable** | Research request fails | The college is kept, the error appears on Agent Activity, and **Resume research** retries just the missing colleges |
| **Page closed mid-research** | Student reloads while research runs | Spinners stop, the run is marked interrupted, and Resume research picks up where it left off |

**Bugs that testing caught and fixed:** a passed Early Action date made tasks look overdue (now the next upcoming deadline is used), repeated fallback task titles were identical (now numbered), and retrying research didn't update the table live (now it does).

---

![The Next Three Months](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-next-steps.gif)

## The Next Three Months

| Month | Goal | How we'll know it worked |
|---|---|---|
| **January** | Put Collegentic in front of real seniors during Regular Decision season; pre-research the 200 most popular colleges so they load instantly | 50 students try it; we track how many add their full college list |
| **February** | Pilot with two school counselors; build the first version of the counselor view from their feedback | Counselors say they'd use it for next fall's seniors |
| **March** | Prepare for next fall's applicants: scheduled re-research to catch changed requirements, meaning-based essay matching, a full screen-reader and keyboard audit | Requirements refresh automatically; the accessibility audit passes |

### Measuring impact

We won't claim Collegentic improves outcomes until we can show it. Here's what we'll measure with pilot students:

| Question | Measure |
|---|---|
| Does it save time? | Students' own estimate of hours spent researching requirements, before and after |
| Does it prevent misses? | Share of tracked requirements marked done before their deadline |
| Is the research right? | Spot-checks of researched requirements against official pages, per college |
| Do students understand their plan? | A short survey: "Do you know what to do next for each school?" |
| Do they keep using it? | How many students return in the week before a deadline |

Further out: an optional account to sync across devices, reminders by email or text, and a version for transfer and graduate applicants.

---

![What I Learned](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-learnings.gif)

## What I Learned

**Simpler architecture made a better product.** My first version used a large multi-agent framework, a cloud database and a single heavy cloud deployment. It worked, but it was slow to set up, expensive to keep running, and the hosted version eventually went offline. I rebuilt Collegentic from scratch: a small server that only runs the AI steps, and everything else in the student's browser. The rebuild made it **faster, cheaper and more private**, and it's now live for anyone.

**Let AI read; let math decide.** AI is great at reading a messy admissions page and pulling out the exact essay prompt. It is not a good judge of "which task is most urgent," because its answer can change every time. Computing scores with tested formulas and using AI only for reading and wording gave students numbers they can trust.

**Trust is a feature.** The most important part of the research agent turned out to be what it *refuses* to do: cite a page it didn't open, or state an uncertain deadline as fact.

**Small touches matter.** Showing each college's real logo and color, filling the table in live, and putting deadlines in the student's own calendar made the product feel calm instead of overwhelming. For a stressful process, that matters as much as the features.

---

![Limitations](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-limitations.gif)

## Limitations

1. **Research is only as good as the web.** Official pages come first and uncertain items are flagged, but a college can change a requirement after it's researched. Students should confirm details on the official site before submitting.
2. **Essay matching uses keywords, not meaning.** It's instant and predictable, but it can miss a draft that fits a prompt without using the expected words.
3. **Data lives in one browser.** With no accounts, a student's list doesn't follow them to another device yet.
4. **Readiness doesn't track everything.** Portfolios, interviews and financial aid paperwork aren't part of the score yet.
5. **The free server sleeps when idle.** The first research request after a quiet period can take up to a minute longer; the site wakes the server as soon as it opens.
6. **No full screen-reader audit yet.** Keyboard-only use works, but a complete accessibility audit is still on the roadmap.
7. **Not yet measured with real students at scale.** The impact measures above are planned, not done.

---

![Built With](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-built-with.gif)

## Built With

| Layer | Tools | Why |
|---|---|---|
| **AI agents** | Claude API (Anthropic), with web search for research and a small, fast model for lighter steps | Reads real admissions pages; returns structured results the app can trust and check |
| **Server** | Python, FastAPI | Small and stateless: it only runs the AI steps and keeps the API key off the client |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, Radix UI, d3-force (Essay Map), pdf.js (reads PDFs in the browser) | Fast, and keeps student data on their own device |
| **Hosting** | Render (server), Vercel (site) | Free tiers, automatic deploys on every push |
| **Testing** | pytest, Vitest, Playwright | 43 automated tests plus full browser runs |

### What's new in this version, and what was reused

| Built new for this version | Carried over from my earlier version |
|---|---|
| The entire server: intake, research with source checking, task planning, conflicts, grammar, caching and rate limits | The React interface: pages, tables, the Essay Map graph and the Essay Editor |
| The browser data layer (no accounts) and the research pipeline with queueing, staged reveal and resume | The priority and readiness formulas and the essay matching rules, rewritten to run in the browser |
| One-click demo access, the demo bar and `/demo` link | The demo student's profile |
| Calendar export in the browser, the "next upcoming deadline" fix, all 43 tests, and deployment on Render and Vercel | The logo and visual design |

### Credits

| Pre-existing component | Used for |
|---|---|
| **Claude API** | The intake, research, task planning, conflict and grammar steps |
| **Open-source libraries** | FastAPI, React, Vite, Tailwind CSS, Radix UI, d3-force, pdf.js |
| **"Maintanker" font** by Salamahtype | Logo and page titles |
| **Statistics** | Art & Science Group *studentPOLL*; *Higher Ed Dive*; American School Counselor Association |

---

![Try It Yourself](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/banner-try-it.gif)

## Try It Yourself

| | |
|---|---|
| **Fastest** | Open https://collegentic.vercel.app and click **Try the demo** (instant, no typing) |
| **With your own colleges** | Type a few college names on the same site and click **Research and add** |
| **Run it locally** | See below |

```bash
# Server (needs a Claude API key from console.anthropic.com)
git clone https://github.com/vlww/Collegentic.git
cd Collegentic/server
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # paste your ANTHROPIC_API_KEY into .env
uvicorn app.main:app --port 8000

# Frontend (new terminal)
cd Collegentic/frontend
npm install
npm run dev                     # open the URL it prints
```

The demo works even without the server; adding your own colleges needs it.

**Collegentic: your multi-agent research team for college applications.**
