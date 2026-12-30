import { describe, expect, it } from "vitest";
import {
  computePriorityScore,
  computeReadinessScore,
  RECOMMENDATION_LEAD_TIME_DAYS,
  resolveEffectiveDeadline,
} from "../scoring";
import type { Recommendation } from "../types";

const NOW = new Date("2026-12-30T12:00:00Z");
const inDays = (d: number) => new Date(NOW.getTime() + d * 86_400_000).toISOString();
const base = { estimatedMinutes: 60, required: true, status: "NotStarted", hasDependencies: false, now: NOW };

describe("priority", () => {
  it("uses the task's own deadline, else the college's earliest", () => {
    const deadlines = { ea: inDays(40), ed: inDays(20), rd: inDays(90), financialAid: null };
    expect(resolveEffectiveDeadline(inDays(5), deadlines)).toBe(inDays(5));
    expect(resolveEffectiveDeadline(null, deadlines, NOW)).toBe(inDays(20));
    expect(resolveEffectiveDeadline(null, null)).toBeNull();
  });

  it("skips deadlines that have already passed", () => {
    const deadlines = { ea: inDays(-30), ed: null, rd: inDays(10), financialAid: null };
    expect(resolveEffectiveDeadline(null, deadlines, NOW)).toBe(inDays(10));
    const allPast = { ea: inDays(-30), ed: null, rd: inDays(-2), financialAid: null };
    expect(resolveEffectiveDeadline(null, allPast, NOW)).toBe(inDays(-2));
  });

  it("gives no urgency without a deadline and full urgency when overdue", () => {
    expect(computePriorityScore({ ...base, deadline: null }).deadlineUrgency).toBe(0);
    expect(computePriorityScore({ ...base, deadline: inDays(-3) }).deadlineUrgency).toBe(100);
  });

  it("ranks a close deadline above a far one even when nearly done", () => {
    const close = computePriorityScore({ ...base, deadline: inDays(3), status: "InProgress" });
    const far = computePriorityScore({ ...base, deadline: inDays(110) });
    expect(close.score).toBeGreaterThan(far.score);
  });

  it("treats recommendation tasks as more urgent (lead time)", () => {
    const rec = computePriorityScore({ ...base, deadline: inDays(60), category: "recommendation" });
    const essay = computePriorityScore({ ...base, deadline: inDays(60), category: "essay" });
    expect(rec.score).toBeGreaterThan(essay.score);
    expect(rec.explanationFacts).toContain(`~${RECOMMENDATION_LEAD_TIME_DAYS} days lead time`);
  });

  it("scores optional below required and stays within 0-100", () => {
    const req = computePriorityScore({ ...base, deadline: inDays(30) });
    const opt = computePriorityScore({ ...base, deadline: inDays(30), required: false });
    expect(opt.score).toBeLessThan(req.score);
    const max = computePriorityScore({ ...base, deadline: inDays(-1), estimatedMinutes: 9999, status: "Blocked" });
    expect(max.score).toBeLessThanOrEqual(100);
  });
});

const essay = (completionPercentage: number, extra = {}) => ({
  type: "essay",
  required: true,
  completionPercentage,
  needsVerification: false,
  ...extra,
});
const rec = (status: Recommendation["status"]): Recommendation => ({
  id: status,
  recommenderName: null,
  recommenderType: "TeacherSTEM",
  status,
  collegeIds: ["c"],
  requestedAt: null,
});
const far = { ea: null, ed: null, rd: inDays(200), financialAid: null };

describe("readiness", () => {
  it("is full when nothing is owed", () => {
    expect(computeReadinessScore([], far, [], true, NOW).score).toBe(100);
  });

  it("zeroes testing when scores aren't submitted", () => {
    expect(computeReadinessScore([], far, [], false, NOW).testing).toBe(0);
  });

  it("weights required essays 3x and caps unverified ones at 60%", () => {
    const mixed = computeReadinessScore([essay(100), essay(0, { required: false })], far, [], true, NOW);
    expect(mixed.essays).toBe(75);
    const unverified = computeReadinessScore([essay(100, { needsVerification: true })], far, [], true, NOW);
    expect(unverified.essays).toBe(60);
  });

  it("counts letters needed, not just recommenders' status", () => {
    const needsTwo = [{ type: "recommendation", required: true, completionPercentage: 0, needsVerification: false, recommendationCount: 2 }];
    expect(computeReadinessScore(needsTwo, far, [rec("Submitted")], true, NOW).recommendations).toBe(50);
    const unset = [{ type: "recommendation", required: true, completionPercentage: 0, needsVerification: false }];
    expect(computeReadinessScore(unset, far, [rec("Requested")], true, NOW).recommendations).toBe(50);
  });

  it("loses points as the deadline approaches", () => {
    const soon = { ...far, rd: inDays(10) };
    expect(computeReadinessScore([], soon, [], true, NOW).score).toBeLessThan(
      computeReadinessScore([], far, [], true, NOW).score
    );
  });
});
