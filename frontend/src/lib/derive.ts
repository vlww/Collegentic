/**
 * Everything Collegentic works out from a student's own data, without AI:
 * priorities, readiness, cleanup when a college is removed, and merging in
 * what the AI steps return. All functions edit a Workspace in place.
 */
import {
  computePriorityScore,
  computeReadinessScore,
  earliestCollegeDeadline,
  recommendationsForCollege,
  resolveEffectiveDeadline,
} from "./scoring";
import { newId, nowIso, type Workspace } from "./store";
import type { College, Conflict, Requirement, ResearchSource, Task } from "./types";

export type PrioritizedTask = Task & { effectiveDeadline: string | null };

export const STATUS_DEFAULT_COMPLETION: Record<Requirement["status"], number> = {
  NotStarted: 0,
  Planning: 15,
  InProgress: 40,
  NearlyComplete: 75,
  Complete: 100,
  Submitted: 100,
  Verified: 100,
};

// Older task descriptions sometimes repeat "verify this" notes or a
// "250-650 words recommended" range; the confidence badge already covers
// the first and the second is noise.
const VERIFY_RE = /(?:^|(?<=[.!?]\s))[^.!?]*\b(?:verify|double-check|double check)\b[^.!?]*[.!?]?\s*/gi;
const RANGE_RE = /\(?\s*\d+\s*(?:-|to)\s*\d+\s*words?\s*recommended\s*\)?/gi;

export function cleanTaskDescription(text: string | null): string | null {
  if (!text) return text;
  const cleaned = text
    .replace(VERIFY_RE, "")
    .replace(RANGE_RE, "")
    .replace(/\(\s*\)/g, "")
    .replace(/\s+([.!?,;:])/g, "$1")
    .replace(/\s{2,}/g, " ")
    .trim();
  return cleaned || null;
}

function collegesById(ws: Workspace): Map<string, College> {
  return new Map(ws.colleges.map((c) => [c.id, c]));
}

export function withEffectiveDeadline(task: Task, colleges: Map<string, College>): PrioritizedTask {
  const college = task.collegeId ? colleges.get(task.collegeId) : undefined;
  return {
    ...task,
    description: cleanTaskDescription(task.description),
    effectiveDeadline: resolveEffectiveDeadline(task.deadline, college?.deadlines),
  };
}

export function listTasks(ws: Workspace, collegeId?: string): PrioritizedTask[] {
  const colleges = collegesById(ws);
  return ws.tasks
    .filter((t) => !collegeId || t.collegeId === collegeId)
    .map((t) => withEffectiveDeadline(t, colleges));
}

/** Rescores every open task; returns open tasks by score (top `limit` if
 * given), then done tasks when no limit is set. */
export function recomputePriorities(ws: Workspace, limit?: number): PrioritizedTask[] {
  const colleges = collegesById(ws);
  const open = ws.tasks.filter((t) => t.status !== "Done");
  const scored = open
    .map((task) => {
      const effective = withEffectiveDeadline(task, colleges).effectiveDeadline;
      const result = computePriorityScore({
        deadline: effective,
        estimatedMinutes: task.estimatedMinutes,
        required: task.required,
        status: task.status,
        hasDependencies: task.dependencies.length > 0,
        category: task.category,
      });
      task.priorityScore = result.score;
      task.priorityExplanation = result.explanationFacts;
      return task;
    })
    .sort((a, b) => b.priorityScore - a.priorityScore);
  const top = limit !== undefined ? scored.slice(0, limit) : scored;
  const out = top.map((t) => withEffectiveDeadline(t, colleges));
  if (limit !== undefined) return out;
  return [...out, ...ws.tasks.filter((t) => t.status === "Done").map((t) => withEffectiveDeadline(t, colleges))];
}

export function recomputeReadiness(ws: Workspace): void {
  for (const college of ws.colleges) {
    const reqs = ws.requirements.filter((r) => r.collegeId === college.id);
    // A college with no requirements hasn't been researched yet; scoring it
    // would show a made-up number.
    if (reqs.length === 0) continue;
    const result = computeReadinessScore(
      reqs,
      college.deadlines,
      recommendationsForCollege(ws.recommendations, college.id),
      ws.testScores.submitted
    );
    college.readiness = {
      score: result.score,
      breakdown: {
        essays: result.essays,
        recommendations: result.recommendations,
        testing: result.testing,
        deadline: result.deadline,
      },
      explanation: result.explanationFacts,
      computedAt: nowIso(),
    };
  }
}

