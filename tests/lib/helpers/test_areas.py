"""Unit tests for the area helper: the running sum that stacks the bands."""

import numpy as np
import pandas as pd
import pytest

from idd_figures.lib.helpers.areas import stack_bands

_DF = pd.DataFrame(
    {
        "year": [2000, 2001, 2002] * 3,
        "part": ["a"] * 3 + ["b"] * 3 + ["c"] * 3,
        "share": [1.0, 2.0, 3.0, 2.0, 2.0, 2.0, 0.5, 0.0, 1.5],
        "note": list("abcdefghi"),
    }
)
_KW = {"x": "year", "value": "share", "hue": "part"}


def _band(bands, part):
    rows = bands[bands["part"] == part]
    return list(zip(rows["year"], rows["bottom"], rows["top"], strict=True))


def test_bands_stack_from_zero_in_the_series_order():
    bands = stack_bands(_DF, **_KW)
    assert _band(bands, "a") == [(2000, 0.0, 1.0), (2001, 0.0, 2.0), (2002, 0.0, 3.0)]
    assert _band(bands, "b") == [(2000, 1.0, 3.0), (2001, 2.0, 4.0), (2002, 3.0, 5.0)]
    assert _band(bands, "c") == [(2000, 3.0, 3.5), (2001, 4.0, 4.0), (2002, 5.0, 6.5)]
    assert list(bands["note"]) == list("abcdefghi")  # the other columns come along
    assert "bottom" not in _DF.columns  # a copy


def test_hue_order_sets_the_stack_and_leaves_out_what_is_not_listed():
    bands = stack_bands(_DF, hue_order=["b", "a"], **_KW)
    assert list(dict.fromkeys(bands["part"])) == ["b", "a"]
    assert _band(bands, "b")[0] == (2000, 0.0, 2.0)
    assert _band(bands, "a")[0] == (2000, 2.0, 3.0)


def test_without_hue_order_the_stack_follows_the_first_appearance_in_the_rows():
    bands = stack_bands(_DF.iloc[::-1], **_KW)  # c first, then b, then a
    assert list(dict.fromkeys(bands["part"])) == ["c", "b", "a"]
    assert _band(bands, "c")[0] == (2000, 0.0, 0.5)  # c stands on zero
    assert _band(bands, "a")[0] == (2000, 2.5, 3.5)  # a is on top


def test_the_rows_come_back_series_by_series_each_in_the_order_of_x():
    shuffled = _DF.sample(frac=1, random_state=4)
    bands = stack_bands(shuffled, hue_order=["a", "b", "c"], **_KW)
    assert list(bands["part"]) == ["a"] * 3 + ["b"] * 3 + ["c"] * 3
    assert list(bands["year"]) == [2000, 2001, 2002] * 3
    expected = stack_bands(_DF, **_KW)
    assert np.allclose(bands["top"].to_numpy(), expected["top"].to_numpy())


def test_a_hole_or_a_repeat_in_the_stack_raises():
    with pytest.raises(ValueError, match=r"series 'a' has 0 rows at year=.*2001"):
        stack_bands(_DF.drop(index=1), **_KW)
    with pytest.raises(ValueError, match="series 'b' has 2 rows"):
        stack_bands(pd.concat([_DF, _DF.iloc[[4]]]), **_KW)


def test_a_negative_or_missing_height_raises():
    with pytest.raises(ValueError, match="missing or negative"):
        stack_bands(_DF.assign(share=_DF["share"] - 1.0), **_KW)
    with pytest.raises(ValueError, match="missing or negative"):
        stack_bands(_DF.assign(share=_DF["share"].where(_DF.index != 3)), **_KW)


def test_dates_on_x_stack():
    dated = _DF.assign(year=pd.to_datetime(_DF["year"].astype(str)))
    bands = stack_bands(dated, **_KW)
    assert list(bands["top"])[:3] == [1.0, 2.0, 3.0]


def test_by_stacks_each_group_separately():
    two = pd.concat([_DF.assign(panel="left"), _DF.assign(panel="right", share=_DF["share"] * 2)])
    bands = stack_bands(two, by="panel", **_KW)
    left, right = bands[bands["panel"] == "left"], bands[bands["panel"] == "right"]
    assert _band(left, "b")[0] == (2000, 1.0, 3.0)
    assert _band(right, "b")[0] == (2000, 2.0, 6.0)
    with pytest.raises(ValueError, match="by="):
        stack_bands(two, **_KW)  # two rows per series and x without the grouping


def test_by_on_a_frame_without_rows_is_a_frame_without_rows():
    empty = stack_bands(_DF.assign(panel="p").iloc[:0], by="panel", **_KW)
    assert len(empty) == 0
    assert {"bottom", "top"} <= set(empty.columns)
