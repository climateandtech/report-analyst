"""Question set aliases for analysis_cache lookups."""

from report_analyst.core.cache_manager import cache_question_set_id


def test_cache_question_set_climretrieve_maps_to_climretr():
    assert cache_question_set_id("climretrieve") == "climretr"


def test_cache_question_set_passthrough():
    assert cache_question_set_id("tcfd") == "tcfd"
    assert cache_question_set_id("custom") == "custom"
