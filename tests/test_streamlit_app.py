"""Unit tests for report_analyst.streamlit_app helpers."""

from unittest.mock import MagicMock, patch

import report_analyst.streamlit_app as streamlit_app_mod
from report_analyst.streamlit_app import display_consolidated_results, get_available_llm_models


@patch("report_analyst.streamlit_app.st")
def test_display_consolidated_results_maps_climretrieve_question_set(mock_st):
    analyzer = MagicMock()
    analyzer.analyzer.cache_manager.check_cache_status.return_value = [
        ("/reports/a.pdf", 512, 64, 5, "gpt-4o-mini", "climretr"),
    ]
    analyzer.analyzer.question_set = "climretrieve"
    analyzer.analyzer.update_question_set = MagicMock()

    mock_st.warning = MagicMock()
    mock_st.subheader = MagicMock()
    mock_st.selectbox.side_effect = ["/reports/a.pdf", None]

    display_consolidated_results(analyzer, "climretrieve")

    mock_st.subheader.assert_called_once()


@patch.object(streamlit_app_mod.APIKeyManager, "get_api_key", return_value="sk-test")
@patch.object(streamlit_app_mod, "get_usable_openai_models", return_value=["gpt-4o-mini"])
@patch.object(streamlit_app_mod, "st")
def test_get_available_llm_models_includes_usable_openai(mock_st, _mock_usable, _mock_key):
    mock_st.session_state = {}
    with patch.dict("os.environ", {"OPENAI_API_KEY": "sk-test"}, clear=False):
        models = get_available_llm_models()
    assert models == ["gpt-4o-mini"]


@patch.object(streamlit_app_mod, "get_usable_openai_models", return_value=["gpt-5.4-mini"])
@patch.object(streamlit_app_mod.APIKeyManager, "get_api_key", return_value="sk-test")
@patch.object(streamlit_app_mod, "st")
def test_first_openai_model_for_ui(mock_st, _mock_key, _mock_usable):
    mock_st.session_state = {}
    assert streamlit_app_mod._first_openai_model_for_ui(mock_st) == "gpt-5.4-mini"


@patch.object(streamlit_app_mod, "get_available_llm_models", return_value=["gpt-4o-mini"])
@patch.object(streamlit_app_mod, "st")
def test_get_current_settings_uses_available_models(mock_st, _mock_available):
    mock_st.session_state = {}
    with patch.object(streamlit_app_mod, "question_sets", {"tcfd": {"name": "TCFD", "description": "d"}}):
        settings = streamlit_app_mod.get_current_settings(mock_st)
    assert settings["llm_model"] == "gpt-4o-mini"