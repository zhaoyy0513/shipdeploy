import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "agent"))

import explainer


def test_nebius_config_none_without_key(monkeypatch):
    monkeypatch.delenv("NEBIUS_API_KEY", raising=False)
    assert explainer.nebius_config() is None
    assert explainer.explain_failure({"logs": ["boom"]}) is None


def test_nebius_config_with_key(monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    monkeypatch.delenv("NEBIUS_BASE_URL", raising=False)
    monkeypatch.delenv("NEBIUS_MODEL_ID", raising=False)
    monkeypatch.delenv("NEBIUS_MODEL", raising=False)
    base_url, api_key, model = explainer.nebius_config()
    # Token Factory endpoint required by the Nebius Power-Up rules.
    assert base_url == "https://api.tokenfactory.nebius.com/v1"
    assert api_key == "test-key"
    assert "Llama" in model


def test_nebius_config_model_id_env(monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "test-key")
    monkeypatch.setenv("NEBIUS_MODEL_ID", "some-active-model")
    _, _, model = explainer.nebius_config()
    assert model == "some-active-model"


def test_failure_prompt_includes_log_tail_and_stack():
    dep = {
        "repo_url": "https://github.com/a/b.git",
        "stack": {"kind": "node-static"},
        "error": "npm run build failed",
        "logs": [f"line {i}" for i in range(40)],
    }
    prompt = explainer.build_failure_prompt(dep)
    assert "node-static" in prompt
    assert "npm run build failed" in prompt
    assert "line 39" in prompt
    assert "line 0\n" not in prompt  # only the tail is sent


def test_format_explanation_credits_model():
    text = explainer.format_explanation("Your build script is missing.", "meta-llama/Llama-3.3-70B-Instruct")
    assert "Nebius" in text
    assert "Your build script is missing." in text


def test_badge_uses_real_measurements():
    badge = explainer.format_badge("model-x", 2000, 100)
    assert "model-x" in badge
    assert "2000 ms" in badge
    assert "50 tok/s" in badge
    # No token count reported -> no invented tokens/sec.
    assert "tok/s" not in explainer.format_badge("model-x", 2000, None)


def test_live_deployment_prompt():
    dep = {
        "status": "live",
        "repo_url": "https://github.com/a/b.git",
        "stack": {"kind": "static"},
        "live_url": "https://deploy.example.com/apps/a-b-abc123/",
        "health": {"ok": True},
    }
    prompt = explainer.build_deployment_prompt(dep)
    assert "live" in prompt
    assert "static" in prompt
    assert "https://deploy.example.com/apps/a-b-abc123/" in prompt
