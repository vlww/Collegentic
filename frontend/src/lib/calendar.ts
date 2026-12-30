/**
 * Deadline calendar export: every upcoming deadline as an iCalendar (.ics)
 * file for Google Calendar, Apple Calendar or Outlook, with reminders.
 *
 * - Deadlines are calendar dates, so every event is an all-day event.
 * - UIDs are stable per college + deadline type (or per task), so
 *   importing an updated file replaces events instead of duplicating them.
 * - Lines are CRLF-terminated, folded at 75 octets and escaped (RFC 5545).
 */
import type { College, Task } from "./types";

const PRODID = "-//Collegentic//Deadline Calendar//EN";
const UID_DOMAIN = "collegentic.app";
export const DEFAULT_REMINDER_DAYS = [7, 1];
const MAX_REMINDER_DAYS = 60;

const KINDS: [keyof College["deadlines"], string, string][] = [
  ["ed", "Early Decision", "ed"],
  ["ea", "Early Action", "ea"],
  ["rd", "Regular Decision", "rd"],
  ["financialAid", "Financial Aid", "financial-aid"],
];

export interface CalendarEvent {
  uid: string;
  day: string; // YYYY-MM-DD
  summary: string;
  description: string;
  category: string;
}

/** "7,1" -> [7, 1]; blank -> defaults; "none" -> no reminders. Bad values
 * are dropped rather than failing. */
export function parseReminderDays(raw: string | null | undefined): number[] {
  if (raw == null || !raw.trim()) return [...DEFAULT_REMINDER_DAYS];
  if (raw.trim().toLowerCase() === "none") return [];
  const days = new Set<number>();
  for (const part of raw.split(",")) {
    const p = part.trim();
    if (!/^\d+$/.test(p)) continue;
    const v = Number(p);
    if (v >= 0 && v <= MAX_REMINDER_DAYS) days.add(v);
  }
  return [...days].sort((a, b) => b - a);
}

const dayOf = (iso: string) => iso.slice(0, 10);

export function collectEvents(
  colleges: College[],
  tasks: Task[] = [],
  { includeTasks = true, today = new Date().toISOString().slice(0, 10) } = {}
): CalendarEvent[] {
  const names = new Map(colleges.map((c) => [c.id, c.name]));
  const events: CalendarEvent[] = [];
  for (const college of colleges) {
    for (const [field, label, slug] of KINDS) {
      const when = college.deadlines[field];
      if (!when || dayOf(when) < today) continue;
      events.push({
        uid: `${college.id}-${slug}@${UID_DOMAIN}`,
        day: dayOf(when),
        summary: `${college.name}: ${label} deadline`,
        description: `${label} deadline for ${college.name}, tracked in Collegentic. Confirm the date on the college's official admissions page.`,
        category: label,
      });
    }
  }
  if (includeTasks) {
    for (const task of tasks) {
      if (!task.deadline || task.status === "Done" || dayOf(task.deadline) < today) continue;
      const collegeName = names.get(task.collegeId ?? "");
      events.push({
        uid: `task-${task.id}@${UID_DOMAIN}`,
        day: dayOf(task.deadline),
        summary: collegeName ? `${collegeName}: ${task.title}` : task.title,
        description: task.description || "Task tracked in Collegentic.",
        category: "Task",
      });
    }
  }
  return events.sort((a, b) => a.day.localeCompare(b.day) || a.summary.localeCompare(b.summary));
}

function escape(text: string): string {
  return text
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\r\n|\n/g, "\\n");
}

const encoder = new TextEncoder();

function fold(line: string): string[] {
  const pieces: string[] = [];
  let current = "";
  let size = 0;
  for (const char of line) {
    const width = encoder.encode(char).length;
    if (size + width > 75) {
      pieces.push(current);
      current = " ";
      size = 1;
    }
    current += char;
    size += width;
  }
  pieces.push(current);
  return pieces;
}

function nextDay(day: string): string {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + 1);
  return d.toISOString().slice(0, 10);
}

export function buildIcs(
  events: CalendarEvent[],
  reminderDays: number[] = DEFAULT_REMINDER_DAYS,
  { now = new Date(), calendarName = "College deadlines" } = {}
): string {
  const stamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    `PRODID:${PRODID}`,
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
    `X-WR-CALNAME:${escape(calendarName)}`,
  ];
  for (const e of events) {
    lines.push(
      "BEGIN:VEVENT",
      `UID:${e.uid}`,
      `DTSTAMP:${stamp}`,
      `DTSTART;VALUE=DATE:${e.day.replace(/-/g, "")}`,
      `DTEND;VALUE=DATE:${nextDay(e.day).replace(/-/g, "")}`,
      `SUMMARY:${escape(e.summary)}`,
      `DESCRIPTION:${escape(e.description)}`,
      `CATEGORIES:${escape(e.category)}`,
      "TRANSP:TRANSPARENT"
    );
    for (const days of reminderDays) {
      const when = days === 0 ? "on the day" : `in ${days} day${days !== 1 ? "s" : ""}`;
      // All-day events start at midnight; PT9H makes a same-day alarm fire at 9 am.
      const trigger = days === 0 ? "PT9H" : `-P${days}D`;
      lines.push(
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        `TRIGGER:${trigger}`,
        `DESCRIPTION:${escape(`${e.summary} is due ${when}`)}`,
        "END:VALARM"
      );
    }
    lines.push("END:VEVENT");
  }
  lines.push("END:VCALENDAR");
  return lines.flatMap(fold).join("\r\n") + "\r\n";
}
