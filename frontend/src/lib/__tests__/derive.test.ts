import { describe, expect, it } from "vitest";
import { buildDemoWorkspace } from "../demo";
import { deleteCollegeCascade, mergeConflicts, recomputePriorities, upsertTasks } from "../derive";
import { earliestCollegeDeadline } from "../scoring";

describe("demo profile", () => {
  it("loads 6 colleges with dates shifted to stay in the future", () => {
    const ws = buildDemoWorkspace(new Date("2027-06-01T00:00:00Z"));
    expect(ws.colleges).toHaveLength(6);
    const soonest = ws.colleges.map((c) => earliestCollegeDeadline(c.deadlines)).filter(Boolean).sort()[0]!;
    expect(new Date(soonest).getTime()).toBeGreaterThan(new Date("2027-06-01T00:00:00Z").getTime());
    expect(ws.conflicts.length).toBeGreaterThan(0);
    expect(ws.essayMatches.length).toBeGreaterThan(0);
    expect(ws.tasks.every((t) => t.priorityExplanation)).toBe(true);
  });
});

describe("workspace edits", () => {
  it("removing a college removes what belongs to it, but keeps shared recommenders", () => {
    const ws = buildDemoWorkspace();
    const [first, second] = ws.colleges;
    ws.recommendations.push({ id: "shared", recommenderName: null, recommenderType: "Counselor", status: "Requested", collegeIds: [first.id, second.id], requestedAt: null });
    deleteCollegeCascade(ws, first.id);
    expect(ws.colleges.some((c) => c.id === first.id)).toBe(false);
    expect(ws.requirements.some((r) => r.collegeId === first.id)).toBe(false);
    expect(ws.tasks.some((t) => t.collegeId === first.id)).toBe(false);
    expect(ws.recommendations.find((r) => r.id === "shared")?.collegeIds).toEqual([second.id]);
  });

  it("re-planning refreshes wording but keeps a task's progress", () => {
    const ws = buildDemoWorkspace();
    const task = ws.tasks.find((t) => t.sourceRequirementId)!;
    task.status = "InProgress";
    const req = ws.requirements.find((r) => r.id === task.sourceRequirementId)!;
    upsertTasks(ws, task.collegeId!, [
      { title: "New title", description: "New.", estimatedMinutes: 30, category: req.type, deadline: null, required: true, sourceRequirementId: req.id },
    ]);
    const after = ws.tasks.find((t) => t.id === task.id)!;
    expect(after.title).toBe("New title");
    expect(after.status).toBe("InProgress");
  });

  it("keeps the student's conflict choices and auto-resolves ones that went away", () => {
    const ws = buildDemoWorkspace();
    const existing = ws.conflicts[0];
    existing.status = "acknowledged";
    mergeConflicts(ws, [{ ...existing, description: "Updated." }]);
    expect(ws.conflicts[0]).toMatchObject({ status: "acknowledged", description: "Updated." });
    mergeConflicts(ws, []);
    expect(ws.conflicts[0].status).toBe("acknowledged");
    ws.conflicts[0].status = "open";
    mergeConflicts(ws, []);
    expect(ws.conflicts[0].status).toBe("resolved");
  });

  it("ranks open tasks first, highest score first", () => {
    const ranked = recomputePriorities(buildDemoWorkspace(), 5);
    expect(ranked).toHaveLength(5);
    expect(ranked.map((t) => t.priorityScore)).toEqual([...ranked.map((t) => t.priorityScore)].sort((a, b) => b - a));
  });
});
