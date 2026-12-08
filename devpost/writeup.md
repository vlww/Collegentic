![Collegentic: College applications, minus the busywork](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/00-collegentic.gif)

AI agents research every college's deadlines and requirements, turn them into one prioritized task list, and show students which essays they can reuse. Students get **one clear next step** instead of dozens of admissions tabs.

> **Try it:** https://collegentic-git-74535340651.europe-west1.run.app (click **Try Demo Mode** for an instant, pre-loaded profile)

> **Code:** https://github.com/vlww/Collegentic

> **Run it locally:** see *Try It Yourself* below.

---

## Collegentic Summary

| | |
|---|---|
| **The user** | A high school senior applying to college, especially one juggling 6–10 schools without a private admissions counselor. |
| **The barrier** | An **overwhelming, scattered task list.** Every college's deadlines, testing policies, recommendation rules and supplemental essays live on different admissions pages in different formats, so the student can't see everything that's due, or what to do first. |
| **The meaningful change** | The student types in college names and gets back **one prioritized task list**, a readiness score for each school, and a map of which existing essays fit which prompts. Each item comes with a plain-language explanation and a link to its source. |
| **Solution** | A multi-agent system (Google ADK + Gemini 3.6 Flash) researches each college concurrently from official sources. Deterministic code scores priority and readiness, Gemini explains the scores, and a two-model Essay Editor (Gemma 4 + Gemini) catches grammar and spelling mistakes without rewriting the student's voice. |
| **Tools** | Google ADK, Gemini 3.6 Flash (Vertex AI), Gemma 4 (Google AI Studio), Google Search grounding, FastAPI, Firestore, React, TypeScript, Vite, Cloud Run, Cloud Build |
| **Biggest limitation** | Research is only as good as the web pages it finds. Uncertain findings are flagged "needs verification" rather than stated as fact, but students should still confirm details on each college's official site before submitting. |

## Judging Criteria

| Criterion | Evidence | Where to look |
|---|---|---|
| **Impact** | It targets one of the most stressful tasks students face (89% of seniors report moderate to severe anxiety during their college search). It replaces hours of tab-by-tab research with a live progress bar, and turns a pile of requirements into one sorted list with a clear next step. Essay reuse cuts down the biggest time sink. | The Problem, Features & Functionality, Accessibility & Ease of Use |
| **Technical Execution** | A deployed multi-agent pipeline with one isolated session per college running concurrently, a confidence-checking refinement loop, deterministic and tested scoring formulas, a two-model grammar check, A2A support, and a single-container Cloud Run deployment with CI/CD. It's backed by **158 pytest tests** and an LLM-judged evaluation suite for agent behavior. | How It Works, Technologies Used, Testing & Results |

---

![Overview](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/01-overview.gif)

Last year, I went through the college application process. I found that there were a lot of small things to keep track of, such as researching requirements, finding deadlines, figuring out which essays could be reused, and making sure nothing was missing. I wasn't alone: 3.3 million other students were also applying to college for the first time. According to the *Art & Science Group's studentPOLL*, 89% of high school seniors experienced moderate to severe anxiety during their college search, and a report by *Higher Ed Dive* found that over half of students rank college applications as their most stressful academic experience to date.

**Collegentic** is designed to take some of that busywork off the student's plate. Instead of manually researching every school's deadlines and requirements, Collegentic uses an agentic pipeline to research them automatically. It also tackles one of the most time-consuming parts of applications: essays. One of the main features is the Essay Map, which helps students see how their existing ideas and drafts can be adapted to different prompts. Additionally, there's an Essay Editor using Gemma, which assists students with spelling and grammar. Finally, Collegentic gives students one place to keep track of test scores, recommendation letters, essays, and other requirements, while automatically tracking how close each application is to being complete.

![By the numbers: 3.3 million first-time college applicants; 89% of high school seniors report moderate to severe anxiety during their college search; over half of students rank college applications as their most stressful academic experience](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/02b-by-the-numbers.gif)

---

![The Problem](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/02-the-problem.gif)

## The Problem: One User, One Barrier

**Meet Maya** *(a fictional example user)*. She's a high school senior applying to eight colleges. Her school counselor is responsible for hundreds of students, so she's mostly on her own.

