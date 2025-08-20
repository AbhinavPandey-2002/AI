import os
import pytest
import importlib
from types import SimpleNamespace

from app import app

from gemini_client import GeminiClient
from openai_client import OpenAIClient


@pytest.fixture
def client():
    app.testing = True
    return app.test_client()


def _apply_monkeypatch_on_all_targets(monkeypatch, attr_name: str, replacement):
    
    try:
        monkeypatch.setattr(GeminiClient, attr_name, replacement)
    except Exception:
        pass

    
    try:
        import gemini_client as _gmod
        for name in ("client", "GEMINI_CLIENT", "gemini_client"):
            if hasattr(_gmod, name):
                monkeypatch.setattr(_gmod, name, replacement if callable(replacement) else SimpleNamespace(generate=replacement))
    except Exception:
        pass

    
    try:
        import app as _appmod
        for name in ("GEMINI_CLIENT", "gemini_client", "gemini"):
            if hasattr(_appmod, name):
                monkeypatch.setattr(_appmod, name, replacement if callable(replacement) else SimpleNamespace(generate=replacement))
    except Exception:
        pass


def test_home(client):
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "message" in data


def test_health(client):
    resp = client.get("/health/")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data.get("status") == "ok"


def test_chat_no_prompt(client):
    resp = client.post("/chat/query", json={})
    assert resp.status_code == 400
    data = resp.get_json()
    assert data.get("error") == "Prompt required"


def test_chat_with_prompt(monkeypatch, client):
    
    def stub_generate(self, prompt, **kw):
        return "stubbed response"

    
    _apply_monkeypatch_on_all_targets(monkeypatch, "generate", stub_generate)

    resp = client.post("/chat/query", json={"prompt": "hello"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data.get("response") == "stubbed response"


def test_chat_fallback_to_openai(monkeypatch, client):
    
    def gemini_raise_quota(self, prompt, **kw):
        raise Exception("Quota exceeded: generativelanguage.googleapis.com")

    def openai_stub(self, prompt, **kw):
        return "openai fallback"

    _apply_monkeypatch_on_all_targets(monkeypatch, "generate", gemini_raise_quota)
    
    try:
        monkeypatch.setattr(OpenAIClient, "generate", openai_stub)
    except Exception:
        
        try:
            import openai_client as _omod
            for name in ("client", "OPENAI_CLIENT", "openai_client"):
                if hasattr(_omod, name):
                    monkeypatch.setattr(_omod, name, SimpleNamespace(generate=openai_stub))
        except Exception:
            pass

    resp = client.post("/chat/query", json={"prompt": "Please fallback"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data.get("response") == "openai fallback"


@pytest.mark.skipif(os.getenv("RUN_LIVE_TESTS") != "1",
                    reason="Live integration tests are skipped by default. Set RUN_LIVE_TESTS=1 to enable.")
def test_chat_integration_live(client):
    
    assert os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY"), "No API key configured for live tests"

    resp = client.post("/chat/query", json={"prompt": "Hello from live integration test"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert "response" in data and isinstance(data["response"], str) and len(data["response"]) > 0
