"""Offline, deterministic tests for the Flask application."""
import os
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import app as support_app


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "test-model")
    support_app.app.config.update(TESTING=True)
    return support_app.app.test_client()


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Customer Support" in response.data
    assert b"New Chat" in response.data


def test_valid_chat_sends_context_and_returns_reply(client, monkeypatch):
    fake_client = MagicMock()
    fake_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="I can help with that."))]
    )
    monkeypatch.setattr(support_app, "Groq", MagicMock(return_value=fake_client))

    messages = [
        {"role": "user", "content": "My order is late."},
        {"role": "assistant", "content": "I’m sorry to hear that."},
        {"role": "user", "content": "Can you explain the next step?"},
    ]
    response = client.post("/chat", json={"messages": messages})

    assert response.status_code == 200
    assert response.get_json() == {"response": "I can help with that."}
    sent = fake_client.chat.completions.create.call_args.kwargs["messages"]
    assert sent[0]["role"] == "system"
    assert sent[1:] == messages
    assert fake_client.chat.completions.create.call_args.kwargs["model"] == "test-model"


@pytest.mark.parametrize("payload", [
    {},
    {"messages": []},
    {"messages": "not-a-list"},
    {"messages": [{"role": "system", "content": "bad role"}]},
    {"messages": [{"role": "user", "content": "   "}]},
    {"messages": [{"role": "user", "content": "hello"}, {"role": "assistant", "content": "done"}]},
    {"messages": [{"role": "user", "content": "x"}] * 21},
    {"messages": [None]},
])
def test_invalid_messages_return_400(client, payload):
    response = client.post("/chat", json=payload)
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_non_json_request_returns_400(client):
    response = client.post("/chat", data="not json", content_type="text/plain")
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_missing_api_key_returns_clear_error(client, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    response = client.post("/chat", json={"messages": [{"role": "user", "content": "Hello"}]})
    assert response.status_code == 503
    assert "not configured" in response.get_json()["error"]


def test_groq_exception_returns_safe_502(client, monkeypatch):
    fake_client = MagicMock()
    fake_client.chat.completions.create.side_effect = RuntimeError("private provider detail")
    monkeypatch.setattr(support_app, "Groq", MagicMock(return_value=fake_client))

    response = client.post("/chat", json={"messages": [{"role": "user", "content": "Hello"}]})
    assert response.status_code == 502
    assert response.get_json()["error"] == (
        "The AI service is temporarily unavailable. Please try again shortly."
    )
    assert "private provider detail" not in response.get_data(as_text=True)
