/**
 * Demo Mode: a fictional student with 6 colleges, essays in progress, mixed
 * recommendation status, a stale research source, overlapping essay prompts
 * and a real recommendation conflict. It loads instantly from a file
 * bundled with the site, so it works with no server, no wait and no cost.
 *
 * The profile was captured at a fixed moment; every date in it is shifted
 * forward by the time since then, so deadlines are always the same number
 * of days away as when it was written.
 */
import profile from "./demoProfile.json";
import { recomputePriorities, recomputeReadiness } from "./derive";
import { recomputeEssayMatches } from "./essayMatching";
import { emptyWorkspace, type Workspace } from "./store";

const ISO_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/;

function shiftDates<T>(value: T, deltaMs: number): T {
  if (typeof value === "string" && ISO_RE.test(value)) {
    return new Date(new Date(value).getTime() + deltaMs).toISOString() as T;
  }
  if (Array.isArray(value)) return value.map((v) => shiftDates(v, deltaMs)) as T;
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value).map(([k, v]) => [k, shiftDates(v, deltaMs)])
    ) as T;
  }
  return value;
}

export function buildDemoWorkspace(now: Date = new Date()): Workspace {
  const { capturedAt, ...data } = profile as unknown as Omit<Workspace, "version" | "pipelineProgress"> & {
    capturedAt: string;
  };
  const delta = now.getTime() - new Date(capturedAt).getTime();
  const ws: Workspace = {
    ...emptyWorkspace(),
    ...shiftDates(structuredClone(data), delta),
    pipelineProgress: { totalColleges: data.colleges.length, completedColleges: data.colleges.length, stage: "done" },
  };
  recomputeEssayMatches(ws);
  recomputeReadiness(ws);
  recomputePriorities(ws);
  return ws;
}
