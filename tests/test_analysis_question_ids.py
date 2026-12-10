"""Stable QID helpers used by Streamlit / analysis wiring."""

from report_analyst.core.analysis_question_ids import (
    map_process_document_result,
    missing_question_ids_error,
    missing_selected_question_ids,
    resolve_framework_question_set,
)


def test_missing_selected_question_ids():
    questions = {"real_a": {}, "real_b": {}}
    assert missing_selected_question_ids(questions, ["real_a", "invented"]) == ["invented"]
    assert missing_selected_question_ids(questions, ["real_a", "real_b"]) == []


def test_missing_question_ids_error_is_descriptive():
    questions = {"vorgelagerte_wertsch_pfungskette__x": {"number": 1}}
    err = missing_question_ids_error(["osa_1"], questions)
    assert "osa_1" in err["error"]
    assert "vorgelagerte_wertsch_pfungskette__x" in err["error"]
    assert "loaded 1" in err["error"]


def test_resolve_framework_question_set_prefers_explicit_not_qid_prefix():
    assert (
        resolve_framework_question_set(
            "actwyser-november-2026",
            last_question_set="tcfd",
        )
        == "actwyser-november-2026"
    )
    assert resolve_framework_question_set(None, last_question_set="tcfd") == "tcfd"
    assert resolve_framework_question_set(None, current_question_set="everest") == "everest"
    assert resolve_framework_question_set(None, session_question_set="s4m") == "s4m"
    assert resolve_framework_question_set(None) is None


def test_map_process_document_result_passthrough_status_error():
    assert map_process_document_result({"status": "ok"}, {}) == {"status": "ok"}
    assert map_process_document_result({"error": "boom"}, {}) == {"error": "boom"}


def test_map_process_document_result_keeps_qid_and_number():
    questions = {"custom_long_qid": {"number": 3, "text": "Q"}}
    mapped = map_process_document_result(
        {"question_id": "custom_long_qid", "result": {"ANSWER": "Yes"}},
        questions,
    )
    assert mapped["question_id"] == "custom_long_qid"
    assert mapped["question_number"] == 3
    assert mapped["ANSWER"] == "Yes"


def test_map_process_document_result_flat_fields_without_nested_result():
    mapped = map_process_document_result(
        {"question_id": "tcfd_1", "question_number": 1, "ANSWER": "No"},
        {"tcfd_1": {"number": 1}},
    )
    assert mapped["question_id"] == "tcfd_1"
    assert mapped["ANSWER"] == "No"


def test_map_process_document_result_without_question_id():
    assert map_process_document_result({"other": 1}, {}) == {"other": 1}
