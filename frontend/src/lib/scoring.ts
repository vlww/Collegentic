/**
 * Deterministic, explainable scoring. No AI involved: the same inputs
 * always give the same score, and every score comes with a plain sentence
 * listing the facts behind it.
 *
 * Priority (0-100) weights five things, deadline urgency most:
 * - deadline urgency 40%: 0 at 120+ days out, 100 at or past the deadline.
 *   Recommendation tasks count as 21 days more urgent (recommenders need
 *   lead time).
 * - workload 20%: 0 minutes to 100 at 400+ minutes of work.
 * - importance 15%: 100 if required, 40 if optional.
 * - dependencies 15%: 100 if blocked, 40 with unmet dependencies.
 * - progress 10%: 100 not started, 75 blocked, 50 in progress.
 *
 * Readiness (0-100) per college: essays 50%, recommendations 20%,
 * testing 20%, time left before the nearest deadline 10%.
 */
import {
  RECOMMENDATION_ALL_COLLEGES,
  type CollegeDeadlines,
  type Recommendation,
  type RecommendationStatus,
  type Requirement,
} from "./types";

const DEADLINE_HORIZON_DAYS = 120;
const WORKLOAD_CAP_MINUTES = 400;
export const RECOMMENDATION_LEAD_TIME_DAYS = 21;
const DAY_MS = 86_400_000;

const PROGRESS_BY_STATUS: Record<string, number> = {
  NotStarted: 100,
  Blocked: 75,
  InProgress: 50,
  Done: 0,
};

const clamp = (v: number, lo = 0, hi = 100) => Math.max(lo, Math.min(hi, v));
const round1 = (v: number) => Math.round(v * 10) / 10;

export function daysUntil(when: string | Date, now: Date = new Date()): number {
  const t = typeof when === "string" ? new Date(when).getTime() : when.getTime();
  return Math.floor((t - now.getTime()) / DAY_MS);
}

function urgencyFraction(days: number | null): number {
  if (days === null) return 0;
  return clamp(1 - days / DEADLINE_HORIZON_DAYS, 0, 1);
}

/** The college's next deadline: the earliest one that hasn't passed yet.
 * Once early deadlines have passed, a student is applying Regular
 * Decision, so a passed Early Action date shouldn't drive urgency. If
 * every deadline has passed, the latest one is returned. */
export function earliestCollegeDeadline(
  d: CollegeDeadlines | null | undefined,
  now: Date = new Date()
): string | null {
  if (!d) return null;
  const all = [d.ea, d.ed, d.rd, d.financialAid]
    .filter((x): x is string => !!x)
    .sort((a, b) => new Date(a).getTime() - new Date(b).getTime());
  if (all.length === 0) return null;
  const today = new Date(now.toISOString().slice(0, 10) + "T00:00:00Z").getTime();
  return all.find((x) => new Date(x).getTime() >= today) ?? all[all.length - 1];
}

/** A task with no deadline of its own is due when its college's
 * application is, so the college's nearest deadline stands in for scoring. */
export function resolveEffectiveDeadline(
  taskDeadline: string | null,
  collegeDeadlines: CollegeDeadlines | null | undefined,
  now: Date = new Date()
): string | null {
  return taskDeadline ?? earliestCollegeDeadline(collegeDeadlines, now);
}

export interface PriorityInput {
  deadline: string | null;
  estimatedMinutes: number | null;
  required: boolean;
  status: string;
  hasDependencies: boolean;
  category?: string | null;
  now?: Date;
}

export interface PriorityBreakdown {
  score: number;
  deadlineUrgency: number;
  workloadPressure: number;
  requirementImportance: number;
  dependencyPressure: number;
  incompleteProgress: number;
  daysUntilDeadline: number | null;
  explanationFacts: string;
}