/** Removes a college and everything researched or planned for it. A
 * recommender shared with other colleges just loses this one. */
export function deleteCollegeCascade(ws: Workspace, collegeId: string): void {
  ws.colleges = ws.colleges.filter((c) => c.id !== collegeId);
  ws.requirements = ws.requirements.filter((r) => r.collegeId !== collegeId);
  ws.essayPrompts = ws.essayPrompts.filter((p) => p.collegeId !== collegeId);
  ws.researchSources = ws.researchSources.filter((s) => s.collegeId !== collegeId);
  ws.tasks = ws.tasks.filter((t) => t.collegeId !== collegeId);
  ws.essayMatches = ws.essayMatches.filter((m) => m.collegeId !== collegeId);
  ws.conflicts = ws.conflicts.filter((c) => !c.collegeIds.includes(collegeId));
  ws.recommendations = ws.recommendations
    .map((r) => ({ ...r, collegeIds: r.collegeIds.filter((id) => id !== collegeId) }))
    .filter((r) => r.collegeIds.length > 0);
}

export function newCollege(name: string): College {
  return {
    id: newId(),
    name,
    aliases: [],
    applicationType: null,
    schoolColors: { primary: null, secondary: null },
    logoUrl: null,
    status: "Planning",
    deadlines: { ea: null, ed: null, rd: null, financialAid: null },
    readiness: {
      score: 0,
      breakdown: { essays: 0, recommendations: 0, testing: 0, deadline: 0 },
      explanation: "",
      computedAt: null,
    },
    priority: 0,
    lastResearchedAt: null,
    researching: true,
    researchStage: "requirements",
  };
}

// --- applying server results ---------------------------------------------

export interface ResearchResult {
  college: {
    name: string;
    shortName?: string;
    aliases: string[];
    applicationType: College["applicationType"];
    website: string | null;
    logoUrl: string | null;
    schoolColors: College["schoolColors"];
    deadlines: College["deadlines"];
  };
  requirements: (Omit<
    Requirement,
    "id" | "collegeId" | "status" | "completionPercentage" | "dependencies" | "category" | "sourceIds" | "studentNotes"
  > & { sourceIndexes: number[]; recommendationCount?: number | null })[];
  sources: Omit<ResearchSource, "id" | "collegeId" | "dateResearched">[];
  researchedAt: string;
  cached?: boolean;
}

export function applyBranding(ws: Workspace, collegeId: string, r: ResearchResult): void {
  const college = ws.colleges.find((c) => c.id === collegeId);
  if (!college) return;
  college.name = r.college.name || college.name;
  college.shortName = r.college.shortName ?? college.name;
  college.aliases = r.college.aliases ?? [];
  college.applicationType = r.college.applicationType ?? null;
  college.website = r.college.website ?? null;
  college.logoUrl = r.college.logoUrl ?? null;
  college.schoolColors = r.college.schoolColors ?? { primary: null, secondary: null };
}

export function applyDeadlines(ws: Workspace, collegeId: string, r: ResearchResult): void {
  const college = ws.colleges.find((c) => c.id === collegeId);
  if (college) college.deadlines = r.college.deadlines;
}

export function applyRequirements(ws: Workspace, collegeId: string, r: ResearchResult): number {
  const college = ws.colleges.find((c) => c.id === collegeId);
  if (!college) return 0;
  // Re-research replaces what was found before, but keeps the student's
  // own progress on any requirement that's still there.
  const previous = new Map(
    ws.requirements
      .filter((req) => req.collegeId === collegeId)
      .map((req) => [`${req.type}|${req.description}`, req])
  );
  ws.requirements = ws.requirements.filter((req) => req.collegeId !== collegeId);
  ws.researchSources = ws.researchSources.filter((s) => s.collegeId !== collegeId);

  const sourceIds = r.sources.map((source) => {
    const id = newId();
    ws.researchSources.push({ ...source, id, collegeId, dateResearched: r.researchedAt });
    return id;
  });
  for (const item of r.requirements) {
    const old = previous.get(`${item.type}|${item.description}`);
    ws.requirements.push({
      id: old?.id ?? newId(),
      collegeId,
      type: item.type,
      description: item.description,
      required: item.required,
      status: old?.status ?? "NotStarted",
      completionPercentage: old?.completionPercentage ?? 0,
      deadline: item.deadline,
      dependencies: [],
      category: null,
      confidence: item.confidence,
      needsVerification: item.needsVerification,
      sourceIds: item.sourceIndexes.map((i) => sourceIds[i]).filter(Boolean),
      studentNotes: old?.studentNotes ?? null,
      recommendationCount: item.recommendationCount ?? null,
    });
  }
  college.researching = false;
  college.researchStage = null;
  college.lastResearchedAt = r.researchedAt;
  return r.requirements.length;
}