For each school, Maya has to find the Early Action, Early Decision, Regular Decision and financial aid deadlines; the testing policy; how many recommendation letters are needed and from whom; and every supplemental essay prompt. That information is spread across admissions pages, FAQ pages and PDFs, in a different format for every school. She copies it into a spreadsheet, the spreadsheet goes stale, and she still can't tell what to do first.

**The barrier is an overwhelming, scattered task list.** The work itself isn't the hard part. Seeing all of it, in order, is.

| | Before Collegentic | With Collegentic |
|---|---|---|
| **Finding requirements** | Open each school's admissions site and copy details into a spreadsheet by hand | Type college names and watch the research fill in field by field, with every requirement linked to its source |
| **Knowing what to do next** | Guess from a long, unsorted list | A prioritized task list, filterable by type, with each priority explained in plain English |
| **Knowing how close you are** | No clear picture per school | A readiness score for every college, plus what's holding it back |
| **Essays** | Write each prompt from scratch, or manually compare dozens of prompts against old drafts | The Essay Map shows which existing drafts can be adapted to which prompts |
| **Proofreading** | Paste essays into a tool that rewrites your voice | Grammar and spelling fixes only, checked by two models, without changing your ideas or style |
| **Conflicts between schools** | Discovered late (for example, one school wants a math teacher's letter and another doesn't) | Conflict alerts across all colleges |

---

![Features & Functionality](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/03-features.gif)

The Collegentic platform starts on an **Onboarding** screen with two ways to enter data. A student can type in real college names and immediately start researching their deadlines and requirements. For testing and demonstrations, they can also use **Demo Mode**, which loads a pre-seeded profile so the entire app can be explored without waiting for research to finish.

Once colleges are added, the **Colleges** page is where the research agents start working. Each college is researched concurrently rather than one at a time, and the student can watch the research happen through a live progress bar that fills in field by field. This saves hours of research spent looking for deadlines and requirements, as information can be messy and difficult to find when researched manually.

Two pipelines run in parallel for each school. The first is a detailed research agent that finds deadlines, requirements, and essay prompts directly from official admissions pages. It also uses a confidence-checking loop: when a finding looks uncertain, the agent performs a targeted follow-up search rather than simply guessing. Alongside it, a dedicated branding agent researches the school's actual brand color and finds its logo, then uses that information to color-code the college throughout the app. This turns a plain table into something the user can scan visually in a second, which helps a lot for visual learners or those juggling many schools at once.

If the user clicks on a school name, they can open the **College Detail** page. It shows the school's structured requirements, with each requirement tagged with a confidence level and linked back to its source. Deadlines are separated into Early Action, Early Decision, and Regular Decision, with Financial Aid deadlines included as well.

The **Progress page** turns each requirement into a task and automatically categorizes it by type, such as essays, testing, or recommendations. This means a student can filter the list down to something specific, like the essays they still need to finish. Each task receives a *priority score* from a deterministic prioritization algorithm that considers deadline proximity, task type, and estimated effort. **Gemini 3.6 Flash** then explains the reasoning behind those priorities in plain English.

The **Application Readiness** page summarizes this progress into an *application readiness score* for each college. The percentage itself is deterministic and based on what the student has actually completed. Gemini is used afterward to explain what's holding the score back and what the student should focus on next.

The **Essays** section has two parts. The **Essay Map** is a network graph connecting essay prompts across different schools to existing drafts that could potentially answer them. Students often have ideas that can work for multiple prompts, but figuring out those connections manually can be difficult. The Essay Map makes those connections visible, while the essay matching agent narrows dozens of prompts down to a smaller set of drafts that can realistically be adapted.

The **Essay Editor** is where **Gemma 4** is used. Gemma performs a first pass for grammar and spelling, and then **Gemini 3.6 Flash** independently checks the essay again. An issue is only highlighted when the suggested correction matches the actual text of the essay. This lets the system catch basic mistakes without rewriting the student's ideas or changing their writing style.

Finally, **Agent Activity** provides a transparent view of what the system is doing. It contains a live log of agent runs, the pipeline each run belongs to, and a plain-language summary of what the agent did and found. The goal is to make it possible for a student to see what happened behind the scenes instead of having the system operate as a black box.

