/**
 * The research pipeline that runs when a student adds colleges. Each step
 * is logged as an "agent run" for the Agent Activity page:
 *
 * 1. college_intake_agent   turns the student's message into college names (Claude)
 * 2. research_agent         researches each college's official pages, 3 at a time (Claude + web search)
 * 3. task_planning_agent    turns each college's requirements into tasks (Claude)
 * 4. readiness_agent        scores how ready each application is (rules, in the browser)
 * 5. priority_agent         ranks every task (rules, in the browser)
 * 6. essay_matching_agent   finds essays the student can reuse (rules, in the browser)
 * 7. conflict_agent         finds clashes across colleges (rules + Claude)
 *
 * Results are saved to the browser step by step, so the Colleges page
 * (which polls the store) shows them landing live. Runs are queued: adding
 * more colleges while one run is going waits for it to finish.
 */
import {
  applyBranding,
  applyDeadlines,
  applyRequirements,
  conflictContext,
  mergeConflicts,
  newCollege,
  recomputePriorities,
  recomputeReadiness,
  upsertTasks,
  type PlannedTask,
  type ResearchResult,
} from "./derive";
import { recomputeEssayMatches } from "./essayMatching";
import { post } from "./server";
import { load, newId, nowIso, update } from "./store";
import type { Conflict } from "./types";

const RESEARCH_CONCURRENCY = 3;
const REVEAL_PAUSE_MS = 350;

let queue: Promise<unknown> = Promise.resolve();
let activeRuns = 0;

export function isPipelineActive(): boolean {
  return activeRuns > 0;
}

function enqueue<T>(job: () => Promise<T>): Promise<T> {
  const run = queue.then(async () => {
    activeRuns++;
    try {
      return await job();
    } finally {
      activeRuns--;
    }
  });
  queue = run.catch(() => undefined);
  return run;
}

const pause = (ms: number) => new Promise((r) => setTimeout(r, ms));
const errorText = (err: unknown) => (err instanceof Error ? err.message : String(err));

function startRun(pipelineRunId: string, agentName: string, relatedCollegeIds: string[] = []): string {
  const id = newId();
  update((ws) =>
    ws.agentRuns.push({
      id,
      pipelineRunId,
      agentName,
      status: "running",
      startedAt: nowIso(),
      completedAt: null,
      summary: null,
      relatedCollegeIds,
      errorMessage: null,
    })
  );
  return id;
}

function finishRun(id: string, summary: string, failed?: string): void {
  update((ws) => {
    const run = ws.agentRuns.find((r) => r.id === id);
    if (!run) return;
    run.status = failed ? "failed" : "completed";
    run.completedAt = nowIso();
    run.summary = summary;
    run.errorMessage = failed ?? null;
  });
}

async function researchOne(pipelineRunId: string, collegeId: string): Promise<boolean> {
  const college = load().colleges.find((c) => c.id === collegeId);
  if (!college) return false;
  const runId = startRun(pipelineRunId, "research_agent", [collegeId]);
  try {
    const result = await post<ResearchResult>("/api/research", { name: college.name });

    // Another tracked college turned out to be the same school (e.g. "MIT"
    // added again under its full name): drop this duplicate.
    const duplicate = load().colleges.find(
      (c) => c.id !== collegeId && c.name.toLowerCase() === result.college.name.toLowerCase()
    );
    if (duplicate) {
      update((ws) => {
        ws.colleges = ws.colleges.filter((c) => c.id !== collegeId);
      });
      finishRun(runId, `${result.college.name} is already on your list, so it wasn't added twice.`);
      return false;
    }

    // Reveal results in steps (logo, then deadlines, then requirements) so
    // the table fills in visibly rather than all at once.
    update((ws) => applyBranding(ws, collegeId, result));
    await pause(REVEAL_PAUSE_MS);
    update((ws) => applyDeadlines(ws, collegeId, result));
    await pause(REVEAL_PAUSE_MS);
    const count = update((ws) => applyRequirements(ws, collegeId, result));
    const official = result.sources.filter((s) => s.official).length;
    finishRun(
      runId,
      `Found ${count} requirement(s) for ${result.college.name} from ${result.sources.length} source(s), ${official} official` +
        (result.cached ? " (saved research)." : ".")
    );
    return true;
  } catch (err) {
    update((ws) => {
      const c = ws.colleges.find((x) => x.id === collegeId);
      if (c) {
        c.researching = false;
        c.researchStage = null;
      }
    });
    finishRun(runId, `Research for ${college.name} didn't finish.`, errorText(err));
    return false;
  } finally {
    update((ws) => {
      if (ws.pipelineProgress) ws.pipelineProgress.completedColleges += 1;
    });
  }
}