export interface PlannedTask {
  title: string;
  description: string | null;
  estimatedMinutes: number | null;
  category: string;
  deadline: string | null;
  required: boolean;
  sourceRequirementId: string;
}

/** One task per requirement: an existing task keeps its status and only
 * gets its wording refreshed; a requirement that's gone takes its
 * AI-made task with it. */
export function upsertTasks(ws: Workspace, collegeId: string, planned: PlannedTask[]): number {
  const liveRequirements = new Set(ws.requirements.filter((r) => r.collegeId === collegeId).map((r) => r.id));
  ws.tasks = ws.tasks.filter(
    (t) => t.collegeId !== collegeId || t.createdBy === "user" || !t.sourceRequirementId || liveRequirements.has(t.sourceRequirementId)
  );
  const bySource = new Map(ws.tasks.filter((t) => t.sourceRequirementId).map((t) => [t.sourceRequirementId!, t]));
  let added = 0;
  for (const p of planned) {
    const existing = bySource.get(p.sourceRequirementId);
    if (existing) {
      existing.title = p.title;
      existing.description = p.description;
      existing.category = p.category;
      continue;
    }
    ws.tasks.push({
      id: newId(),
      title: p.title,
      description: p.description,
      collegeId,
      category: p.category,
      deadline: p.deadline,
      estimatedMinutes: p.estimatedMinutes,
      required: p.required,
      status: "NotStarted",
      priorityScore: 0,
      priorityExplanation: "",
      dependencies: [],
      sourceRequirementId: p.sourceRequirementId,
      createdBy: "agent",
      createdAt: nowIso(),
    });
    added++;
  }
  return added;
}

/** The compact per-college summary the conflict step reads. */
export function conflictContext(ws: Workspace) {
  return ws.colleges.map((college) => {
    const reqs = ws.requirements.filter((r) => r.collegeId === college.id);
    const recReqs = reqs.filter((r) => r.type === "recommendation");
    const lined = recommendationsForCollege(ws.recommendations, college.id).filter(
      (r) => r.status !== "NotRequested"
    ).length;
    const needed = recReqs.filter((r) => r.required).reduce((n, r) => n + (r.recommendationCount || 1), 0);
    const pick = (type: string) =>
      reqs.filter((r) => r.type === type).map((r) => ({ id: r.id, description: r.description }));
    return {
      id: college.id,
      name: college.name,
      earliestDeadline: earliestCollegeDeadline(college.deadlines)?.slice(0, 10) ?? null,
      recommendationGap: Math.max(0, needed - lined),
      recommendationRequirements: pick("recommendation"),
      testingRequirements: pick("testing"),
      financialAidRequirements: pick("financial_aid"),
    };
  });
}

type DetectedConflict = Omit<Conflict, "id" | "status">;

/** Merges freshly detected conflicts with stored ones, matched by type +
 * colleges: the student's open/acknowledged/resolved choice is kept, a
 * resolved conflict is never reopened, and an open one that's no longer
 * detected is resolved automatically. */
export function mergeConflicts(ws: Workspace, detected: DetectedConflict[]): number {
  const key = (c: { type: string; collegeIds: string[] }) => `${c.type}|${[...c.collegeIds].sort().join(",")}`;
  const existing = new Map(ws.conflicts.map((c) => [key(c), c]));
  const fresh = new Set<string>();
  let added = 0;
  for (const d of detected) {
    const k = key(d);
    if (fresh.has(k)) continue;
    fresh.add(k);
    const match = existing.get(k);
    if (match) {
      Object.assign(match, { ...d, status: match.status });
    } else {
      ws.conflicts.push({ ...d, id: newId(), status: "open" });
      added++;
    }
  }
  for (const c of ws.conflicts) if (!fresh.has(key(c)) && c.status === "open") c.status = "resolved";
  return added;
}
