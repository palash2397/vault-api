# test_api.py
from fastapi.testclient import TestClient
from main import app
from auth.auth import get_current_user
from notes.notes_service import get_notes_service
from ai.ai_service import get_ai_service
from ai.ai_schema import NoteSummary

client = TestClient(app)


# Tiny fake services (so tests never touch MySQL or OpenAI!)
class FakeNotesService:
    async def create(self, title: str, content: str, user_id: int):
        return {"id": 1, "title": title, "content": content, "user_id": user_id}


class FakeAIService:
    async def summarize(self, text: str) -> NoteSummary:
        return NoteSummary(
            summary="Fake summary for testing.",
            tags=["test", "mock"],
            is_urgent=False,
        )


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_create_note_requires_auth():
    app.dependency_overrides.clear()
    res = client.post("/notes/", json={"title": "Test Note", "content": "Hello"})
    assert res.status_code in (401, 403)


def test_create_note_validation_error():
    app.dependency_overrides[get_current_user] = lambda: {"user_id": 1, "role": "user"}
    app.dependency_overrides[get_notes_service] = lambda: FakeNotesService()

    # title must be at least 3 characters
    res = client.post("/notes/", json={"title": "hi", "content": "Hello"})
    assert res.status_code == 422

    app.dependency_overrides.clear()


def test_create_note_success():
    app.dependency_overrides[get_current_user] = lambda: {"user_id": 1, "role": "user"}
    app.dependency_overrides[get_notes_service] = lambda: FakeNotesService()

    res = client.post("/notes/", json={"title": "My Note", "content": "Works!"})
    assert res.status_code == 201
    assert res.json()["title"] == "My Note"
    assert res.json()["user_id"] == 1

    app.dependency_overrides.clear()


def test_ai_summarize_mocked():
    app.dependency_overrides[get_current_user] = lambda: {"user_id": 1, "role": "user"}
    app.dependency_overrides[get_ai_service] = lambda: FakeAIService()

    res = client.post(
        "/ai/summarize",
        json={"text": "This is a long enough test note for summarization."},
    )
    assert res.status_code == 200
    assert res.json()["tags"] == ["test", "mock"]
    assert res.json()["is_urgent"] is False

    app.dependency_overrides.clear()