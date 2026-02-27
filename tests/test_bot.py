"""
Tests for the WhatsApp Study Bot.
Run with: pytest tests/ -v
"""

import pytest
import sqlite3
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Use a temporary database for all tests."""
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("DATABASE_PATH", db_path)
    monkeypatch.setenv("CHROMA_DB_PATH", str(tmp_path / "chroma"))
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("WHATSAPP_TOKEN", "fake-token")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "123456")
    monkeypatch.setenv("WHATSAPP_VERIFY_TOKEN", "test_verify")


# ── Database Tests ────────────────────────────────────────────────────────────

class TestDatabase:
    def test_get_or_create_user(self, temp_db):
        from app.config import get_settings
        get_settings.cache_clear()
        from app.database import init_db, get_or_create_user
        init_db()
        user = get_or_create_user("+911234567890", "Test User")
        assert user["phone"] == "+911234567890"
        assert user["question_count"] == 0
        assert user["is_subscribed"] == 0

    def test_check_and_increment_within_limit(self, temp_db):
        from app.config import get_settings
        get_settings.cache_clear()
        from app.database import init_db, check_and_increment_question
        init_db()
        allowed, remaining = check_and_increment_question("+911111111111")
        assert allowed is True
        assert remaining == 9  # 10 - 1 = 9

    def test_check_and_increment_at_limit(self, temp_db):
        from app.config import get_settings
        get_settings.cache_clear()
        from app.database import init_db, check_and_increment_question
        init_db()
        phone = "+912222222222"
        # Use up all free questions
        for _ in range(10):
            check_and_increment_question(phone)
        # 11th should be denied
        allowed, remaining = check_and_increment_question(phone)
        assert allowed is False
        assert remaining == 0

    def test_mark_subscribed(self, temp_db):
        from app.config import get_settings
        get_settings.cache_clear()
        from app.database import init_db, mark_subscribed, get_user_stats
        init_db()
        phone = "+913333333333"
        mark_subscribed(phone, months=1)
        stats = get_user_stats(phone)
        assert stats["is_subscribed"] is True
        assert stats["remaining"] == "∞"


# ── Webhook Endpoint Tests ────────────────────────────────────────────────────

class TestWebhook:
    @pytest.fixture
    def client(self, temp_db):
        from app.config import get_settings
        get_settings.cache_clear()
        from app.main import app
        from app.database import init_db
        init_db()
        return TestClient(app, raise_server_exceptions=False)

    def test_health_check(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "StudyBot" in resp.json()["status"]

    def test_webhook_verify_success(self, client):
        resp = client.get(
            "/webhook",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "test_verify",
                "hub.challenge": "abc123",
            },
        )
        assert resp.status_code == 200
        assert resp.text == "abc123"

    def test_webhook_verify_wrong_token(self, client):
        resp = client.get(
            "/webhook",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "wrong_token",
                "hub.challenge": "abc123",
            },
        )
        assert resp.status_code == 403

    def test_webhook_post_returns_200(self, client):
        """Webhook POST should always return 200, even for unknown message types."""
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "123",
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {"display_phone_number": "test", "phone_number_id": "test"},
                                "contacts": [],
                                "messages": [],
                            },
                        }
                    ],
                }
            ],
        }
        resp = client.post("/webhook", json=payload)
        assert resp.status_code == 200


# ── RAG Tests ─────────────────────────────────────────────────────────────────

class TestRAG:
    def test_chunk_text(self, temp_db):
        from app.rag import _chunk_text
        text = "A" * 2000
        chunks = _chunk_text(text)
        assert len(chunks) > 1
        assert all(len(c) <= 600 for c in chunks)

    def test_answer_no_notes(self, temp_db):
        from app.config import get_settings
        get_settings.cache_clear()
        with patch("chromadb.PersistentClient") as mock_chroma:
            mock_chroma.return_value.get_collection.side_effect = Exception("no collection")
            from app.rag import answer_question
            answer = answer_question("+919999999999", "What is photosynthesis?")
            assert "haven't uploaded" in answer.lower() or "upload" in answer.lower()
