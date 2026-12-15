import { v4 as uuidv4 } from "uuid";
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
  Task,
} from "./types";

/**
 * userId is a client-generated UUID persisted in localStorage — there is no
 * login yet (Google OAuth is an explicit future extension, see
 * .agents-cli-spec.md § Data Sources & Auth). This is the seam OAuth
 * replaces later; every backend route keys data off this id.
 */
const USER_ID_KEY = "collegentic.userId";

export function getUserId(): string {
  let id = localStorage.getItem(USER_ID_KEY);
  if (!id) {
    id = uuidv4();
    localStorage.setItem(USER_ID_KEY, id);
  }
  return id;
}

/** A "demo-" prefix on the client-generated id is the only signal Demo Mode
 * needs — no server round-trip required to know whether the current
 * session is a demo one. */
export function isDemoSession(): boolean {
  return getUserId().startsWith("demo-");
}

/** Starts a brand-new session under a fresh id — used both by "Try Demo
 * Mode" (prefixed, then seeded) and "Exit Demo Mode" (plain, unseeded, back
 * to a normal empty account). Never reuses an existing id: two people
 * trying Demo Mode must never see or perturb each other's session. */
function startNewSession(prefix: string): string {
  const id = `${prefix}${uuidv4()}`;
  localStorage.setItem(USER_ID_KEY, id);
  return id;
}

export function exitDemoMode(): void {
  startNewSession("");
}

/** Stores which user id last dismissed the "Tasks planned and readiness
 * scored." bubble (EssayProgressBar's done state) — once a student clicks
 * through to My Progress from it, it shouldn't keep reappearing on Colleges
 * and inviting a second submission. Keyed by the dismissing id itself
 * (rather than a plain boolean) so a fresh session — a new demo run, or
 * exiting demo mode — doesn't inherit a previous session's dismissal. */
const ESSAYS_BUBBLE_DISMISSED_KEY = "collegentic.essaysBubbleDismissed";

export function isEssaysBubbleDismissed(): boolean {
  return localStorage.getItem(ESSAYS_BUBBLE_DISMISSED_KEY) === getUserId();
}

export function dismissEssaysBubble(): void {
  localStorage.setItem(ESSAYS_BUBBLE_DISMISSED_KEY, getUserId());
}

/** Seeds a full fictional student profile under a fresh demo user id —
 * see app/demo_data.py for what gets created. */
export async function startDemoSession(): Promise<void> {
  startNewSession("demo-");
  await apiFetch("/api/demo/seed", { method: "POST" });
}

class ApiError extends Error {
  constructor(
    message: string,
    public status: number
  ) {
    super(message);
  }
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: {
      "X-User-Id": getUserId(),
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new ApiError(detail?.detail ?? res.statusText, res.status);
  }
  return res.json();
}

/** Downloads every upcoming deadline as an .ics calendar file. Uses fetch
 * + a blob link instead of a plain <a href>, because the backend needs the
 * X-User-Id header and a normal link can't send one. */
