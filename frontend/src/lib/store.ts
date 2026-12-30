import { v4 as uuidv4 } from "uuid";
import type {
  AgentRun,
  College,
  Conflict,
  EssayMatch,
  EssayPrompt,
  PipelineProgress,
  Recommendation,
  Requirement,
  ResearchSource,
  StudentMaterial,
  Task,
} from "./types";

/**
 * Everything a student has in Collegentic, kept in their own browser
 * (localStorage). There are no accounts: the server never stores student
 * data, it only runs the AI steps. Each session (a student's own, or a
 * demo) gets its own workspace key, so trying the demo never touches the
 * student's real data.
 */
export interface TestScores {
  submitted: boolean;
  kind: "SAT" | "ACT";
  score: string;
}

export interface Workspace {
  version: 1;
  colleges: College[];
  requirements: Requirement[];
  researchSources: ResearchSource[];
  essayPrompts: EssayPrompt[];
  essayMatches: EssayMatch[];
  materials: StudentMaterial[];
  recommendations: Recommendation[];
  conflicts: Conflict[];
  tasks: Task[];
  agentRuns: AgentRun[];
  testScores: TestScores;
  pipelineProgress: PipelineProgress | null;
}

export function emptyWorkspace(): Workspace {
  return {
    version: 1,
    colleges: [],
    requirements: [],
    researchSources: [],
    essayPrompts: [],
    essayMatches: [],
    materials: [],
    recommendations: [],
    conflicts: [],
    tasks: [],
    agentRuns: [],
    testScores: { submitted: false, kind: "SAT", score: "" },
    pipelineProgress: null,
  };
}

const SESSION_KEY = "collegentic.userId";
const OWN_SESSION_KEY = "collegentic.ownUserId";
const workspaceKey = (id: string) => `collegentic.workspace.${id}`;

export const newId = () => uuidv4().replace(/-/g, "").slice(0, 20);
export const nowIso = () => new Date().toISOString();

export function getSessionId(): string {
  let id = localStorage.getItem(SESSION_KEY);
  if (!id) {
    id = uuidv4();
    localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

export function isDemoId(id: string): boolean {
  return id.startsWith("demo-");
}

/** Switches to a fresh demo session, remembering the student's own session
 * so leaving the demo brings their real data back. */
export function enterDemoSession(): string {
  const current = getSessionId();
  if (!isDemoId(current)) localStorage.setItem(OWN_SESSION_KEY, current);
  else localStorage.removeItem(workspaceKey(current));
  const id = `demo-${uuidv4()}`;
  localStorage.setItem(SESSION_KEY, id);
  cache = null;
  return id;
}

export function leaveDemoSession(): void {
  const current = getSessionId();
  if (isDemoId(current)) localStorage.removeItem(workspaceKey(current));
  const own = localStorage.getItem(OWN_SESSION_KEY);
  localStorage.setItem(SESSION_KEY, own && !isDemoId(own) ? own : uuidv4());
  cache = null;
}

let cache: { id: string; ws: Workspace } | null = null;

// Another tab saved: drop our copy so the next read picks theirs up.
if (typeof window !== "undefined") {
  window.addEventListener("storage", (event) => {
    if (event.key?.startsWith("collegentic.")) cache = null;
  });
}

export function load(): Workspace {
  const id = getSessionId();
  if (cache?.id === id) return cache.ws;
  let ws = emptyWorkspace();
  const raw = localStorage.getItem(workspaceKey(id));
  if (raw) {
    try {
      ws = { ...emptyWorkspace(), ...(JSON.parse(raw) as Partial<Workspace>) };
    } catch {
      ws = emptyWorkspace();
    }
  }
  cache = { id, ws };
  return ws;
}

export function save(ws: Workspace): void {
  const id = getSessionId();
  cache = { id, ws };
  try {
    localStorage.setItem(workspaceKey(id), JSON.stringify(ws));
  } catch {
    // Storage full or blocked (e.g. private mode): keep working in memory.
  }
}

/** Applies `fn` to the current workspace and saves it. Returns fn's result. */
export function update<T>(fn: (ws: Workspace) => T): T {
  const ws = load();
  const result = fn(ws);
  save(ws);
  return result;
}

export function replace(ws: Workspace): void {
  save(ws);
}

/** Deep copy, so callers can't mutate stored objects by accident. */
export function clone<T>(value: T): T {
  return structuredClone(value);
}