async function planOne(pipelineRunId: string, collegeId: string): Promise<void> {
  const ws = load();
  const college = ws.colleges.find((c) => c.id === collegeId);
  const requirements = ws.requirements.filter((r) => r.collegeId === collegeId);
  if (!college || requirements.length === 0) return;
  const runId = startRun(pipelineRunId, "task_planning_agent", [collegeId]);
  try {
    const plan = await post<{ tasks: PlannedTask[] }>("/api/plan", {
      college: { name: college.name, shortName: college.shortName ?? college.name },
      requirements: requirements.map((r) => ({
        id: r.id,
        type: r.type,
        description: r.description,
        required: r.required,
        deadline: r.deadline,
      })),
    });
    const added = update((w) => upsertTasks(w, collegeId, plan.tasks));
    finishRun(runId, `Planned ${plan.tasks.length} task(s) for ${college.name} (${added} new).`);
  } catch (err) {
    finishRun(runId, `Task planning for ${college.name} didn't finish.`, errorText(err));
  }
}

/** Steps 3-7 for the given colleges (planning) and for everything (scores,
 * essays, conflicts). */
async function finish(pipelineRunId: string, collegeIdsToPlan: string[]): Promise<void> {
  update((ws) => {
    if (ws.pipelineProgress) ws.pipelineProgress.stage = "planning";
  });
  for (const id of collegeIdsToPlan) await planOne(pipelineRunId, id);

  let runId = startRun(pipelineRunId, "readiness_agent");
  update((ws) => recomputeReadiness(ws));
  finishRun(runId, `Scored readiness for ${load().colleges.length} college(s).`);

  runId = startRun(pipelineRunId, "priority_agent");
  const ranked = update((ws) => recomputePriorities(ws));
  finishRun(runId, `Ranked ${ranked.length} task(s) by deadline, workload and importance.`);

  update((ws) => {
    if (ws.pipelineProgress) ws.pipelineProgress.stage = "essays";
  });
  runId = startRun(pipelineRunId, "essay_matching_agent");
  update((ws) => recomputeEssayMatches(ws));
  finishRun(runId, `Found ${load().essayMatches.length} essay reuse match(es).`);

  const context = conflictContext(load());
  if (context.length >= 2) {
    runId = startRun(pipelineRunId, "conflict_agent", context.map((c) => c.id));
    try {
      const result = await post<{ conflicts: Omit<Conflict, "id" | "status">[] }>("/api/conflicts", {
        colleges: context,
      });
      const added = update((ws) => mergeConflicts(ws, result.conflicts));
      finishRun(runId, `Checked ${context.length} colleges for conflicts: ${result.conflicts.length} found, ${added} new.`);
    } catch (err) {
      finishRun(runId, "Conflict check didn't finish.", errorText(err));
    }
  }

  update((ws) => {
    if (ws.pipelineProgress) ws.pipelineProgress.stage = "done";
  });
}

async function researchAll(pipelineRunId: string, collegeIds: string[]): Promise<string[]> {
  const done: string[] = [];
  let next = 0;
  async function worker() {
    while (next < collegeIds.length) {
      const id = collegeIds[next++];
      if (await researchOne(pipelineRunId, id)) done.push(id);
    }
  }
  await Promise.all(Array.from({ length: Math.min(RESEARCH_CONCURRENCY, collegeIds.length) }, worker));
  return done;
}