export async function downloadCalendar(reminders: string, includeTasks = true): Promise<void> {
  const params = new URLSearchParams({ reminders, include_tasks: String(includeTasks) });
  const res = await fetch(`/api/calendar.ics?${params}`, {
    headers: { "X-User-Id": getUserId() },
  });
  if (!res.ok) throw new ApiError(res.statusText, res.status);
  const url = URL.createObjectURL(await res.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = "collegentic-deadlines.ics";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export function getColleges(): Promise<College[]> {
  return apiFetch("/api/colleges");
}

export function getCollege(collegeId: string): Promise<College> {
  return apiFetch(`/api/colleges/${collegeId}`);
}

/** Null when no research run has ever started for this account. */
export function getPipelineProgress(): Promise<PipelineProgress | null> {
  return apiFetch("/api/pipeline-progress");
}

/** Drops a college and everything derived from researching it (requirements,
 * essay prompts, research sources, tasks, essay matches, conflicts, and its
 * id out of any recommendation) — see app/api.py's delete_college. */
export function deleteCollege(collegeId: string): Promise<{ id: string }> {
  return apiFetch(`/api/colleges/${collegeId}`, { method: "DELETE" });
}

export function getRequirements(collegeIds?: string[]): Promise<Requirement[]> {
  const query = collegeIds?.length ? `?college_ids=${collegeIds.join(",")}` : "";
  return apiFetch(`/api/requirements${query}`);
}

/** Same shape as Task, plus the college-deadline fallback app/api.py's
 * `_effective_deadline` resolves — Task.deadline itself stays null for most
 * tasks (see recompute_priorities' docstring), so this is what lets a
 * caller show a real date instead of "-". Every task route returns this
 * shape now, not just recomputePriorities. */
export interface PrioritizedTask extends Task {
  effectiveDeadline: string | null;
}

export function getTasks(collegeId?: string): Promise<PrioritizedTask[]> {
  const query = collegeId ? `?college_id=${collegeId}` : "";
  return apiFetch(`/api/tasks${query}`);
}

/** Refreshes priority scores only (no LLM call) — see app/api.py's
 * recompute_priorities for why this exists alongside the full agent
 * pipeline. Pass `limit` to only persist/return the top N by score (e.g.
 * Today's Priorities, which only ever shows 5) — much cheaper than scoring
 * and writing every open task just to display a handful. */
export function recomputePriorities(limit?: number): Promise<PrioritizedTask[]> {
  const query = limit !== undefined ? `?limit=${limit}` : "";
  return apiFetch(`/api/priorities/recompute${query}`, { method: "POST" });
}

/** Re-runs task planning for every already-tracked college and returns the
 * full refreshed task list — see app/api.py's replan_tasks for why this is
 * the only way to get an already-researched college's tasks re-titled
 * (orchestrator chat skips colleges it thinks are already done). Costs a
 * real LLM call per college, unlike recomputePriorities, so this is a
 * manual "Refresh titles" action, not something to call on every page
 * load. */
export function replanTasks(): Promise<PrioritizedTask[]> {
  return apiFetch("/api/tasks/replan", { method: "POST" });
}

/** Refreshes readiness scores only (no LLM call) — see app/api.py's
 * recompute_readiness. Call after updateRequirementProgress so the
 * Readiness page reflects a manual update immediately. */
export function recomputeReadiness(): Promise<College[]> {
  return apiFetch("/api/readiness/recompute", { method: "POST" });
}

/** My Progress' Test Scores section — a single account-wide answer, not
 * per college (see app/tools/scoring.py's compute_readiness_score). `kind`/
 * `score` round-trip through Firestore alongside `submitted` now (found
 * live: they used to be pure local React state, lost on every refresh). */
export interface TestScores {
  submitted: boolean;
  kind: "SAT" | "ACT";
  score: string;
}

export function getTestScores(): Promise<TestScores> {
  return apiFetch("/api/test-scores");
}

/** Always sends the full current kind/score alongside `submitted` — even
 * the Submitted/Not Submitted toggle round-trips whatever's already on
 * screen, since the backend has no notion of a partial update here. */
export function updateTestScores(scores: TestScores): Promise<TestScores> {
  return apiFetch("/api/test-scores", {
    method: "PUT",
    body: JSON.stringify(scores),
  });
}

/** My Progress' recommenders table — one recommender can cover several
 * colleges (or every one, via RECOMMENDATION_ALL_COLLEGES), so this is
 * account-wide, not scoped to a single college like Requirements. */
export function getRecommendations(): Promise<Recommendation[]> {
  return apiFetch("/api/recommendations");
}

interface RecommendationInput {
  recommenderName: string | null;
  recommenderType: RecommenderType;
  status: RecommendationStatus;
  collegeIds: string[];
}

export function createRecommendation(input: RecommendationInput): Promise<{ id: string }> {
  return apiFetch("/api/recommendations", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updateRecommendation(
  id: string,
  input: RecommendationInput
): Promise<{ id: string }> {
  return apiFetch(`/api/recommendations/${id}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}

export function deleteRecommendation(id: string): Promise<{ id: string }> {
  return apiFetch(`/api/recommendations/${id}`, { method: "DELETE" });
}

/** Re-runs just the deterministic logo lookup for every already-tracked
 * college (no LLM call, no re-research) — see app/api.py's
 * refresh_college_logos. Lets a college researched under an earlier
 * version of the logo picker pick up a later fix without a full
 * re-research pass. */
export function refreshCollegeLogos(): Promise<College[]> {
  return apiFetch("/api/colleges/refresh-logos", { method: "POST" });
}

/** The one place a student directly asserts their own progress on a
 * requirement — see app/api.py's update_requirement_progress. Omitting
 * completionPercentage lets the backend derive it from `status`. */
export function updateRequirementProgress(
  collegeId: string,
  requirementId: string,
  status: Requirement["status"],
  completionPercentage?: number,
  studentNotes?: string | null
): Promise<void> {
  return apiFetch(`/api/colleges/${collegeId}/requirements/${requirementId}`, {
    method: "PATCH",
    body: JSON.stringify({
      status,
      ...(completionPercentage !== undefined
        ? { completionPercentage }
        : {}),
      ...(studentNotes !== undefined ? { studentNotes } : {}),
    }),
  });
}

export function getResearchSources(sourceIds: string[]): Promise<ResearchSource[]> {
  if (sourceIds.length === 0) return Promise.resolve([]);
  return apiFetch(`/api/research-sources?ids=${sourceIds.join(",")}`);
}

export function getConflicts(): Promise<Conflict[]> {
  return apiFetch("/api/conflicts");
}

export function acknowledgeConflict(conflictId: string): Promise<void> {
  return apiFetch(`/api/conflicts/${conflictId}/acknowledge`, { method: "POST" });
}

export function resolveConflict(conflictId: string): Promise<void> {
  return apiFetch(`/api/conflicts/${conflictId}/resolve`, { method: "POST" });
}

export function getMaterials(): Promise<StudentMaterial[]> {
  return apiFetch("/api/materials");
}

export interface CreateMaterialInput {
  title: string;
  type: StudentMaterial["type"];
  topic?: string;
  description?: string;
  partialText?: string;
  wordCount?: number;
}

/** The one place a StudentMaterial comes into existence — see app/api.py's
 * create_material. Collegentic never writes or edits essay text itself. */
export function createMaterial(input: CreateMaterialInput): Promise<StudentMaterial> {
  return apiFetch("/api/materials", { method: "POST", body: JSON.stringify(input) });
}

/** The student editing their own existing material (Essays' "Your
 * Materials" edit icon) — see app/api.py's update_material. Same "student
 * only, never an agent" constraint as createMaterial. */
export function updateMaterial(
  materialId: string,
  input: CreateMaterialInput
): Promise<StudentMaterial> {
  return apiFetch(`/api/materials/${materialId}`, {
    method: "PUT",
    body: JSON.stringify(input),
  });
}

/** Removes a material the student no longer wants tracked — see
 * app/api.py's delete_material. Any essay match that had picked this
 * material as its best fit gets re-matched (or dropped) server-side, so a
 * refetch of essay matches after this call reflects the removal too. */
export function deleteMaterial(materialId: string): Promise<{ id: string }> {
  return apiFetch(`/api/materials/${materialId}`, { method: "DELETE" });
}

export function getEssayPrompts(collegeIds?: string[]): Promise<EssayPrompt[]> {
  const query = collegeIds?.length ? `?college_ids=${collegeIds.join(",")}` : "";
  return apiFetch(`/api/essay-prompts${query}`);
}

export function getEssayMatches(): Promise<EssayMatch[]> {
  return apiFetch("/api/essay-matches");
}

/** Essay Editor's "Check grammar" — grammar/spelling/punctuation only, on
 * whatever text is currently in the editor (may be unsaved). See
 * app/api.py's grammar_check / app/tools/grammar_check.py. */
export function checkGrammar(text: string): Promise<GrammarIssue[]> {
  return apiFetch<{ issues: GrammarIssue[] }>("/api/grammar-check", {
    method: "POST",
    body: JSON.stringify({ text }),
  }).then((res) => res.issues);
}

export function sendOrchestratorMessage(message: string): Promise<{ reply: string }> {
  return apiFetch("/api/orchestrator/messages", {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export function getAgentRuns(): Promise<AgentRun[]> {
  return apiFetch("/api/agent-runs");
}
