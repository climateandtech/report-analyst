"""Tests for env-configurable LLM model lists."""

from unittest.mock import Mock

import pytest

import report_analyst.core.llm_models as llm_models


@pytest.fixture(autouse=True)
def _clear_model_env(monkeypatch):
    for key in ("OPENAI_MODELS", "GEMINI_MODELS", "LLM_MODELS", "OPENAI_API_MODEL", "DEFAULT_MODEL", "GOOGLE_API_KEY"):
        monkeypatch.delenv(key, raising=False)


def test_default_openai_models_include_gpt_54():
    models = llm_models.get_openai_models()
    assert models[0] == "gpt-5.4-mini"
    assert "gpt-5.4" in models
    assert "gpt-4o-mini" in models


def test_default_gemini_models_include_latest():
    models = llm_models.get_gemini_models()
    assert models[0] == "gemini-3.5-flash"
    assert "gemini-2.5-flash" in models
    assert "gemini-1.5-flash" in models


def test_openai_models_env_override(monkeypatch):
    monkeypatch.setenv("OPENAI_MODELS", "gpt-5.4-mini,custom-model")
    assert llm_models.get_openai_models() == ["gpt-5.4-mini", "custom-model"]


def test_gemini_models_env_override(monkeypatch):
    monkeypatch.setenv("GEMINI_MODELS", "gemini-3.5-flash")
    assert llm_models.get_gemini_models() == ["gemini-3.5-flash"]


def test_llm_models_combined_env_override(monkeypatch):
    monkeypatch.setenv("LLM_MODELS", "gpt-5.4,gemini-3.5-flash")
    assert llm_models.get_llm_models(include_gemini=False) == ["gpt-5.4", "gemini-3.5-flash"]


def test_llm_models_merges_gemini_when_key_set(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    models = llm_models.get_llm_models()
    assert models[0].startswith("gpt-")
    assert any(m.startswith("gemini-") for m in models)


def test_llm_models_omits_gemini_without_key(monkeypatch):
    models = llm_models.get_llm_models()
    assert all(not m.startswith("gemini-") for m in models)


def test_default_llm_model_from_openai_api_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_MODEL", "gpt-5.4-mini")
    assert llm_models.get_default_llm_model() == "gpt-5.4-mini"


def test_default_llm_model_falls_back_to_first_list_entry(monkeypatch):
    assert llm_models.get_default_llm_model() == "gpt-5.4-mini"


def test_models_for_api_shape(monkeypatch):
    rows = llm_models.get_models_for_api(include_gemini=False)
    assert rows[0]["id"] == "gpt-5.4-mini"
    assert "GPT" in rows[0]["name"]


def test_models_for_api_respects_openai_env(monkeypatch):
    monkeypatch.setenv("OPENAI_MODELS", "gpt-5.4-mini,gpt-4o-mini")
    rows = llm_models.get_models_for_api(include_gemini=False)
    assert [row["id"] for row in rows] == ["gpt-5.4-mini", "gpt-4o-mini"]


def test_get_openai_models_runtime_ready_filters_unknown(monkeypatch):
    from llama_index.llms.openai import utils as openai_utils

    def _raise(_model: str) -> int:
        raise ValueError("Unknown model")

    monkeypatch.setattr(openai_utils, "openai_modelname_to_contextsize", _raise)
    models = llm_models.get_openai_models(runtime_ready_only=True)
    assert models == []


def test_gpt_54_mini_known_to_llamaindex():
    assert llm_models.openai_model_known_to_llamaindex("gpt-5.4-mini") is True


def test_openai_model_known_returns_false_for_non_gpt():
    assert llm_models.openai_model_known_to_llamaindex("gemini-2.5-flash") is False


def test_get_models_for_api_honors_llm_models_env(monkeypatch):
    monkeypatch.setenv("LLM_MODELS", "gpt-4o-mini,custom-model")
    rows = llm_models.get_models_for_api(include_gemini=False)
    assert [row["id"] for row in rows] == ["gpt-4o-mini", "custom-model"]


def test_get_models_for_api_uses_runtime_ready_openai_with_gemini(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    rows = llm_models.get_models_for_api()
    assert rows[0]["id"].startswith("gpt-")
    assert any(row["id"].startswith("gemini-") for row in rows)


def test_get_usable_openai_models_intersects_api_and_llamaindex(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(
        llm_models,
        "fetch_openai_api_model_ids",
        lambda _key: {"gpt-5.4-mini", "gpt-4o-mini", "gpt-future"},
    )
    monkeypatch.setattr(llm_models, "openai_model_known_to_llamaindex", lambda mid: mid != "gpt-future")

    models = llm_models.get_usable_openai_models()
    assert "gpt-5.4-mini" in models
    assert "gpt-4o-mini" in models
    assert "gpt-5.4" not in models
    assert "gpt-future" not in models


def test_get_usable_openai_models_adds_api_extras(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(
        llm_models,
        "fetch_openai_api_model_ids",
        lambda _key: {"gpt-5.4-mini", "gpt-5.4-nano"},
    )

    models = llm_models.get_usable_openai_models()
    assert "gpt-5.4-nano" in models


def test_is_selectable_openai_chat_model_skips_embeddings():
    assert llm_models._is_selectable_openai_chat_model("gpt-4o-mini") is True
    assert llm_models._is_selectable_openai_chat_model("text-embedding-3-small") is False
    assert llm_models._is_selectable_openai_chat_model("gpt-3.5-turbo-instruct") is False


def test_fetch_openai_api_model_ids_parses_list(monkeypatch):
    mock_client = Mock()
    mock_client.models.list.return_value = [
        Mock(id="gpt-4o-mini"),
        Mock(id="text-embedding-3-small"),
    ]
    mock_openai_cls = Mock(return_value=mock_client)
    fake_openai = Mock(
        OpenAI=mock_openai_cls,
        OpenAIError=Exception,
        APIConnectionError=Exception,
        APIStatusError=Exception,
        AuthenticationError=Exception,
    )
    monkeypatch.setitem(__import__("sys").modules, "openai", fake_openai)

    ids = llm_models.fetch_openai_api_model_ids("test-key")
    assert ids == {"gpt-4o-mini"}


def test_fetch_openai_api_model_ids_returns_none_on_api_error(monkeypatch):
    class APIStatusError(Exception):
        pass

    mock_openai_cls = Mock(side_effect=APIStatusError("forbidden"))
    fake_openai = Mock(
        OpenAI=mock_openai_cls,
        OpenAIError=Exception,
        APIConnectionError=Exception,
        APIStatusError=APIStatusError,
        AuthenticationError=Exception,
    )
    monkeypatch.setitem(__import__("sys").modules, "openai", fake_openai)

    assert llm_models.fetch_openai_api_model_ids("bad-key") is None


def test_get_usable_openai_models_without_api_listing(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(llm_models, "fetch_openai_api_model_ids", lambda _key: None)

    models = llm_models.get_usable_openai_models()
    assert models[0] == "gpt-5.4-mini"
    assert "gpt-5.4" in models


def test_openai_model_runtime_ready_excludes_unknown_gpt(monkeypatch):
    from llama_index.llms.openai import utils as openai_utils

    def _raise(_model: str) -> int:
        raise ValueError("Unknown model")

    monkeypatch.setattr(openai_utils, "openai_modelname_to_contextsize", _raise)
    assert llm_models.openai_model_known_to_llamaindex("gpt-5.4-mini") is False
    assert llm_models.openai_model_known_to_llamaindex("gpt-5.4-unknown") is False
