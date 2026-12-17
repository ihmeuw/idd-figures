"""Unit tests for the strip helper: each row's position from its rank, and its span."""

import numpy as np
import pandas as pd
import pytest

from idd_figures.lib.helpers.strip import strip_positions

_DF = pd.DataFrame(
    {
        "unit": ["a", "b", "c", "d"],
        "p": [0.5, 0.2, 0.9, 0.4],
        "q": [0.7, 0.1, 0.6, 0.4],
        "r": [0.6, 0.3, 0.8, 0.1],
        "score": [0.6, 0.2, 0.8, 0.3],
    },
    index=[10, 11, 12, 13],
)
_VALUES = ["p", "q", "r"]


def test_rows_are_ranked_by_the_column_and_placed_from_zero():
    out = strip_positions(_DF, values=_VALUES, by="score")
    assert out["unit"].tolist() == ["b", "d", "a", "c"]  # lowest score first
    assert out["position"].tolist() == [0.0, 1.0, 2.0, 3.0]
    assert out.index.tolist() == [11, 13, 10, 12]  # the rows themselves, reordered
    assert out["position"].dtype == "float64"


def test_the_span_is_the_lowest_and_the_highest_of_the_rows_values():
    out = strip_positions(_DF, values=_VALUES, by="score").set_index("unit")
    assert out["span_lo"].to_dict() == {"b": 0.1, "d": 0.1, "a": 0.5, "c": 0.6}
    assert out["span_hi"].to_dict() == {"b": 0.3, "d": 0.4, "a": 0.7, "c": 0.9}


def test_descending_gives_the_first_position_to_the_highest():
    out = strip_positions(_DF, values=_VALUES, by="score", ascending=False)
    assert out["unit"].tolist() == ["c", "a", "d", "b"]
    assert out["position"].tolist() == [0.0, 1.0, 2.0, 3.0]


def test_without_by_the_rows_keep_their_order():
    out = strip_positions(_DF, values=_VALUES)
    assert out["unit"].tolist() == ["a", "b", "c", "d"]
    assert out["position"].tolist() == [0.0, 1.0, 2.0, 3.0]


@pytest.mark.parametrize("ascending", [True, False])
def test_rows_that_tie_keep_their_order(ascending):
    tied = _DF.assign(score=[0.5, 0.5, 0.5, 0.5])
    out = strip_positions(tied, values=_VALUES, by="score", ascending=ascending)
    assert out["unit"].tolist() == ["a", "b", "c", "d"]


def test_several_columns_rank_by_the_first_then_the_next():
    tied = _DF.assign(score=[0.5, 0.5, 0.1, 0.5])
    out = strip_positions(tied, values=_VALUES, by=["score", "p"])
    assert out["unit"].tolist() == ["c", "b", "d", "a"]


def test_start_is_the_first_position():
    # rows set apart from the ranked ones: a second call, past the last position
    apart = strip_positions(_DF.iloc[[0]], values=_VALUES, start=4.5)
    assert apart["position"].tolist() == [4.5]
    assert apart["span_lo"].tolist() == [0.5]
    assert apart["span_hi"].tolist() == [0.7]


def test_the_ranking_column_need_not_be_one_of_the_values():
    out = strip_positions(_DF, values=["p", "q"], by="r")
    assert out["unit"].tolist() == ["d", "b", "a", "c"]
    assert out["span_hi"].tolist() == [0.4, 0.2, 0.7, 0.9]  # r is not in the span


def test_one_value_column_given_by_name():
    out = strip_positions(_DF, values="p", by="score")
    assert out["span_lo"].tolist() == out["p"].tolist() == out["span_hi"].tolist()


def test_a_value_a_row_lacks_is_left_out_of_its_span():
    holes = _DF.assign(p=[np.nan, 0.2, 0.9, np.nan], q=[0.7, 0.1, 0.6, np.nan])
    holes.loc[13, "r"] = np.nan  # unit d has none of the values
    out = strip_positions(holes, values=_VALUES, by="score").set_index("unit")
    assert (out.loc["a", "span_lo"], out.loc["a", "span_hi"]) == (0.6, 0.7)
    assert np.isnan(out.loc["d", "span_lo"])
    assert np.isnan(out.loc["d", "span_hi"])
    assert out.loc["d", "position"] == 1.0  # the row keeps its position, without a span


def test_a_row_without_a_value_to_rank_by_raises():
    holes = _DF.assign(score=[0.6, np.nan, 0.8, np.nan])
    with pytest.raises(ValueError, match=r"2 row\(s\) have no value in \['score'\]"):
        strip_positions(holes, values=_VALUES, by="score")
    # the same rows are placed when nothing is ranked
    assert len(strip_positions(holes, values=_VALUES)) == 4


def test_no_value_column_raises():
    with pytest.raises(ValueError, match="values names no column"):
        strip_positions(_DF, values=[], by="score")


def test_the_frame_given_is_not_changed():
    before = _DF.copy()
    strip_positions(_DF, values=_VALUES, by="score")
    pd.testing.assert_frame_equal(_DF, before)


def test_no_rows_give_no_rows():
    out = strip_positions(_DF.iloc[:0], values=_VALUES, by="score")
    assert len(out) == 0
    assert {"position", "span_lo", "span_hi"} <= set(out.columns)
