/** The shapes of everything Collegentic stores in the student's browser
 * (see lib/store.ts). */

export type ConfidenceLevel = "high" | "medium" | "low";

export interface SchoolColors {
  primary: string | null;
  secondary: string | null;
}

export interface CollegeDeadlines {
  ea: string | null;
  ed: string | null;
  rd: string | null;
  financialAid: string | null;
}

export interface ReadinessBreakdown {
  essays: number;
  recommendations: number;
  testing: number;
  deadline: number;
}

export interface Readiness {
  score: number;
  breakdown: ReadinessBreakdown;
  explanation: string;
  computedAt: string | null;
}

export type CollegeStatus = "Planning" | "InProgress" | "Ready" | "Submitted";

export interface College {
  id: string;
  name: string;
  /** What students call it ("Georgia Tech"), used in task titles. */
  shortName?: string;
  /** Main website domain, e.g. "gatech.edu". */
  website?: string | null;
  aliases: string[];
  applicationType: "CommonApp" | "Coalition" | "Direct" | null;
  schoolColors: SchoolColors;
  logoUrl: string | null;
  status: CollegeStatus;
  deadlines: CollegeDeadlines;
  readiness: Readiness;
  priority: number;
  lastResearchedAt: string | null;
  /** True while this college is being researched: an empty cell on its
   * row is still being looked for, so CollegeTable shows a spinner. */
  researching: boolean;
  /** "requirements" while research is running, otherwise null. */
  researchStage: string | null;
}

/** Progress of the latest "add colleges" run, shown on the Colleges page.
 * Null when nothing has run yet. */
export interface PipelineProgress {
  totalColleges: number;
  completedColleges: number;
  /** "researching" while colleges are still being found/extracted,
   * "planning" once every college's own research is done but tasks/
   * readiness haven't finished yet, "essays" once those have but essay
   * matching/conflict detection are still running, "done" once everything
   * has finished. */
  stage: "researching" | "planning" | "essays" | "done";
}

export type RequirementStatus =
  | "NotStarted"
  | "Planning"
  | "InProgress"
  | "NearlyComplete"
  | "Complete"
  | "Submitted"
  | "Verified";

export interface Requirement {
  id: string;
  collegeId: string;
  type: string;
  description: string;
  required: boolean;
  status: RequirementStatus;
  completionPercentage: number;
  deadline: string | null;
  dependencies: string[];
  category: string | null;
  confidence: ConfidenceLevel;
  needsVerification: boolean;
  sourceIds: string[];
  studentNotes: string | null;
  /** For recommendation requirements: how many letters it covers. */
  recommendationCount?: number | null;
}

export interface ResearchSource {
  id: string;
  collegeId: string;
  url: string;
  title: string;
  dateResearched: string;
  official: boolean;
  confidence: ConfidenceLevel;
  excerpt: string | null;
}

export type TaskStatus = "NotStarted" | "InProgress" | "Blocked" | "Done";

export interface Task {
  id: string;
  title: string;
  description: string | null;
  collegeId: string | null;
  category: string | null;
  deadline: string | null;
  estimatedMinutes: number | null;
  required: boolean;
  status: TaskStatus;
  priorityScore: number;
  priorityExplanation: string;
  dependencies: string[];
  sourceRequirementId: string | null;
  createdBy: "agent" | "user";
  createdAt: string | null;
}

export type ConflictType =
  | "recommendation"
  | "essay"
  | "deadline"
  | "testing"
  | "financialAid";

export type ConflictSeverity = "low" | "medium" | "high";

export type ConflictStatus = "open" | "acknowledged" | "resolved";

export interface Conflict {
  id: string;
  type: ConflictType;
  collegeIds: string[];
  description: string;
  recommendation: string;
  severity: ConflictSeverity;
  relatedRequirementIds: string[];
  status: ConflictStatus;
}

export type MaterialType =
  | "CommonApp"
  | "Supplemental"
  | "ActivityDescription"
  | "Award"
  | "Note"
  | "Idea";

export type MaterialStatus =
  | "NotStarted"
  | "Idea"
  | "Drafting"
  | "InProgress"
  | "NearlyComplete"
  | "Complete"
  | "Submitted";

export interface StudentMaterial {
  id: string;
  title: string;
  type: MaterialType;
  topic: string | null;
  description: string | null;
  partialText: string | null;
  completionPercentage: number;
  wordCount: number | null;
  themes: string[];
  status: MaterialStatus;
  createdAt: string | null;
  updatedAt: string | null;
}

export interface EssayPrompt {
  id: string;
  collegeId: string;
  text: string;
  wordLimit: number | null;
  required: boolean;
  category: string | null;
  requirementId: string | null;
}

export type MatchRecommendation = "adapt" | "new";

export interface EssayMatch {
  id: string;
  promptId: string;
  collegeId: string;
  materialId: string;
  matchScore: number;
  sharedThemes: string[];
  recommendation: MatchRecommendation;
  reasoning: string;
  computedAt: string | null;
}

export type RecommenderType =
  | "TeacherSTEM"
  | "TeacherHumanities"
  | "Counselor"
  | "Employer"
  | "Other";

export type RecommendationStatus = "NotRequested" | "Requested" | "Submitted";

/** Sentinel inside `collegeIds` meaning "every college I'm tracking" — the
 * My Progress recommenders table's "All" option, resolved dynamically
 * against the current college list rather than a frozen snapshot.  */
export const RECOMMENDATION_ALL_COLLEGES = "ALL";

export interface Recommendation {
  id: string;
  recommenderName: string | null;
  recommenderType: RecommenderType;
  status: RecommendationStatus;
  collegeIds: string[];
  requestedAt: string | null;
}

/** A single grammar/spelling/punctuation mistake flagged by the Essay
 * Editor's grammar check (server/app/grammar.py) — `original` is
 * always a verbatim substring of the essay text it was checked against, so
 * the frontend can locate and highlight it by literal string match. */
export interface GrammarIssue {
  original: string;
  suggestion: string;
  explanation: string;
}

export type AgentRunStatus = "running" | "completed" | "waiting_for_user" | "failed";

export interface AgentRun {
  id: string;
  pipelineRunId: string;
  agentName: string;
  status: AgentRunStatus;
  startedAt: string;
  completedAt: string | null;
  summary: string | null;
  relatedCollegeIds: string[];
  errorMessage: string | null;
}
