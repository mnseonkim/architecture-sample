import pytest
from fastapi.testclient import TestClient

from lore.main import app, conversations

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_conversations() -> None:
    conversations.clear()


def test_health_returns_ok() -> None:
    """The health check answers 200 with a fixed body."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_conversation_returns_201_with_empty_messages() -> None:
    """A new conversation has a generated id and no messages yet."""
    response = client.post("/conversations")

    assert response.status_code == 201
    created = response.json()
    assert created["messages"] == []
    assert isinstance(created["id"], str)
    assert len(created["id"]) == 32


def test_get_conversation_returns_the_created_conversation() -> None:
    """Fetching by id returns exactly what creation returned."""
    created = client.post("/conversations").json()

    response = client.get(f"/conversations/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_conversation_returns_404() -> None:
    """An unknown id is reported as a missing conversation, not a missing route."""
    response = client.get("/conversations/nope")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "conversation_not_found"


def test_send_message_to_unknown_conversation_returns_404() -> None:
    """Sending to an unknown id fails without creating that conversation."""
    response = client.post("/conversations/nope/messages", json={"content": "hi"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "conversation_not_found"
    assert client.get("/conversations/nope").status_code == 404


def test_send_message_stores_user_message_and_reply_in_order() -> None:
    """Each send adds the user message and then the reply, which sees the whole history."""
    conversation_id = client.post("/conversations").json()["id"]
    path = f"/conversations/{conversation_id}/messages"

    first = client.post(path, json={"content": "hi"})
    second = client.post(path, json={"content": "again"})

    assert first.status_code == 201
    assert first.json() == {"content": "Echo: hi (1 messages)", "role": "assistant"}
    assert second.status_code == 201
    assert second.json() == {"content": "Echo: again (3 messages)", "role": "assistant"}
    stored = client.get(f"/conversations/{conversation_id}").json()["messages"]
    assert stored == [
        {"content": "hi", "role": "user"},
        {"content": "Echo: hi (1 messages)", "role": "assistant"},
        {"content": "again", "role": "user"},
        {"content": "Echo: again (3 messages)", "role": "assistant"},
    ]
