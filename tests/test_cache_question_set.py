"""Question set aliases for analysis_cache lookups."""

from unittest.mock import Mock

from report_analyst.core.cache_manager import cache_question_set_id, group_cached_file_configs


def test_cache_question_set_climretrieve_maps_to_climretr():
    assert cache_question_set_id("climretrieve") == "climretr"


def test_cache_question_set_passthrough():
    assert cache_question_set_id("tcfd") == "tcfd"
    assert cache_question_set_id("custom") == "custom"


def test_group_cached_file_configs_skips_malformed_rows():
    cache_manager = Mock()
    cache_manager.check_cache_status.return_value = [("/bad.pdf", 512)]
    assert group_cached_file_configs(cache_manager, "tcfd") == {}


def test_group_cached_file_configs_maps_climretrieve_to_climretr():
    cache_manager = Mock()
    cache_manager.check_cache_status.return_value = [
        ("/reports/a.pdf", 512, 64, 5, "gpt-4o-mini", "climretr"),
        ("/reports/b.pdf", 512, 64, 5, "gpt-4o-mini", "tcfd"),
    ]
    grouped = group_cached_file_configs(cache_manager, "climretrieve")
    assert list(grouped.keys()) == ["/reports/a.pdf"]
    assert grouped["/reports/a.pdf"][0]["model"] == "gpt-4o-mini"