/** "Research and add": the student's free-text list of colleges. */
export function addColleges(message: string): Promise<{ reply: string }> {
  return enqueue(async () => {
    const pipelineRunId = newId();
    const intakeRun = startRun(pipelineRunId, "college_intake_agent");
    let names: string[];
    let unclear: string[] = [];
    try {
      const existing = load().colleges.flatMap((c) => [c.name, ...(c.aliases ?? [])]);
      const parsed = await post<{ colleges: string[]; unclear: string[] }>("/api/intake", { message, existing });
      names = parsed.colleges;
      unclear = parsed.unclear;
    } catch (err) {
      finishRun(intakeRun, "Couldn't read the college list.", errorText(err));
      throw err;
    }
    const note = unclear.length ? ` Not sure which college you meant by: ${unclear.join(", ")}.` : "";
    if (names.length === 0) {
      finishRun(intakeRun, `No new colleges found in the message.${note}`);
      return { reply: `I didn't find any new colleges to add.${note}` };
    }
    finishRun(intakeRun, `Adding ${names.join(", ")}.${note}`);

    const colleges = names.map(newCollege);
    update((ws) => {
      ws.colleges.push(...colleges);
      ws.pipelineProgress = { totalColleges: colleges.length, completedColleges: 0, stage: "researching" };
    });
    const researched = await researchAll(pipelineRunId, colleges.map((c) => c.id));
    await finish(pipelineRunId, researched);
    const failed = colleges.length - researched.length;
    return {
      reply:
        `Researched ${researched.length} of ${colleges.length} college(s).` +
        (failed ? ` ${failed} didn't finish; use Resume research to try again.` : "") +
        note,
    };
  });
}

/** Retries every college that has no requirements yet, then reruns the
 * planning, scoring, essay and conflict steps. */
export function resumeResearch(): Promise<{ reply: string }> {
  return enqueue(async () => {
    const pipelineRunId = newId();
    const ws = load();
    const pending = ws.colleges
      .filter((c) => !ws.requirements.some((r) => r.collegeId === c.id))
      .map((c) => c.id);
    const needsTasks = ws.colleges
      .filter(
        (c) =>
          ws.requirements.some((r) => r.collegeId === c.id) &&
          !ws.tasks.some((t) => t.collegeId === c.id)
      )
      .map((c) => c.id);
    update((w) => {
      for (const c of w.colleges) if (pending.includes(c.id)) {
        c.researching = true;
        c.researchStage = "requirements";
      }
      w.pipelineProgress = { totalColleges: pending.length, completedColleges: 0, stage: "researching" };
    });
    const researched = await researchAll(pipelineRunId, pending);
    await finish(pipelineRunId, [...needsTasks, ...researched]);
    return { reply: `Resumed: researched ${researched.length} of ${pending.length} college(s).` };
  });
}

/** Re-plans tasks for every college (refreshes titles and descriptions). */
export function replanAll(): Promise<void> {
  return enqueue(async () => {
    const pipelineRunId = newId();
    for (const c of load().colleges) await planOne(pipelineRunId, c.id);
    update((ws) => recomputePriorities(ws));
  });
}

/** If the page was closed mid-run, nothing is still working on those
 * colleges: stop their spinners and mark the run failed, so the Colleges
 * page offers "Resume research". */
export function recoverInterruptedRun(): void {
  if (isPipelineActive()) return;
  const ws = load();
  const stuck =
    ws.colleges.some((c) => c.researching) ||
    ws.agentRuns.some((r) => r.status === "running") ||
    (ws.pipelineProgress !== null && ws.pipelineProgress.stage !== "done");
  if (!stuck) return;
  update((w) => {
    for (const c of w.colleges) {
      c.researching = false;
      c.researchStage = null;
    }
    for (const r of w.agentRuns) {
      if (r.status === "running") {
        r.status = "failed";
        r.completedAt = nowIso();
        r.errorMessage = "Interrupted: the page was closed or reloaded before this step finished.";
      }
    }
    if (w.pipelineProgress) w.pipelineProgress.stage = "done";
  });
}
