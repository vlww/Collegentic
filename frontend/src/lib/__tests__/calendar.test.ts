import { describe, expect, it } from "vitest";
import { buildIcs, collectEvents, parseReminderDays } from "../calendar";
import type { College, Task } from "../types";

const college = (id: string, name: string, deadlines: Partial<College["deadlines"]>): College =>
  ({ id, name, deadlines: { ea: null, ed: null, rd: null, financialAid: null, ...deadlines } }) as College;

describe("calendar export", () => {
  it("parses reminder days", () => {
    expect(parseReminderDays(undefined)).toEqual([7, 1]);
    expect(parseReminderDays("none")).toEqual([]);
    expect(parseReminderDays("1, 14,x,99,1,0")).toEqual([14, 1, 0]);
  });

  it("makes one event per upcoming deadline, soonest first, skipping past ones", () => {
    const events = collectEvents(
      [college("a", "Rice", { ed: "2026-11-01T00:00:00Z", rd: "2027-01-04T00:00:00Z" }), college("b", "MIT", { ea: "2027-01-02T00:00:00Z" })],
      [],
      { today: "2026-12-30" }
    );
    expect(events.map((e) => e.summary)).toEqual(["MIT: Early Action deadline", "Rice: Regular Decision deadline"]);
  });

  it("only includes tasks with their own deadline that aren't done", () => {
    const tasks = [
      { id: "t1", title: "Essay", collegeId: "a", deadline: "2027-01-02T00:00:00Z", status: "NotStarted", description: null },
      { id: "t2", title: "Done", collegeId: "a", deadline: "2027-01-02T00:00:00Z", status: "Done", description: null },
      { id: "t3", title: "No date", collegeId: "a", deadline: null, status: "NotStarted", description: null },
    ] as Task[];
    const events = collectEvents([college("a", "Rice", {})], tasks, { today: "2026-12-30" });
    expect(events.map((e) => e.uid)).toEqual(["task-t1@collegentic.app"]);
  });

  it("writes valid all-day events with alarms, escaping and folding", () => {
    const events = collectEvents([college("a", "A, B; C", { rd: "2027-01-04T00:00:00Z" })], [], { today: "2026-12-30" });
    const ics = buildIcs(events, [7, 0], { now: new Date("2026-12-30T00:00:00Z") });
    expect(ics).toContain("DTSTART;VALUE=DATE:20270104");
    expect(ics).toContain("DTEND;VALUE=DATE:20270105");
    expect(ics).toContain("SUMMARY:A\\, B\\; C: Regular Decision deadline");
    expect(ics).toContain("TRIGGER:-P7D");
    expect(ics).toContain("TRIGGER:PT9H");
    expect(ics.split("\r\n").every((line) => new TextEncoder().encode(line).length <= 75)).toBe(true);
    expect(buildIcs([], [])).toContain("END:VCALENDAR");
  });
});