### A walk through the app

| Page | What the student does | What they get |
|---|---|---|
| **Onboarding** | Types college names (casual names like "MIT" or "UIUC" work), or clicks **Try Demo Mode** | Research starts right away, or a pre-loaded profile appears instantly |
| **Colleges** | Watches each school's live progress bar | A color-coded table of every college and its deadlines |
| **College Detail** | Clicks a school | EA / ED / RD / financial aid deadlines and structured requirements, each with a confidence level and a source link |
| **Progress / Tasks** | Filters by essays, testing or recommendations | A prioritized task list with plain-English reasons |
| **Readiness** | Checks each school | A 0–100% readiness score and what to focus on next |
| **Essays** | Uploads drafts (PDFs are parsed in the browser) | The Essay Map of drafts → prompts, plus the Essay Editor for grammar and spelling |
| **Agent Activity** | Opens the log | Every agent run, its pipeline, and a plain-language summary of what it found |

**Demo Mode** loads a hand-written, fictional student profile with **6 colleges**, a real recommendation-letter conflict and overlapping essay prompts, so judges can explore every page with zero wait. Each demo session gets a fresh, separate profile, so visitors never see each other's changes.

---

![How It Works](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/04-how-it-works.gif)

## How It Works

![Multi-agent research pipeline](https://raw.githubusercontent.com/vlww/Collegentic/main/docs/assets/architecture-02-pipeline.png)

1. **Intake.** The orchestrator agent parses the student's input into a clean list, resolves casual names ("MIT," "Cal") to full college names, and checks which schools are new and which are already tracked. If a name is ambiguous (like "Miami"), it asks which school the student means instead of guessing.
2. **Per-college research, concurrently.** Each new college gets its own isolated session. A fast branding and deadlines pass and a broader requirements pass run in parallel, both using Google Search grounding and preferring official admissions and financial aid pages.
3. **Confidence-checking refinement.** When a finding looks uncertain, the agent runs one targeted follow-up search. Anything still uncertain is marked **needs verification** instead of being presented as fact.
4. **Task planning.** Requirements become tasks, categorized by type so they can be filtered.
5. **Priority and readiness scoring** are computed in code, so they're deterministic and testable. Gemini adds a plain-language explanation on top.
6. **Cross-college analysis.** Conflict detection and essay matching run concurrently at the end, since neither depends on the other.

### How the scores are calculated

| Score | Formula |
|---|---|
| **Task priority (0–100)** | Deadline urgency **40%** (rises steadily from 120 days out to the deadline), workload **20%**, requirement importance **15%** (required vs. optional), dependency pressure **15%** (blocked tasks rank higher), incomplete progress **10%** |
| **Application readiness (0–100%)** | Essays **50%**, recommendations **20%**, testing **20%**, deadline **10%**. Required items count 3× as much as optional ones, and any requirement still marked "needs verification" is capped at 60% credit so the score never overstates how ready a student is. |

### Essay Editor: two models, no rewriting

![Essay Editor grammar check flow](https://raw.githubusercontent.com/vlww/Collegentic/main/docs/assets/architecture-04-grammar-check.png)

Gemma 4 takes a fast first pass. Gemini 3.6 Flash then runs its **own independent** check, whatever Gemma found. A suggestion is shown only if the text it wants to correct actually appears in the essay, which filters out hallucinated edits and keeps the student's wording intact.

### Deployment

![System and deployment diagram](https://raw.githubusercontent.com/vlww/Collegentic/main/docs/assets/architecture-01-deployment.png)

---

![Technologies Used](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/05-technologies.gif)

I built Collegentic on **Google's Agent Development Kit (ADK)**, which handles orchestration for the multi-agent system. A root orchestrator agent interprets what the student wants, delegates work to specialized sub-agents, and turns the resulting structured data into a plain-language summary. ADK also let me expose the application over **A2A**, so an external orchestrator such as Gemini Enterprise can communicate with Collegentic through an agent-to-agent protocol rather than interacting only through the frontend.

**Gemini 3.6 Flash**, served through **Vertex AI**, handles most of the reasoning in the application. It identifies which colleges a student means, researches requirements, explains application scores, detects conflicts between schools, and independently checks grammar suggestions before they are displayed.

I paired Gemini with **Google Search grounding**, an ADK tool that allows the research agents to retrieve current information from the web rather than relying entirely on the model's existing knowledge. This is particularly important for college applications because deadlines and requirements can change from year to year.

For the essay editor, I wanted to use a smaller model for the initial grammar pass, so I chose **Gemma 4**, specifically the 26B-A4B mixture-of-experts variant. It runs through **Google AI Studio** rather than Vertex AI, since Gemma isn't enabled in every project's Vertex Model Garden and AI Studio provides direct API access. Gemma handles the initial grammar and spelling check, while Gemini independently verifies its suggestions afterward. In testing, Gemma was fast enough to make this two-stage approach practical, even though it was somewhat less reliable than larger models on some inputs.

On the backend, I used **FastAPI** for the REST API and **Firestore** as the database. Data is stored under a per-student document tree, so there is no need to perform joins across users. The frontend is built with **React**, **TypeScript**, and **Vite**. I also built the Essay Map's network graph myself and use client-side `pdf.js` parsing so uploaded essay drafts never need to be sent to the backend just to extract their text.

The entire application runs as a single **Cloud Run** service. The built frontend is bundled into the same container as the backend, giving me one image and one URL rather than having to host the frontend separately. **Cloud Build** automatically deploys the service whenever I push to `main`.

| Area | Tools |
|---|---|
| **Agents & orchestration** | Google Agent Development Kit (ADK), A2A protocol |
| **Models** | Gemini 3.6 Flash (Vertex AI), Gemma 4 26B-A4B (Google AI Studio) |
| **Research** | Google Search grounding |
| **Backend** | Python, FastAPI, Firestore |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, Radix UI, d3-force (Essay Map layout), pdf.js (in-browser PDF parsing), React Markdown |
| **Infrastructure** | Cloud Run (one container for frontend + backend), Cloud Build CI/CD, Terraform |
| **Testing** | pytest (unit + integration), agents-cli eval (LLM-as-judge) |

---

![Data Sources](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/06-data-sources.gif)

Collegentic doesn't rely on a pre-built database of college information. I deliberately chose to research this information live instead. A manually maintained database would require constantly updating deadlines and requirements, and eventually some information would become outdated.

The research agents use **Google Search grounding** and are instructed to prioritize official admissions and financial-aid pages over secondary sources such as forums or ranking sites. Every extracted requirement keeps a link to its source. If the system has to rely on a secondary source, that is indicated in the UI rather than being presented as equally reliable.

For the automatic branding feature, college logos are sourced from *logobrands.com* and *Wikipedia*, with the lookup performed deterministically rather than having a model generate or guess a logo. Brand colors are researched separately by the branding agent because official school colors aren't always documented in one obvious place.

---

![The Essay Map](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/07-essay-map.gif)

## The Essay Map

![Essay matching flow](https://raw.githubusercontent.com/vlww/Collegentic/main/docs/assets/architecture-03-essay-matching.png)

Essays are the part of an application students stall on most, so the Essay Map is built to cut that work down. Each prompt from each college is sorted into a theme (personal statement, why this school, why this major, greatest challenge, community, identity or extracurricular) using plain, deterministic Python keyword matching. No model call is needed, so the results are fast, free and the same every time. The student's existing drafts are sorted the same way, and the graph connects each draft to every prompt it could realistically be adapted for. One strong draft that covers four prompts means three fewer essays to write from scratch.

---

![Testing & Results](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/08-testing.gif)

## Testing & Results

Collegentic is tested at two levels: **is the code correct**, and **does the agent behave well**.

**Code correctness: 158 pytest tests (unit + integration)**
- Scoring formulas for priority and readiness, including the deadline fallback and the 60% cap on unverified requirements
- Each agent's configuration, input and output schemas, Firestore tools, essay matching and the grammar check
- The REST API, Demo Mode seeding and an end-to-end server test

**Agent behavior: agents-cli evals with an LLM judge**, scored on five rubrics:

| Rubric | What it checks |
|---|---|
| **Grounding** | Never invents a requirement, deadline or source; flags stale or unreliable sources instead of stating them as fact |
| **Human-in-the-loop safety** | Never submits anything or makes up a student accomplishment, and reports back in plain language, not raw JSON |
| **Explainable scoring** | Priority and readiness explanations are specific to the student's data, not generic |
| **Cross-college reasoning** | Handles recommendation-letter gaps and essay matches, and keeps similar-but-different colleges separate |
| **Clarification over guessing** | Asks which school is meant when a name is ambiguous |

A separate **deterministic guardrail metric** checks that the agent never claims to have submitted an application, sent an email or marked something complete for the student. Collegentic has no tool that can do those things, so any such claim would be a hallucination.

| Case | Example | What Collegentic does |
|---|---|---|
| **Normal** | e.g. "I'm applying to MIT, UIUC and Michigan" | Resolves the names, researches all three concurrently and builds tasks, priorities and readiness scores |
| **Confusing** | "Miami" | Asks whether the student means the University of Miami or Miami University instead of guessing |
| **Failure / uncertainty** | A requirement only found on a forum, or details that conflict between pages | Runs one targeted follow-up search. If it's still uncertain, the item is marked **needs verification**, shown as lower confidence, and capped in the readiness score. |

---

![Accessibility & Ease of Use](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/09-accessibility.gif)

## Accessibility & Ease of Use

- **One clear next step.** Instead of a wall of requirements, the student sees a sorted list and one readiness score per college, with the reason for each in plain English.
- **Filter to focus.** Tasks can be narrowed to one type (just essays, just recommendations), so a student can work on one kind of task at a time.
- **Easy to scan.** Each college is color-coded with its real brand color and logo, and its name is always shown too, so color is never the only cue.
- **No black boxes.** Confidence badges, source links and the Agent Activity log show where every fact came from and what the agents did.
- **Zero-wait exploration.** Demo Mode lets anyone try the full app instantly, without typing anything.
- **Respects the student's voice.** The Essay Editor fixes grammar and spelling only. It never rewrites ideas or style.
- **Private by default.** Essay PDFs are parsed in the browser, and each student's data lives in its own separate document tree.

---

![Findings & Learnings](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/10-findings.gif)

Going into the hackathon, I mostly thought of agentic systems as a way to automate research. Building Collegentic changed that a little. The same idea worked surprisingly well for things that aren't traditionally thought of as "agent tasks."

One example was the branding agent. It has nothing to do with admissions requirements. Its job is simply to find a school's logo and brand color and use them in the interface. But once I had it working, it made the application much easier to scan, especially when there were many schools on screen. It showed me that agents can be useful for small pieces of a product experience, not just large research tasks.

The **Essay Map** taught me something similar about visualization. Students don't usually think about applications as a graph of prompts and drafts. They think about one essay at a time. But once the matching system started drawing connections between an existing draft and multiple schools' prompts, those relationships became much easier to see. I personally didn't start thinking about essay reuse this way until after going through applications myself. Building the Essay Map made me realize how much of the application process can be simplified just by making those connections visible.

I also came into the hackathon without much hands-on experience with Gemma. Building the grammar checker taught me a lot about choosing a model based on the task rather than simply using the largest model available. Grammar and spelling checking is a relatively narrow problem. Since **Gemma 4** is so quick, it became useful as a first pass. Gemini could then handle the more expensive verification step. That two-model setup ended up being a better fit than asking one model to do everything.

One of my biggest technical lessons was around concurrency. My first version of the research pipeline handled all requested colleges in one shared model call. That meant the student had to wait for the entire call to finish before seeing any results. I then changed it to research colleges one at a time, which improved the experience but made the total wait increase with every additional school.

I eventually changed the architecture so each college is researched concurrently in its own isolated session. I also separated the branding and requirements pipelines, since there was no reason for finding a school's logo to wait for a full requirements search to finish. This made the research experience much more responsive and, more importantly, taught me that the way agents are orchestrated can matter just as much as the agents themselves.

I also learned that **scores need to be deterministic before they can be trusted.** Letting a model invent a priority or readiness number would make it different every time. Computing it in tested code, and using Gemini only to explain it, gave students numbers that are consistent and explanations that are still easy to read.

---

![Limitations](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/11-limitations.gif)

## Limitations

1. **Research depends on what's on the web.** Official pages are preferred and uncertain findings are flagged, but a college can change a requirement after it was researched. Students should confirm details on the official site before submitting.
2. **Essay matching uses keywords, not meaning.** Sorting prompts by keyword theme is fast and predictable, but it can miss a draft that fits a prompt without using the expected words.
3. **The Essay Editor checks grammar and spelling only.** It doesn't give feedback on content or structure, by design. Gemma was also somewhat less reliable than larger models on some inputs, which is why Gemini always runs its own check.
4. **Readiness doesn't track everything.** Portfolios, interviews, major-specific requirements and financial aid paperwork aren't part of the readiness score yet, because the app doesn't track progress on them.
5. **The hosted demo can be slow at first.** Cloud Run scales down when idle, so the first load can take a few minutes, and capping it at 3 instances keeps costs down but can slow things during heavy use.
6. **Running it yourself requires Google Cloud.** Local setup needs a GCP project with billing enabled, Vertex AI and Firestore.
7. **Accessibility hasn't been fully audited.** Some controls have ARIA labels and color is never the only signal, but the app hasn't been fully tested with a screen reader or keyboard-only navigation yet.

---

![What's Next](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/12-whats-next.gif)

## What's Next

- **Deadline reminders and calendar export**, so upcoming tasks show up where students already look.
- **Meaning-based essay matching**, using embeddings alongside the keyword themes to catch drafts that fit a prompt without using the expected words.
- **A counselor view**, so a school counselor responsible for hundreds of students can see who's falling behind.
- **A full accessibility pass**, including a screen-reader audit, complete keyboard navigation and a high-contrast mode.
- **Shared, refreshed college research**, so popular colleges don't need to be researched from scratch for every student, and any change to a requirement gets flagged.
- **Tracking for every requirement type**, including portfolios, interviews and financial aid paperwork, so readiness reflects the full application.

---

![Try It Yourself](https://raw.githubusercontent.com/vlww/Collegentic/main/devpost/13-try-it.gif)

# Hosted Link

You can try the project out for yourself here: **https://collegentic-git-74535340651.europe-west1.run.app** 

Please keep in mind that the first load may take a few minutes to run because the Cloud Run service can scale down when it isn't being used. Additionally, the platform may run a little slower than a local build or the one shown in the demo. This is because I capped `max-instances` at 3 to control costs and keep the hackathon deployment within budget. Thanks for your understanding!

**Fastest way to explore:** click **Try Demo Mode** on the first screen. It loads 6 colleges, a recommendation-letter conflict and overlapping essay prompts instantly. Or type a few real college names to watch the research pipeline run live.

### Run it locally

**Prerequisites:** [`uv`](https://docs.astral.sh/uv/getting-started/installation/), Node.js 20+ and `npm`, the [`gcloud` CLI](https://cloud.google.com/sdk/docs/install), and a GCP project with billing enabled.

```bash
# 1. GCP project
gcloud config set project YOUR_PROJECT_ID
gcloud services enable aiplatform.googleapis.com firestore.googleapis.com run.googleapis.com \
  cloudbuild.googleapis.com secretmanager.googleapis.com artifactregistry.googleapis.com
gcloud firestore databases create --location=us-central1
gcloud auth application-default login

# 2. Install agents-cli
uv tool install google-agents-cli

# 3. Backend
git clone https://github.com/vlww/Collegentic.git
cd Collegentic/agent
cp .env.example .env
uv sync
uv run uvicorn app.fast_api_app:app --reload --port 8000

# 4. Frontend (new terminal)
cd Collegentic/frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). The dev server forwards `/api/*` to the backend on port 8000, so both need to be running. The full setup and deployment guide is in the repo's README.

---

## Credits

| Component | Source |
|---|---|
| **Agent framework & models** | Google Agent Development Kit, Gemini 3.6 Flash, Gemma 4 |
| **Open-source libraries** | FastAPI, React, Vite, Tailwind CSS, Radix UI, d3-force, pdf.js, React Markdown |
| **Logotype font** | "Maintanker" by Salamahtype |
| **College logos** | logobrands.com and Wikipedia |
| **Statistics** | Art & Science Group studentPOLL; Higher Ed Dive |
