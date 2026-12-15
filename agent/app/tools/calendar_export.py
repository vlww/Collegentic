"""Deadline calendar export: turns a student's tracked colleges (and any
tasks that carry their own due date) into an iCalendar (.ics) file they can
import into Google Calendar, Apple Calendar or Outlook.

Pure functions, no Firestore and no model calls, so the whole thing is
deterministic and unit-tested (tests/unit/test_calendar_export.py).

Why this exists: Collegentic already knows every deadline, but a student
only sees them when they open the app. Putting them in the calendar they
already check — with reminders a week and a day ahead by default — means a
deadline can't sneak up on them just because they didn't log in that week.

Format notes (RFC 5545):
- Deadlines are stored as UTC midnight, i.e. a calendar date rather than a
  moment in time (see frontend/src/lib/format.ts), so every event is an
  ALL-DAY event (DTSTART;VALUE=DATE) on that date. Converting to the
  viewer's local time would shift it to the previous day west of UTC.
- UIDs are stable per college + deadline type (or per task), so importing
  an updated file again replaces events instead of duplicating them in
  calendar apps that honor UID.
- Lines are CRLF-terminated and folded at 75 octets, and text values are
  escaped, as the spec requires.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from app.schemas import College, Task, TaskStatus

PRODID = "-//Collegentic//Deadline Calendar//EN"
UID_DOMAIN = "collegentic.app"
DEFAULT_REMINDER_DAYS: tuple[int, ...] = (7, 1)
MAX_REMINDER_DAYS = 60

# (field on CollegeDeadlines, human label) in the order they're shown.
DEADLINE_KINDS: tuple[tuple[str, str, str], ...] = (
    ("ed", "Early Decision", "ed"),
    ("ea", "Early Action", "ea"),
    ("rd", "Regular Decision", "rd"),
    ("financial_aid", "Financial Aid", "financial-aid"),
)


@dataclass(frozen=True)
class CalendarEvent:
    uid: str
    day: date
    summary: str
    description: str
    category: str


def parse_reminder_days(raw: str | None) -> tuple[int, ...]:
    """Parses a comma-separated list like "7,1" into sorted, de-duplicated
    whole days. Blank or missing means the defaults; "none" means no
    reminders at all. Anything outside 0..MAX_REMINDER_DAYS is dropped
    rather than raising, so a bad query string still yields a usable file."""
    if raw is None or not raw.strip():
        return DEFAULT_REMINDER_DAYS
    if raw.strip().lower() == "none":
        return ()
    days: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if not part.isdigit():
            continue
        value = int(part)
        if 0 <= value <= MAX_REMINDER_DAYS:
            days.add(value)
    return tuple(sorted(days, reverse=True))


def collect_events(
    colleges: Sequence[College],
    tasks: Iterable[Task] = (),
    *,
    include_tasks: bool = True,
    today: date | None = None,
) -> list[CalendarEvent]:
    """Every upcoming deadline as an all-day event, soonest first.

    - One event per known college deadline (ED/EA/RD/financial aid).
    - Optionally, one event per task that has its OWN deadline and isn't
      done yet. Tasks without one are skipped: their effective deadline is
      just the college's, which already has an event.
    - Deadlines before `today` are left out; a past deadline in a calendar
      is noise, not a reminder.
    """
    today = today or datetime.now(UTC).date()
    names = {college.id: college.name for college in colleges}
    events: list[CalendarEvent] = []

    for college in colleges:
        for field, label, slug in DEADLINE_KINDS:
            when = getattr(college.deadlines, field)
            if when is None:
                continue
            day = when.date()
            if day < today:
                continue
            events.append(
                CalendarEvent(
                    uid=f"{college.id}-{slug}@{UID_DOMAIN}",
                    day=day,
                    summary=f"{college.name}: {label} deadline",
                    description=(
                        f"{label} deadline for {college.name}, tracked in Collegentic. "
                        "Confirm the date on the college's official admissions page."
                    ),
                    category=label,
                )
            )

    if include_tasks:
        for task in tasks:
            if task.deadline is None or task.status == TaskStatus.DONE:
                continue
            day = task.deadline.date()
            if day < today:
                continue
            college_name = names.get(task.college_id or "")
            summary = f"{college_name}: {task.title}" if college_name else task.title
            events.append(
                CalendarEvent(
                    uid=f"task-{task.id}@{UID_DOMAIN}",
                    day=day,
                    summary=summary,
                    description=task.description or "Task tracked in Collegentic.",
                    category="Task",
                )
            )

    events.sort(key=lambda e: (e.day, e.summary))
    return events


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _fold(line: str) -> list[str]:
    """Splits a content line into 75-octet pieces; continuation lines start
    with a single space (RFC 5545 §3.1). Never splits a UTF-8 character."""
    pieces: list[str] = []
    current, size = "", 0
    limit = 75
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > limit:
            pieces.append(current)
            current, size = " ", 1
        current += char
        size += width
    pieces.append(current)
    return pieces


def build_ics(
    events: Sequence[CalendarEvent],
    reminder_days: Sequence[int] = DEFAULT_REMINDER_DAYS,
    *,
    now: datetime | None = None,
    calendar_name: str = "College deadlines",
) -> str:
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{PRODID}",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape(calendar_name)}",
    ]
    for event in events:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{event.uid}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{event.day.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(event.day + timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{_escape(event.summary)}",
            f"DESCRIPTION:{_escape(event.description)}",
            f"CATEGORIES:{_escape(event.category)}",
            "TRANSP:TRANSPARENT",
        ]
        for days in reminder_days:
            when = (
                "on the day"
                if days == 0
                else f"in {days} day{'s' if days != 1 else ''}"
            )
            # All-day events start at local midnight, so a same-day "PT0S"
            # alarm would fire at 00:00; PT9H moves it to 9:00 that morning.
            trigger = "PT9H" if days == 0 else f"-P{days}D"
            lines += [
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"TRIGGER:{trigger}",
                f"DESCRIPTION:{_escape(f'{event.summary} is due {when}')}",
                "END:VALARM",
            ]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")

    folded: list[str] = []
    for line in lines:
        folded.extend(_fold(line))
    return "\r\n".join(folded) + "\r\n"
