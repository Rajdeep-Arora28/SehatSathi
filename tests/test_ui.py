from types import SimpleNamespace
from pathlib import Path
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from app import client as ui_client, store
from app.api import app


def test_sign_in_navigation_and_claim_form(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATABASE_URL", "")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "ui.sqlite3")
    monkeypatch.setenv("SEHATSAATHI_WORKER_ENABLED", "false")
    with TestClient(app) as api:
        api.post("/api/auth/register", json={"username": "ui_user", "password": "TestPassword123!"})
        def bridge(method, url, **kwargs):
            kwargs.pop("timeout", None)
            response = api.request(method, urlsplit(url).path, **kwargs)
            return SimpleNamespace(status_code=response.status_code, ok=response.is_success,
                                   content=response.content, json=response.json)
        monkeypatch.setattr(ui_client.requests, "request", bridge)
        page = AppTest.from_file(Path(__file__).resolve().parents[1] / "app/ui.py", default_timeout=60).run()
        assert not page.exception
        page.text_input(key="auth_login_username").set_value("ui_user")
        page.text_input(key="auth_login_password").set_value("TestPassword123!")
        page.button[0].click().run()
        assert not page.exception
        assert page.session_state["auth_username"] == "ui_user"
        page.radio[0].set_value("claims").run()
        assert not page.exception
        assert any("Prepare a claim" in item.value for item in page.subheader)
        next(button for button in page.button if button.label == "Create checklist").click().run()
        assert not page.exception
        token = page.session_state["auth_token"]
        assert len(api.get("/api/claims", headers={"Authorization": "Bearer " + token}).json()) == 1
        page.radio[0].set_value("settings").run()
        assert not page.exception
