import json
import logging
import threading
from copy import deepcopy
from typing import Any, Callable, Dict

from mem0 import Memory

_state_lock = threading.RLock()
_current_config: Dict[str, Any] = {}
_memory_instance: Memory | None = None
_session_factory: Callable | None = None

# Maps LLM provider name -> the base_url config key its SDK class reads.
BASE_URL_KEYS: Dict[str, str] = {
    "openai": "openai_base_url",
    "openai_structured": "openai_base_url",
    "anthropic": "anthropic_base_url",
    "deepseek": "deepseek_base_url",
    "xai": "xai_base_url",
    "ollama": "ollama_base_url",
    "vllm": "vllm_base_url",
    "lmstudio": "lmstudio_base_url",
    "sarvam": "sarvam_base_url",
    "minimax": "minimax_base_url",
}

_ALL_BASE_URL_KEYS = set(BASE_URL_KEYS.values())


def _clear_llm_base_url_keys(config: Dict[str, Any]) -> None:
    llm = config.get("llm")
    if not isinstance(llm, dict):
        return

    llm_config = llm.get("config")
    if not isinstance(llm_config, dict):
        return

    for key in _ALL_BASE_URL_KEYS | {"llm_base_url"}:
        llm_config.pop(key, None)


def set_session_factory(factory: Callable) -> None:
    global _session_factory
    _session_factory = factory


def _load_overrides() -> Dict[str, Any]:
    try:
        if _session_factory is None:
            return {}
        from models import Settings

        session = _session_factory()
        try:
            row = session.get(Settings, "config_overrides")
            if row is None:
                return {}
            return json.loads(row.value)
        finally:
            session.close()
    except Exception:
        return {}


def _save_overrides(overrides: Dict[str, Any]) -> None:
    try:
        if _session_factory is None:
            return
        from models import Settings
        from sqlalchemy.dialects.postgresql import insert

        session = _session_factory()
        try:
            serialized = json.dumps(overrides)
            stmt = (
                insert(Settings)
                .values(key="config_overrides", value=serialized)
                .on_conflict_do_update(
                    index_elements=[Settings.key],
                    set_={"value": serialized},
                )
            )
            session.execute(stmt)
            session.commit()
        finally:
            session.close()
    except Exception:
        logging.warning("Failed to persist config overrides to database", exc_info=True)


def _merge_config(base: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    merged = deepcopy(base)

    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_config(merged[key], value)
        else:
            merged[key] = value

    return merged


def initialize_state(default_config: Dict[str, Any]) -> None:
    global _current_config, _memory_instance
    with _state_lock:
        _current_config = deepcopy(default_config)
        overrides = _load_overrides()
        if overrides:
            _current_config = _merge_config(_current_config, overrides)
        llm = _current_config.get("llm")
        if isinstance(llm, dict):
            _translate_llm_base_url(llm)
        _memory_instance = Memory.from_config(_current_config)


def update_config(updates: Dict[str, Any]) -> Dict[str, Any]:
    global _current_config, _memory_instance
    with _state_lock:
        translated_updates = deepcopy(updates)
        llm_update = translated_updates.get("llm")
        llm_config_update = llm_update.get("config") if isinstance(llm_update, dict) else None
        has_generic_base_url = isinstance(llm_config_update, dict) and llm_config_update.get("llm_base_url") is not None
        current_llm = _current_config.get("llm")
        current_provider = current_llm.get("provider") if isinstance(current_llm, dict) else None
        updated_provider = llm_update.get("provider") if isinstance(llm_update, dict) else None
        provider_changed = bool(updated_provider and updated_provider != current_provider)

        if isinstance(llm_update, dict):
            _translate_llm_base_url(llm_update)

        base_config = deepcopy(_current_config)
        if provider_changed or has_generic_base_url:
            _clear_llm_base_url_keys(base_config)

        next_config = _merge_config(base_config, translated_updates)
        _current_config = next_config
        _memory_instance = Memory.from_config(next_config)
        overrides = _load_overrides()
        if provider_changed or has_generic_base_url:
            _clear_llm_base_url_keys(overrides)
        overrides = _merge_config(overrides, translated_updates)
        _save_overrides(overrides)
        return deepcopy(_current_config)


def _translate_llm_base_url(llm_update: Dict[str, Any]) -> None:
    """Replace the generic ``llm_base_url`` key with the provider-specific
    base URL key that the mem0 SDK expects, and remove any stale keys from
    previously configured providers."""
    config = llm_update.get("config")
    if not isinstance(config, dict):
        return

    generic_value = config.pop("llm_base_url", None)

    if generic_value is None:
        return

    provider = llm_update.get("provider")
    if provider not in BASE_URL_KEYS:
        raise ValueError(f"Provider '{provider}' does not support llm_base_url")

    for key in _ALL_BASE_URL_KEYS:
        config.pop(key, None)

    if generic_value:
        config[BASE_URL_KEYS[provider]] = generic_value


def get_current_config() -> Dict[str, Any]:
    with _state_lock:
        return deepcopy(_current_config)


def get_memory_instance() -> Memory:
    with _state_lock:
        if _memory_instance is None:
            raise RuntimeError("Mem0 runtime has not been initialized.")
        return _memory_instance
