/**
 * The app's data layer. Pages call these functions; everything is read from
 * and saved to the student's own browser (lib/store.ts), and only the AI
 * steps go to the server (lib/server.ts, lib/pipeline.ts).
 *
 * Functions stay async so pages don't care which ones touch the network.
 */
import { buildIcs, collectEvents, parseReminderDays } from "./calendar";
import { buildDemoWorkspace } from "./demo";
import {
  deleteCollegeCascade,
  listTasks,
  recomputePriorities as rescorePriorities,
  recomputeReadiness as rescoreReadiness,
  STATUS_DEFAULT_COMPLETION,
  type PrioritizedTask,
} from "./derive";
import { recomputeEssayMatches } from "./essayMatching";
import { addColleges, recoverInterruptedRun, replanAll, resumeResearch } from "./pipeline";
import { post } from "./server";
import {
  clone,
  emptyWorkspace,
  enterDemoSession,
  getSessionId,
  isDemoId,
  leaveDemoSession,
  load,
  newId,
  nowIso,
  replace,
  update,
  type TestScores,
} from "./store";
import type {
  AgentRun,
  College,
  Conflict,
  EssayMatch,
  EssayPrompt,
  GrammarIssue,
  PipelineProgress,
  Recommendation,
  RecommendationStatus,
  RecommenderType,
  Requirement,
  ResearchSource,
  StudentMaterial,
} from "./types";

export type { PrioritizedTask, TestScores };

const read = <T>(fn: (ws: ReturnType<typeof load>) => T): Promise<T> => Promise.resolve(clone(fn(load())));
const write = <T>(fn: (ws: ReturnType<typeof load>) => T): Promise<T> => Promise.resolve(clone(update(fn)));

class NotFoundError extends Error {}

let recovered = false;
function recoverOnce(): void {
  if (recovered) return;
  recovered = true;
  recoverInterruptedRun();
}

// --- session & demo ---------------------------------------------------------

export function getUserId(): string {
  return getSessionId();
}

export function isDemoSession(): boolean {
  return isDemoId(getSessionId());
}

/** Loads the fictional demo student instantly, from data bundled with the
 * site. The student's own data is set aside and comes back on exit. */
export async function startDemoSession(): Promise<void> {
  enterDemoSession();
  replace(buildDemoWorkspace());
}

export function exitDemoMode(): void {
  leaveDemoSession();
}

/** Wipes the current session's data from this browser. */
export function clearMyData(): void {
  replace(emptyWorkspace());
}

const ESSAYS_BUBBLE_DISMISSED_KEY = "collegentic.essaysBubbleDismissed";

export function isEssaysBubbleDismissed(): boolean {
  return localStorage.getItem(ESSAYS_BUBBLE_DISMISSED_KEY) === getSessionId();
}

export function dismissEssaysBubble(): void {
  localStorage.setItem(ESSAYS_BUBBLE_DISMISSED_KEY, getSessionId());
}

// --- colleges ---------------------------------------------------------------

export function getColleges(): Promise<College[]> {
  recoverOnce();
  return read((ws) => ws.colleges);
}

export async function getCollege(collegeId: string): Promise<College> {
  const college = load().colleges.find((c) => c.id === collegeId);
  if (!college) throw new NotFoundError("College not found");
  return clone(college);
}

export function getPipelineProgress(): Promise<PipelineProgress | null> {
  recoverOnce();
  return read((ws) => ws.pipelineProgress);
}

export function deleteCollege(collegeId: string): Promise<{ id: string }> {
  return write((ws) => {
    deleteCollegeCascade(ws, collegeId);
    rescoreReadiness(ws);
    return { id: collegeId };
  });
}

/** Logos now come straight from research, so there's nothing to refresh;
 * kept so callers don't change. */
export function refreshCollegeLogos(): Promise<College[]> {
  return getColleges();
}

/** "Research and add": runs the full research pipeline (see pipeline.ts).
 * Resolves when every step has finished; progress is saved as it goes. */
export function sendOrchestratorMessage(message: string): Promise<{ reply: string }> {
  return addColleges(message);
}

export { resumeResearch };

// --- requirements & sources -----------------------------------------------

export function getRequirements(collegeIds?: string[]): Promise<Requirement[]> {
  return read((ws) =>
    collegeIds?.length ? ws.requirements.filter((r) => collegeIds.includes(r.collegeId)) : ws.requirements
  );
}

export function updateRequirementProgress(
  collegeId: string,
  requirementId: string,
  status: Requirement["status"],
  completionPercentage?: number,
  studentNotes?: string | null
): Promise<void> {
  return write((ws) => {
    const req = ws.requirements.find((r) => r.id === requirementId && r.collegeId === collegeId);
    if (!req) return;
    req.status = status;
    req.completionPercentage = completionPercentage ?? STATUS_DEFAULT_COMPLETION[status];
    if (studentNotes !== undefined) req.studentNotes = studentNotes;
  });
}

export function getResearchSources(sourceIds: string[]): Promise<ResearchSource[]> {
  if (sourceIds.length === 0) return Promise.resolve([]);
  return read((ws) => ws.researchSources.filter((s) => sourceIds.includes(s.id)));
}

// --- tasks, priorities, readiness ------------------------------------------

export function getTasks(collegeId?: string): Promise<PrioritizedTask[]> {
  return read((ws) => listTasks(ws, collegeId));
}

/** Rescores tasks (rules only, instant). `limit` returns just the top N. */
export function recomputePriorities(limit?: number): Promise<PrioritizedTask[]> {
  return write((ws) => rescorePriorities(ws, limit));
}

