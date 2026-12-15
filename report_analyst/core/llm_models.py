"""LLM model lists for Streamlit UI and Report Analyst API.

Environment overrides (comma-separated model IDs):

- ``OPENAI_MODELS`` — curated OpenAI dropdown entries (replaces defaults; still filtered by LlamaIndex + API)
- ``OPENAI_MODELS_SKIP_API_FILTER`` — if truthy, skip OpenAI ``models.list`` entitlement filter
- ``GEMINI_MODELS`` — Gemini entries when ``GOOGLE_API_KEY`` is set
- ``LLM_MODELS`` — full combined list (overrides OpenAI + Gemini merge)

Default selection: ``OPENAI_API_MODEL`` or ``DEFAULT_MODEL``, else first entry in
the active list.
"""

from __future__ import annotations

import logging
import os
import re

logger = logging.getLogger(__name__)

DEFAULT_OPENAI_MODELS: tuple[str, ...] = (
    "gpt-5.4-mini",
    "gpt-5.4",
    "gpt-4o-mini",
    "gpt-4o",
    "gpt-4-turbo",
    "gpt-3.5-turbo",
)

DEFAULT_GEMINI_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash",
    "gemini-3.1-pro-preview",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-1.5-flash",
    "gemini-1.5-pro",
)


def _parse_csv_models(env_value: str | None) -> list[str]:
    if not env_value or not env_value.strip():
        return []
    return [part.strip() for part in env_value.split(",") if part.strip()]


def _dedupe_preserve_order(models: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for model in models:
        if model not in seen:
            seen.add(model)
            out.append(model)
    return out


def _curated_openai_model_ids() -> list[str]:
    override = _parse_csv_models(os.getenv("OPENAI_MODELS"))
    if override:
        return override
    return list(DEFAULT_OPENAI_MODELS)


def _is_selectable_openai_chat_model(model_id: str) -> bool:
    if not model_id.startswith("gpt-"):
        return False
    lowered = model_id.lower()
    for fragment in (
        "embed",
        "transcribe",
        "whisper",
        "tts",
        "dall-e",
        "audio",
        "realtime",
        "search",
        "instruct",
    ):
        if fragment in lowered:
            return False
    return True


def fetch_openai_api_model_ids(
    api_key: str,
    *,
    api_base: str | None = None,
) -> set[str] | None:
    """Model ids visible to this API key (chat-capable gpt-* only). None if the call fails."""
    try:
        from openai import APIConnectionError, APIStatusError, AuthenticationError, OpenAI, OpenAIError

        client = OpenAI(api_key=api_key, base_url=api_base or os.getenv("OPENAI_API_BASE"))
        ids: set[str] = set()
        for model in client.models.list():
            model_id = getattr(model, "id", None)
            if model_id and _is_selectable_openai_chat_model(model_id):
                ids.add(model_id)
        return ids
    except (ImportError, OSError, ValueError, OpenAIError, APIConnectionError, APIStatusError, AuthenticationError) as exc:
        logger.warning("Could not list OpenAI models for this API key: %s", exc)
        return None


def openai_model_known_to_llamaindex(model_id: str) -> bool:
    """Whether LlamaIndex OpenAI recognizes this model id (context size lookup)."""
    if not model_id.startswith("gpt-"):
        return False
    from llama_index.llms.openai.utils import openai_modelname_to_contextsize

    try:
        openai_modelname_to_contextsize(model_id)
        return True
    except ValueError:
        return False


def get_openai_models(*, runtime_ready_only: bool = False) -> list[str]:
    """Curated OpenAI ids (env or defaults). Use ``get_usable_openai_models`` for UI/API."""
    models = _curated_openai_model_ids()
    if not runtime_ready_only:
        return models
    return [m for m in models if openai_model_known_to_llamaindex(m)]


def get_usable_openai_models(
    *,
    openai_api_key: str | None = None,
    filter_api_entitlement: bool | None = None,
) -> list[str]:
    """Curated (or env) models that LlamaIndex supports and this API key can access.

    When OpenAI model listing succeeds, also appends other account-visible gpt-* models
    that LlamaIndex supports (so new models appear without editing defaults).
    """
    if filter_api_entitlement is None:
        filter_api_entitlement = os.getenv("OPENAI_MODELS_SKIP_API_FILTER", "").strip().lower() not in {
            "1",
            "true",
            "yes",
        }

    curated = _curated_openai_model_ids()
    key = (openai_api_key or os.getenv("OPENAI_API_KEY") or "").strip() or None

    api_ids: set[str] | None = None
    if filter_api_entitlement and key:
        api_ids = fetch_openai_api_model_ids(key)

    if api_ids is not None:
        from_curated = [m for m in curated if m in api_ids and openai_model_known_to_llamaindex(m)]
        extras = sorted(
            model_id
            for model_id in api_ids
            if model_id not in curated and openai_model_known_to_llamaindex(model_id)
        )
        return _dedupe_preserve_order(from_curated + extras)

    return [m for m in curated if openai_model_known_to_llamaindex(m)]


def get_gemini_models() -> list[str]:
    override = _parse_csv_models(os.getenv("GEMINI_MODELS"))
    if override:
        return override
    return list(DEFAULT_GEMINI_MODELS)


def get_llm_models(*, include_gemini: bool | None = None) -> list[str]:
    combined = _parse_csv_models(os.getenv("LLM_MODELS"))
    if combined:
        return _dedupe_preserve_order(combined)

    models = list(get_usable_openai_models())
    if include_gemini is None:
        include_gemini = bool(os.getenv("GOOGLE_API_KEY"))
    if include_gemini:
        models.extend(get_gemini_models())
    return _dedupe_preserve_order(models)


def get_default_llm_model() -> str:
    preferred = (os.getenv("OPENAI_API_MODEL") or os.getenv("DEFAULT_MODEL") or "").strip()
    models = get_llm_models()
    if preferred:
        if preferred in models:
            return preferred
        if preferred.startswith("gpt-") or preferred.startswith("gemini-"):
            return preferred
    return models[0] if models else "gpt-4o-mini"


def llm_model_index(models: list[str], preferred: str) -> int:
    try:
        return models.index(preferred)
    except ValueError:
        return 0


def model_display_name(model_id: str) -> str:
    """Human-readable label for API / UI."""
    if model_id.startswith("gpt-"):
        body = model_id.removeprefix("gpt-")
        parts = body.split("-")
        titled = " ".join(p.upper() if p.isdigit() or p in {"mini", "nano", "pro"} else p.title() for p in parts)
        return f"GPT-{titled}"
    if model_id.startswith("gemini-"):
        body = model_id.removeprefix("gemini-")
        parts = re.split(r"[-.]", body)
        titled = " ".join(p.upper() if p.isdigit() else p.title() for p in parts if p)
        return f"Gemini {titled}"
    return model_id


def get_models_for_api(*, include_gemini: bool | None = None) -> list[dict[str, str]]:
    if _parse_csv_models(os.getenv("LLM_MODELS")):
        model_ids = get_llm_models(include_gemini=include_gemini)
    else:
        model_ids = get_usable_openai_models()
        if include_gemini is None:
            include_gemini = bool(os.getenv("GOOGLE_API_KEY"))
        if include_gemini:
            model_ids = _dedupe_preserve_order(model_ids + get_gemini_models())
    return [{"id": mid, "name": model_display_name(mid)} for mid in model_ids]
