"""GET /calendar.ics with Firestore stubbed out."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import api
from app.schemas import College, CollegeDeadlines, Task


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    soon = datetime.now(UTC).replace(
        hour=0, minute=0, second=0, microsecond=0
    ) + timedelta(days=30)
    colleges = [
        College(id="rice", name="Rice University", deadlines=CollegeDeadlines(rd=soon))
    ]
    tasks = [
        Task(
            id="t1",
            title="Send scores",
            college_id="rice",
            deadline=soon - timedelta(days=5),
        )
    ]
    monkeypatch.setattr(api.ft, "get_tracked_colleges", lambda user_id: colleges)
    monkeypatch.setattr(api.ft, "get_tasks", lambda user_id, college_id=None: tasks)
    app = FastAPI()
    app.include_router(api.router)
    return TestClient(app)


def test_calendar_requires_user_id(client: TestClient) -> None:
    assert client.get("/calendar.ics").status_code == 400


def test_calendar_returns_ics_download(client: TestClient) -> None:
    res = client.get("/calendar.ics", headers={"X-User-Id": "u1"})
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/calendar")
    assert "collegentic-deadlines.ics" in res.headers["content-disposition"]
    assert res.text.count("BEGIN:VEVENT") == 2
    assert res.text.count("BEGIN:VALARM") == 4


def test_calendar_options(client: TestClient) -> None:
    res = client.get(
        "/calendar.ics?reminders=none&include_tasks=false", headers={"X-User-Id": "u1"}
    )
    assert res.text.count("BEGIN:VEVENT") == 1
    assert "VALARM" not in res.text