/** Re-plans every college's tasks with Claude (refreshes titles). */
export async function replanTasks(): Promise<PrioritizedTask[]> {
  await replanAll();
  return read((ws) => listTasks(ws));
}

export function recomputeReadiness(): Promise<College[]> {
  return write((ws) => {
    rescoreReadiness(ws);
    return ws.colleges;
  });
}

// --- test scores & recommenders --------------------------------------------

export function getTestScores(): Promise<TestScores> {
  return read((ws) => ws.testScores);
}

export function updateTestScores(scores: TestScores): Promise<TestScores> {
  return write((ws) => {
    ws.testScores = { ...scores };
    return ws.testScores;
  });
}

export function getRecommendations(): Promise<Recommendation[]> {
  return read((ws) => ws.recommendations);
}

interface RecommendationInput {
  recommenderName: string | null;
  recommenderType: RecommenderType;
  status: RecommendationStatus;
  collegeIds: string[];
}

export function createRecommendation(input: RecommendationInput): Promise<{ id: string }> {
  return write((ws) => {
    const id = newId();
    ws.recommendations.push({
      id,
      ...input,
      requestedAt: input.status !== "NotRequested" ? nowIso() : null,
    });
    return { id };
  });
}

export function updateRecommendation(id: string, input: RecommendationInput): Promise<{ id: string }> {
  return write((ws) => {
    const rec = ws.recommendations.find((r) => r.id === id);
    if (rec) {
      const requestedAt =
        rec.requestedAt ?? (input.status !== "NotRequested" ? nowIso() : null);
      Object.assign(rec, input, { requestedAt });
    }
    return { id };
  });
}

export function deleteRecommendation(id: string): Promise<{ id: string }> {
  return write((ws) => {
    ws.recommendations = ws.recommendations.filter((r) => r.id !== id);
    return { id };
  });
}

// --- conflicts --------------------------------------------------------------

export function getConflicts(): Promise<Conflict[]> {
  return read((ws) => ws.conflicts);
}

function setConflictStatus(conflictId: string, status: Conflict["status"]): Promise<void> {
  return write((ws) => {
    const conflict = ws.conflicts.find((c) => c.id === conflictId);
    if (conflict) conflict.status = status;
  });
}

export const acknowledgeConflict = (id: string) => setConflictStatus(id, "acknowledged");
export const resolveConflict = (id: string) => setConflictStatus(id, "resolved");

// --- essays -----------------------------------------------------------------

export function getMaterials(): Promise<StudentMaterial[]> {
  return read((ws) => ws.materials);
}

export interface CreateMaterialInput {
  title: string;
  type: StudentMaterial["type"];
  topic?: string;
  description?: string;
  partialText?: string;
  wordCount?: number;
}

function materialFields(input: CreateMaterialInput) {
  return {
    title: input.title,
    type: input.type,
    topic: input.topic ?? null,
    description: input.description ?? null,
    partialText: input.partialText ?? null,
    wordCount: input.wordCount ?? null,
  };
}

/** The student's own essays and notes. Collegentic never writes or edits
 * essay text itself. */
export function createMaterial(input: CreateMaterialInput): Promise<StudentMaterial> {
  return write((ws) => {
    const material: StudentMaterial = {
      id: newId(),
      ...materialFields(input),
      completionPercentage: 0,
      themes: [],
      status: "NotStarted",
      createdAt: nowIso(),
      updatedAt: nowIso(),
    };
    ws.materials.push(material);
    recomputeEssayMatches(ws);
    return material;
  });
}

export async function updateMaterial(materialId: string, input: CreateMaterialInput): Promise<StudentMaterial> {
  const updated = update((ws) => {
    const material = ws.materials.find((m) => m.id === materialId);
    if (!material) return null;
    Object.assign(material, materialFields(input), { updatedAt: nowIso() });
    recomputeEssayMatches(ws);
    return material;
  });
  if (!updated) throw new NotFoundError("Material not found");
  return clone(updated);
}

export function deleteMaterial(materialId: string): Promise<{ id: string }> {
  return write((ws) => {
    ws.materials = ws.materials.filter((m) => m.id !== materialId);
    recomputeEssayMatches(ws);
    return { id: materialId };
  });
}

export function getEssayPrompts(collegeIds?: string[]): Promise<EssayPrompt[]> {
  return read((ws) =>
    collegeIds?.length ? ws.essayPrompts.filter((p) => collegeIds.includes(p.collegeId)) : ws.essayPrompts
  );
}

/** Recomputed on every read: it's instant, and always matches the
 * student's current essays and colleges. */
export function getEssayMatches(): Promise<EssayMatch[]> {
  return write((ws) => {
    recomputeEssayMatches(ws);
    return ws.essayMatches;
  });
}

/** Essay Editor's "Check grammar" (Claude, on the server). Works on unsaved
 * text too. */
export async function checkGrammar(text: string): Promise<GrammarIssue[]> {
  const res = await post<{ issues: GrammarIssue[] }>("/api/grammar", { text });
  return res.issues;
}

// --- calendar & activity ---------------------------------------------------

/** Downloads every upcoming deadline as an .ics file, built in the browser. */
export async function downloadCalendar(reminders: string, includeTasks = true): Promise<void> {
  const ws = load();
  const ics = buildIcs(collectEvents(ws.colleges, ws.tasks, { includeTasks }), parseReminderDays(reminders));
  const url = URL.createObjectURL(new Blob([ics], { type: "text/calendar;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "collegentic-deadlines.ics";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export function getAgentRuns(): Promise<AgentRun[]> {
  recoverOnce();
  return read((ws) => [...ws.agentRuns].sort((a, b) => a.startedAt.localeCompare(b.startedAt)));
}