export function computePriorityScore(input: PriorityInput): PriorityBreakdown {
  const now = input.now ?? new Date();
  let days: number | null = null;
  let leadTime = false;
  let urgency = 0;
  if (input.deadline) {
    days = daysUntil(input.deadline, now);
    let effective = days;
    if (input.category === "recommendation") {
      effective -= RECOMMENDATION_LEAD_TIME_DAYS;
      leadTime = true;
    }
    urgency = 100 * urgencyFraction(effective);
  }
  const workload = clamp((100 * (input.estimatedMinutes ?? 0)) / WORKLOAD_CAP_MINUTES);
  const importance = input.required ? 100 : 40;
  const dependency =
    input.status === "Blocked" ? 100 : input.hasDependencies ? 40 : 0;
  const progress = PROGRESS_BY_STATUS[input.status] ?? 100;
  const score =
    0.4 * urgency + 0.2 * workload + 0.15 * importance + 0.15 * dependency + 0.1 * progress;

  const parts: string[] = [];
  if (days === null) parts.push("no known deadline");
  else if (days < 0) parts.push(`deadline was ${Math.abs(days)} day(s) ago`);
  else parts.push(`deadline is ${days} day(s) away`);
  if (leadTime)
    parts.push(
      `recommenders typically need ~${RECOMMENDATION_LEAD_TIME_DAYS} days lead time, so treat this as more urgent than the raw date suggests`
    );
  if (input.estimatedMinutes) parts.push(`estimated ${input.estimatedMinutes} minutes of work`);
  parts.push(input.required ? "required" : "optional");
  parts.push(`status: ${input.status}`);
  if (input.hasDependencies) parts.push("has unmet dependencies");

  return {
    score: round1(score),
    deadlineUrgency: round1(urgency),
    workloadPressure: round1(workload),
    requirementImportance: round1(importance),
    dependencyPressure: round1(dependency),
    incompleteProgress: round1(progress),
    daysUntilDeadline: days,
    explanationFacts: parts.join("; "),
  };
}

// --- readiness -------------------------------------------------------------

const UNVERIFIED_CAP = 60;
const REC_STATUS_COMPLETION: Record<RecommendationStatus, number> = {
  NotRequested: 0,
  Requested: 50,
  Submitted: 100,
};

type RequirementLike = Pick<
  Requirement,
  "type" | "required" | "completionPercentage" | "needsVerification"
> & { recommendationCount?: number | null };

function categoryCompletion(reqs: RequirementLike[]): number {
  if (reqs.length === 0) return 100;
  let sum = 0;
  let total = 0;
  for (const r of reqs) {
    const weight = r.required ? 3 : 1;
    let completion = r.completionPercentage;
    if (r.needsVerification) completion = Math.min(completion, UNVERIFIED_CAP);
    sum += weight * completion;
    total += weight;
  }
  return sum / total;
}

export function recommendationsForCollege(
  recs: Recommendation[],
  collegeId: string
): Recommendation[] {
  return recs.filter(
    (r) => r.collegeIds.includes(collegeId) || r.collegeIds.includes(RECOMMENDATION_ALL_COLLEGES)
  );
}

export function requiredRecommendationCount(reqs: RequirementLike[]): number {
  return reqs
    .filter((r) => r.type === "recommendation" && r.required)
    .reduce((n, r) => n + (r.recommendationCount || 1), 0);
}

export interface ReadinessResult {
  score: number;
  essays: number;
  recommendations: number;
  testing: number;
  deadline: number;
  explanationFacts: string;
}

export function computeReadinessScore(
  reqs: RequirementLike[],
  deadlines: CollegeDeadlines | null | undefined,
  recs: Recommendation[],
  testScoresSubmitted: boolean,
  now: Date = new Date()
): ReadinessResult {
  const essays = categoryCompletion(reqs.filter((r) => r.type === "essay"));
  const needed = requiredRecommendationCount(reqs);
  const recommendations =
    needed <= 0
      ? 100
      : clamp(recs.reduce((n, r) => n + REC_STATUS_COMPLETION[r.status], 0) / needed);
  const testing = testScoresSubmitted ? 100 : 0;
  const nearest = earliestCollegeDeadline(deadlines, now);
  const days = nearest ? daysUntil(nearest, now) : null;
  const deadline = 100 * (1 - urgencyFraction(days));
  const score = clamp(0.5 * essays + 0.2 * recommendations + 0.2 * testing + 0.1 * deadline);

  const parts = [
    `essays ${essays.toFixed(0)}% complete`,
    `recommendations ${recommendations.toFixed(0)}% complete`,
    `testing ${testing.toFixed(0)}% complete`,
  ];
  if (days === null) parts.push("no known deadline");
  else if (days < 0) parts.push(`deadline was ${Math.abs(days)} day(s) ago`);
  else parts.push(`deadline is ${days} day(s) away`);
  const unresolved = reqs.filter((r) => r.needsVerification).length;
  if (unresolved) parts.push(`${unresolved} requirement(s) still need research verification`);

  return {
    score: round1(score),
    essays: round1(essays),
    recommendations: round1(recommendations),
    testing: round1(testing),
    deadline: round1(deadline),
    explanationFacts: parts.join("; "),
  };
}
