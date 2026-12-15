"""Unit tests for app/tools/calendar_export.py — pure functions, no
Firestore, no model calls."""

from datetime import UTC, date, datetime

from app.schemas import College, CollegeDeadlines, Task, TaskStatus
from app.tools.calendar_export import (
    DEFAULT_REMINDER_DAYS,
    build_ics,
    collect_events,
    parse_reminder_days,
)

TODAY = date(2026, 10, 1)
NOW = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)


def _utc(y: int, m: int, d: int) -> datetime:
    return datetime(y, m, d, tzinfo=UTC)


def _college(**deadlines: datetime) -> College:
    return College(id="mit", name="MIT", deadlines=CollegeDeadlines(**deadlines))


def test_parse_reminder_days_defaults_and_none():
    assert parse_reminder_days(None) == DEFAULT_REMINDER_DAYS
    assert parse_reminder_days("") == DEFAULT_REMINDER_DAYS
    assert parse_reminder_days("none") == ()


def test_parse_reminder_days_sorts_dedupes_and_drops_bad_values():
    assert parse_reminder_days("1, 7,7,x,-3,999,0") == (7, 1, 0)


def test_one_event_per_known_deadline_soonest_first():
    college = _college(
        ea=_utc(2026, 11, 1), rd=_utc(2027, 1, 5), financial_aid=_utc(2026, 11, 15)
    )
    events = collect_events([college], today=TODAY)
    assert [e.summary for e in events] == [
        "MIT: Early Action deadline",
        "MIT: Financial Aid deadline",
        "MIT: Regular Decision deadline",
    ]
    assert [e.day for e in events] == [
        date(2026, 11, 1),
        date(2026, 11, 15),
        date(2027, 1, 5),
    ]


def test_past_deadlines_are_skipped():
    college = _college(ea=_utc(2026, 9, 1), rd=_utc(2027, 1, 5))
    events = collect_events([college], today=TODAY)
    assert [e.category for e in events] == ["Regular Decision"]


def test_tasks_need_their_own_deadline_and_must_not_be_done():
    college = _college(rd=_utc(2027, 1, 5))
    tasks = [
        Task(
            id="t1",
            title="Ask Ms. Lee for a letter",
            college_id="mit",
            deadline=_utc(2026, 10, 20),
        ),
        Task(
            id="t2", title="Draft why-MIT essay", college_id="mit"
        ),  # no deadline of its own
        Task(
            id="t3",
            title="Send scores",
            college_id="mit",
            deadline=_utc(2026, 10, 10),
            status=TaskStatus.DONE,
        ),
    ]
    events = collect_events([college], tasks, today=TODAY)
    assert [e.summary for e in events] == [
        "MIT: Ask Ms. Lee for a letter",
        "MIT: Regular Decision deadline",
    ]
    assert (
        collect_events([college], tasks, include_tasks=False, today=TODAY)[0].category
        == "Regular Decision"
    )


def test_ics_has_all_day_events_stable_uids_and_reminders():
    events = collect_events([_college(ea=_utc(2026, 11, 1))], today=TODAY)
    ics = build_ics(events, (7, 1), now=NOW)
    assert ics.startswith("BEGIN:VCALENDAR\r\n")
    assert ics.endswith("END:VCALENDAR\r\n")
    assert "\n" not in ics.replace("\r\n", "")
    assert "UID:mit-ea@collegentic.app" in ics
    assert "DTSTART;VALUE=DATE:20261101" in ics
    assert "DTEND;VALUE=DATE:20261102" in ics
    assert "DTSTAMP:20261001T120000Z" in ics
    assert ics.count("BEGIN:VALARM") == 2
    assert "TRIGGER:-P7D" in ics and "TRIGGER:-P1D" in ics


def test_ics_without_reminders_has_no_alarms():
    events = collect_events([_college(ea=_utc(2026, 11, 1))], today=TODAY)
    assert "VALARM" not in build_ics(events, (), now=NOW)


def test_text_is_escaped_and_long_lines_are_folded():
    college = College(
        id="w",
        name="Washington University in St. Louis, Olin; Arts & Sciences " + "x" * 80,
        deadlines=CollegeDeadlines(rd=_utc(2027, 1, 2)),
    )
    ics = build_ics(collect_events([college], today=TODAY), (), now=NOW)
    assert "St. Louis\\, Olin\\; Arts" in ics
    for line in ics.split("\r\n"):
        assert len(line.encode("utf-8")) <= 75
    # Unfolding (drop CRLF + one space) restores the full summary line.
    unfolded = ics.replace("\r\n ", "")
    assert (
        "SUMMARY:Washington University in St. Louis\\, Olin\\; Arts & Sciences "
        + "x" * 80
        in unfolded
    )


def test_empty_calendar_is_still_valid():
    ics = build_ics([], now=NOW)
    assert "BEGIN:VEVENT" not in ics
    assert ics.startswith("BEGIN:VCALENDAR") and "END:VCALENDAR" in ics
