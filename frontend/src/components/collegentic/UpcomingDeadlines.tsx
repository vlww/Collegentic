import { useState } from "react";
import { CalendarDays, Download } from "lucide-react";
import { SectionCard } from "@/components/collegentic/SectionCard";
import { CollegeAvatar } from "@/components/collegentic/CollegeAvatar";
import { Button } from "@/components/ui/button";
import { downloadCalendar } from "@/lib/api";
import { daysUntil, formatDate } from "@/lib/format";
import type { College, CollegeDeadlines } from "@/lib/types";

const KIND_LABEL: Record<keyof CollegeDeadlines, string> = {
  ed: "Early Decision",
  ea: "Early Action",
  rd: "Regular Decision",
  financialAid: "Financial Aid",
};

const REMINDER_OPTIONS = [
  { value: "7,1", label: "1 week + 1 day before" },
  { value: "14,7,1", label: "2 weeks, 1 week + 1 day before" },
  { value: "3", label: "3 days before" },
  { value: "none", label: "No reminders" },
];

/** How many upcoming deadlines show before the rest collapse. */
const VISIBLE = 4;

interface UpcomingDeadline {
  college: College;
  kind: keyof CollegeDeadlines;
  iso: string;
  days: number;
}

function upcomingDeadlines(colleges: College[]): UpcomingDeadline[] {
  const items: UpcomingDeadline[] = [];
  for (const college of colleges) {
    for (const kind of Object.keys(KIND_LABEL) as (keyof CollegeDeadlines)[]) {
      const iso = college.deadlines[kind];
      if (!iso) continue;
      const days = daysUntil(iso);
      if (days >= 0) items.push({ college, kind, iso, days });
    }
  }
  return items.sort((a, b) => a.days - b.days);
}

function countdown(days: number): string {
  if (days === 0) return "Today";
  if (days === 1) return "Tomorrow";
  return `${days} days`;
}

/**
 * Dashboard panel: every upcoming deadline across tracked colleges,
 * soonest first, with a plain countdown, plus a one-click export of the
 * whole list to the student's own calendar app (.ics, with reminders).
 * Deadlines within a week are highlighted so they stand out at a glance.
 */
export function UpcomingDeadlines({ colleges }: { colleges: College[] }) {
  const [reminders, setReminders] = useState(REMINDER_OPTIONS[0].value);
  const [state, setState] = useState<"idle" | "saving" | "done" | "error">("idle");

  const items = upcomingDeadlines(colleges);
  const [first, rest] = [items.slice(0, VISIBLE), items.slice(VISIBLE)];

  async function handleExport() {
    setState("saving");
    try {
      await downloadCalendar(reminders);
      setState("done");
    } catch {
      setState("error");
    }
  }

  function renderRow(item: UpcomingDeadline) {
    const soon = item.days <= 7;
    return (
      <div
        key={`${item.college.id}-${item.kind}`}
        className="flex items-center gap-3 px-4 py-2.5"
      >
        <CollegeAvatar college={item.college} />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-foreground truncate">{item.college.name}</p>
          <p className="text-xs text-muted-foreground">
            {KIND_LABEL[item.kind]} · {formatDate(item.iso)}
          </p>
        </div>
        <span
          className={
            soon
              ? "shrink-0 rounded-md bg-orange/15 px-2 py-0.5 text-xs font-semibold text-orange"
              : "shrink-0 text-xs font-medium text-muted-foreground"
          }
        >
          {countdown(item.days)}
        </span>
      </div>
    );
  }

  return (
    <SectionCard
      title="Upcoming Deadlines"
      icon={CalendarDays}
      contentClassName={items.length > 0 ? "" : "p-4"}
    >
      {items.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          No upcoming deadlines yet. They appear here once research finds them.
        </p>
      ) : (
        <>
          <div className="divide-y divide-border">
            {first.map(renderRow)}
            {rest.length > 0 && (
              <details className="group">
                <summary className="cursor-pointer select-none px-4 py-2 text-xs font-medium text-muted-foreground hover:text-foreground">
                  Show {rest.length} more deadline{rest.length > 1 ? "s" : ""}
                </summary>
                <div className="divide-y divide-border border-t border-border">
                  {rest.map(renderRow)}
                </div>
              </details>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2 border-t border-border px-4 py-3">
            <label htmlFor="deadline-reminders" className="text-xs text-muted-foreground">
              Reminders
            </label>
            <select
              id="deadline-reminders"
              value={reminders}
              onChange={(e) => {
                setReminders(e.target.value);
                setState("idle");
              }}
              className="h-8 rounded-md border border-input bg-background px-2 text-xs"
            >
              {REMINDER_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <Button
              size="sm"
              variant="outline"
              onClick={handleExport}
              disabled={state === "saving"}
              className="ml-auto"
            >
              <Download className="h-3.5 w-3.5" />
              {state === "saving" ? "Preparing…" : "Add to calendar"}
            </Button>
            <p className="w-full text-xs text-muted-foreground" role="status" aria-live="polite">
              {state === "done" &&
                "Downloaded. Open the file to add these deadlines to Google, Apple or Outlook Calendar."}
              {state === "error" && "Couldn't create the calendar file. Please try again."}
            </p>
          </div>
        </>
      )}
    </SectionCard>
  );
}
