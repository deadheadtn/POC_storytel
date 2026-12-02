"""Unit tests for the Ephemeral Messaging REST API."""

from __future__ import annotations

import base64
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

# Configure isolated SQLite DB and secret before importing app modules
_TEST_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TEST_DB.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.name}"
os.environ["SECRET_KEY"] = "test-secret-key-for-unit-tests-only"

from app import app, db  # noqa: E402
from app import main as app_main  # noqa: E402
from app.model.user import Users  # noqa: E402


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.app_context():
        db.drop_all()
        db.create_all()
    with app.test_client() as test_client:
        yield test_client


def _basic_auth_header(username: str, password: str) -> dict[str, str]:
    creds = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {creds}"}


def test_health_check(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.data == b"Running!"


def test_register_validation_and_duplicate(client):
    resp = client.post("/register", json={"name": "alice", "password": "short"})
    assert resp.status_code == 400

    resp = client.post("/register", json={"name": "alice", "password": "strongpassword1"})
    assert resp.status_code == 201

    resp_dup = client.post("/register", json={"name": "alice", "password": "strongpassword1"})
    assert resp_dup.status_code == 409


def test_login_and_message_lifecycle(client):
    client.post("/register", json={"name": "bob", "password": "strongpassword1"})

    bad_login = client.post("/login", headers=_basic_auth_header("bob", "wrongpass"))
    assert bad_login.status_code == 401

    login_resp = client.post("/login", headers=_basic_auth_header("bob", "strongpassword1"))
    assert login_resp.status_code == 200
    token = login_resp.get_json()["token"]

    # Missing token
    unauth = client.post("/api/message", json={"Message": "hello"})
    assert unauth.status_code == 401

    # Invalid message
    empty_msg = client.post(
        "/api/message",
        json={"Message": ""},
        headers={"x-access-tokens": token},
    )
    assert empty_msg.status_code == 400

    # Mock RQ Queue.enqueue
    fake_job = MagicMock()
    fake_job.get_id.return_value = "job-123"
    with patch.object(app_main, "Queue") as mock_queue_cls:
        mock_queue_cls.return_value.enqueue.return_value = fake_job
        created = client.post(
            "/api/message",
            json={"Message": "top secret"},
            headers={"x-access-tokens": token},
        )
    assert created.status_code == 201
    assert created.get_json()["url"] == "/api/message/job-123"

    # Mock Job.fetch (finished)
    finished_job = SimpleNamespace(is_finished=True, result=["top secret"])
    with patch.object(app_main.Job, "fetch", return_value=finished_job):
        fetched = client.get("/api/message/job-123", headers={"x-access-tokens": token})
    assert fetched.status_code == 200
    assert fetched.get_json()["message"] == ["top secret"]

    # Mock Job.fetch (missing -> 404)
    with patch.object(app_main.Job, "fetch", side_effect=KeyError("missing")):
        missing = client.get("/api/message/unknown", headers={"x-access-tokens": token})
    assert missing.status_code == 404
