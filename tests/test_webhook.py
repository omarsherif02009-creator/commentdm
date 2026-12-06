"""End-to-end webhook tests. Needs: pip install -r requirements-dev.txt"""
import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("APP_SECRET", "secret")
    monkeypatch.setenv("VERIFY_TOKEN", "verify")
    monkeypatch.setenv("IG_USER_ID", "999")
    monkeypatch.setenv("DASHBOARD_PASSWORD", "pw")
    from app.main import app
    with TestClient(app) as c:
        yield c


def signed(payload: dict):
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    return body, {"X-Hub-Signature-256": sig, "Content-Type": "application/json"}


def comment_payload(comment_id="c1", text="ممكن التفصيل", media="m1", from_id="123"):
    return {"entry": [{"changes": [{"field": "comments", "value": {
        "id": comment_id, "text": text, "media": {"id": media},
        "from": {"id": from_id, "username": "ali"}}}]}]}


def test_verification(client):
    r = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "verify", "hub.challenge": "42"})
    assert r.text == "42"
    assert client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "x"}).status_code == 403


def test_rejects_bad_signature(client):
    r = client.post("/webhook", content=b"{}", headers={"X-Hub-Signature-256": "sha256=bad"})
    assert r.status_code == 403


def test_sends_once_and_dedups(client, monkeypatch):
    sent = []

    async def fake_dm(_c, cid, text): sent.append(("dm", cid, text))
    async def fake_reply(_c, cid, text): sent.append(("reply", cid, text))

    from app import instagram
    monkeypatch.setattr(instagram, "send_private_reply", fake_dm)
    monkeypatch.setattr(instagram, "reply_to_comment", fake_reply)

    client.post("/rules", data={"media_id": "m1", "keywords": "تفصيل", "dm_text": "شكرا", "comment_reply": "تم"},
                auth=("admin", "pw"))
    for _ in range(2):  # same comment delivered twice
        body, headers = signed(comment_payload())
        assert client.post("/webhook", content=body, headers=headers).status_code == 200
    assert sent == [("dm", "c1", "شكرا"), ("reply", "c1", "تم")]


def test_ignores_own_comments_and_other_keywords(client, monkeypatch):
    sent = []

    async def fake(_c, cid, text): sent.append(cid)

    from app import instagram
    monkeypatch.setattr(instagram, "send_private_reply", fake)
    monkeypatch.setattr(instagram, "reply_to_comment", fake)
    client.post("/rules", data={"media_id": "m1", "keywords": "price", "dm_text": "hi"}, auth=("admin", "pw"))
    for p in (comment_payload("c2", from_id="999"), comment_payload("c3", text="nice")):
        body, headers = signed(p)
        client.post("/webhook", content=body, headers=headers)
    assert sent == []


def test_dashboard_needs_login(client):
    assert client.get("/").status_code == 401
    assert client.get("/", auth=("admin", "pw")).status_code == 200
