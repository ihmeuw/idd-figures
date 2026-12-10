"""Unit tests for the tick helpers."""

from idd_figures.lib.helpers.ticks import category_ticks


def test_category_ticks_pairs_positions_with_names():
    assert category_ticks(["a", 2, "c"]) == {"ticks": [0, 1, 2], "labels": ["a", "2", "c"]}


def test_reverse_names_from_the_last_position_down():
    assert category_ticks(["top", "bottom"], reverse=True) == {
        "ticks": [0, 1],
        "labels": ["bottom", "top"],
    }


def test_text_options_are_passed_through():
    assert category_ticks(["a"], rotation=45) == {"ticks": [0], "labels": ["a"], "rotation": 45}
