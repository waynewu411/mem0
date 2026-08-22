from copy import deepcopy

import pytest

from server import server_state


@pytest.fixture(autouse=True)
def isolated_server_state(monkeypatch):
    original_config = server_state._current_config
    original_memory = server_state._memory_instance
    original_factory = server_state._session_factory

    server_state._current_config = {}
    server_state._memory_instance = None
    server_state._session_factory = None
    monkeypatch.setattr(server_state.Memory, "from_config", staticmethod(lambda config: config))

    yield

    server_state._current_config = original_config
    server_state._memory_instance = original_memory
    server_state._session_factory = original_factory


def test_update_config_removes_stale_provider_base_url_from_runtime_and_overrides(monkeypatch):
    server_state._current_config = {
        "llm": {
            "provider": "openai",
            "config": {
                "model": "gpt-4.1-mini",
                "openai_base_url": "https://api.deepseek.com",
            },
        }
    }
    persisted_overrides = deepcopy(server_state._current_config)
    saved_overrides = []
    monkeypatch.setattr(server_state, "_load_overrides", lambda: deepcopy(persisted_overrides))
    monkeypatch.setattr(server_state, "_save_overrides", saved_overrides.append)

    result = server_state.update_config(
        {
            "llm": {
                "provider": "anthropic",
                "config": {
                    "model": "claude-3-5-sonnet",
                    "llm_base_url": "https://anthropic.example.com",
                },
            }
        }
    )

    assert result["llm"]["config"]["anthropic_base_url"] == "https://anthropic.example.com"
    assert "openai_base_url" not in result["llm"]["config"]
    assert saved_overrides[0]["llm"]["config"]["anthropic_base_url"] == "https://anthropic.example.com"
    assert "openai_base_url" not in saved_overrides[0]["llm"]["config"]


def test_update_config_preserves_existing_base_url_without_generic_update(monkeypatch):
    server_state._current_config = {
        "llm": {
            "provider": "openai",
            "config": {
                "model": "gpt-4.1-mini",
                "openai_base_url": "https://api.deepseek.com",
            },
        }
    }
    monkeypatch.setattr(server_state, "_load_overrides", lambda: {})
    monkeypatch.setattr(server_state, "_save_overrides", lambda _: None)

    result = server_state.update_config(
        {"llm": {"provider": "openai", "config": {"model": "deepseek-v4-flash"}}}
    )

    assert result["llm"]["config"]["openai_base_url"] == "https://api.deepseek.com"


def test_update_config_removes_stale_provider_base_url_when_provider_changes_without_generic(monkeypatch):
    server_state._current_config = {
        "llm": {
            "provider": "openai",
            "config": {"model": "gpt-4.1-mini", "openai_base_url": "https://api.deepseek.com"},
        }
    }
    persisted_overrides = deepcopy(server_state._current_config)
    saved_overrides = []
    monkeypatch.setattr(server_state, "_load_overrides", lambda: deepcopy(persisted_overrides))
    monkeypatch.setattr(server_state, "_save_overrides", saved_overrides.append)

    result = server_state.update_config(
        {
            "llm": {
                "provider": "gemini",
                "config": {"model": "gemini-2.5-flash"},
            }
        }
    )

    assert "openai_base_url" not in result["llm"]["config"]
    assert "openai_base_url" not in saved_overrides[0]["llm"]["config"]


def test_translate_rejects_base_url_for_provider_without_supported_mapping():
    with pytest.raises(ValueError, match="does not support llm_base_url"):
        server_state._translate_llm_base_url(
            {"provider": "gemini", "config": {"llm_base_url": "https://gemini.example.com"}}
        )
