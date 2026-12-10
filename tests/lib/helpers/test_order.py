"""Unit tests for the order helper: rows put in the order a line or path is drawn in."""

import pandas as pd

from idd_figures.lib.helpers.order import sort_within

_DF = pd.DataFrame(
    {
        "series": ["b", "a", "b", "a", "b", "a"],
        "x": [3, 2, 1, 1, 2, 3],
        "y": [30.0, 2.0, 10.0, 1.0, 20.0, 3.0],
    },
    index=[10, 11, 12, 13, 14, 15],
)


def test_each_level_is_sorted_and_the_levels_keep_their_first_appearance():
    out = sort_within(_DF, "x", within="series")
    assert out["series"].tolist() == ["b", "b", "b", "a", "a", "a"]  # b appears first
    assert out["x"].tolist() == [1, 2, 3, 1, 2, 3]
    assert out["y"].tolist() == [10.0, 20.0, 30.0, 1.0, 2.0, 3.0]
    assert out.index.tolist() == [12, 14, 10, 13, 11, 15]  # the rows themselves, reordered


def test_without_within_the_whole_frame_is_sorted():
    out = sort_within(_DF, "x")
    assert out["x"].tolist() == [1, 1, 2, 2, 3, 3]
    assert out["series"].tolist() == ["b", "a", "a", "b", "b", "a"]  # ties keep their order


def test_several_columns_order_and_group():
    df = _DF.assign(panel=["p", "p", "q", "q", "q", "p"], month=[1, 1, 2, 1, 1, 2])
    out = sort_within(df, ["month", "x"], within=["panel", "series"])
    keys = list(zip(out["panel"], out["series"], out["month"], out["x"], strict=True))
    assert keys == [
        ("p", "b", 1, 3),
        ("p", "a", 1, 2),
        ("p", "a", 2, 3),
        ("q", "b", 1, 2),
        ("q", "b", 2, 1),
        ("q", "a", 1, 1),
    ]


def test_rows_that_tie_keep_their_order_and_the_input_is_left_alone():
    df = pd.DataFrame({"g": ["a", "a", "a"], "x": [1, 1, 0], "tag": ["first", "second", "third"]})
    before = df.copy()
    assert sort_within(df, "x", within="g")["tag"].tolist() == ["third", "first", "second"]
    assert df.equals(before)


def test_a_column_named_like_a_number_or_a_repeated_index_is_no_obstacle():
    df = pd.DataFrame({0: ["a", "b", "a"], 1: [2, 1, 1]}, index=[5, 5, 5])
    out = sort_within(df, 1, within=0)
    assert out[1].tolist() == [1, 2, 1]
    assert out[0].tolist() == ["a", "a", "b"]
