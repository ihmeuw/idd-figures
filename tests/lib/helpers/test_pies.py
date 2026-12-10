"""Unit tests for pie_wedges."""

import pandas as pd
import pytest

from idd_figures.lib.helpers.pies import pie_wedges

_DF = pd.DataFrame(
    {
        "slot": [0.0, 0.0, 0.0, 1.0, 1.0, 1.0],
        "part": ["a", "b", "c", "a", "b", "c"],
        "share": [1.0, 1.0, 2.0, 0.0, 0.0, 0.0],
        "level": [0.5, 1.0, 0.25, 1.0, 0.5, 0.5],
        "total": [4.0, 4.0, 4.0, 1.0, 1.0, 1.0],
    }
)
_KW = {"x": "slot", "hue": "part"}
_FIRST = _DF[_DF["slot"] == 0.0]


def test_wedges_sweep_their_share_clockwise_from_the_top():
    wedges = pie_wedges(_FIRST, angle="share", **_KW)
    added = ["start", "sweep", "end", "size", "wedge_s", "full_s"]
    assert list(wedges.columns) == [*_DF.columns, *added]
    assert wedges["part"].tolist() == ["a", "b", "c"]
    assert wedges["sweep"].tolist() == [90.0, 90.0, 180.0]
    assert wedges["start"].tolist() == [90.0, 0.0, -90.0]  # a from 12 o'clock, b from 3, c from 6
    assert wedges["end"].tolist() == [0.0, -90.0, -270.0]  # where each wedge stops
    assert wedges["size"].tolist() == [1.0, 1.0, 1.0]


def test_no_angle_column_and_a_zero_sum_both_give_equal_sweeps():
    equal = pie_wedges(_DF, **_KW)
    assert equal["sweep"].tolist() == [120.0] * 6
    assert equal["start"].tolist() == [90.0, -30.0, -150.0] * 2
    zero = pie_wedges(_DF[_DF["slot"] == 1.0], angle="share", **_KW)
    assert zero["sweep"].tolist() == [120.0] * 3


def test_a_missing_angle_counts_as_zero():
    rows = _FIRST.assign(share=[1.0, None, 1.0])
    assert pie_wedges(rows, angle="share", **_KW)["sweep"].tolist() == [180.0, 0.0, 180.0]


def test_start_angle_turns_the_pie():
    wedges = pie_wedges(_FIRST, angle="share", start_angle=0.0, **_KW)
    assert wedges["start"].tolist() == [0.0, -90.0, -180.0]


def test_radius_column_sizes_each_wedge_by_radius_or_by_area():
    by_radius = pie_wedges(_FIRST, radius="level", **_KW)
    assert by_radius["size"].tolist() == [0.5, 1.0, 0.25]
    by_area = pie_wedges(_FIRST, radius="level", scale="area", **_KW)
    assert by_area["size"].tolist() == pytest.approx([0.5**0.5, 1.0, 0.5])


def test_a_value_per_pie_sizes_whole_pies_against_full_value():
    largest = pie_wedges(_DF, radius="total", **_KW)  # full value: the largest, 4
    assert largest["size"].tolist() == [1.0] * 3 + [0.25] * 3
    stated = pie_wedges(_DF, radius="total", full_value=8.0, **_KW)
    assert stated["size"].tolist() == [0.5] * 3 + [0.125] * 3


def test_hue_order_picks_and_orders_the_wedges():
    wedges = pie_wedges(_FIRST, hue_order=["c", "a"], **_KW)
    assert wedges["part"].tolist() == ["c", "a"]
    assert wedges["sweep"].tolist() == [180.0, 180.0]
    assert wedges["start"].tolist() == [90.0, -90.0]


def test_without_hue_order_the_wedges_follow_the_first_appearance_in_the_rows():
    wedges = pie_wedges(_FIRST.iloc[::-1], angle="share", **_KW)
    assert wedges["part"].tolist() == ["c", "b", "a"]
    assert wedges["start"].tolist() == [90.0, -90.0, -180.0]


def test_pies_are_the_rows_that_share_x_and_y_in_order_of_first_appearance():
    rows = _DF.assign(height=[5.0, 5.0, 6.0, 7.0, 7.0, 7.0])
    wedges = pie_wedges(rows, y="height", **_KW)
    assert wedges["sweep"].tolist() == [180.0, 180.0, 360.0, 120.0, 120.0, 120.0]
    assert wedges[["slot", "height"]].drop_duplicates().to_numpy().tolist() == [
        [0.0, 5.0],
        [0.0, 6.0],
        [1.0, 7.0],
    ]


def test_an_unknown_scale_raises():
    with pytest.raises(ValueError, match="scale must be one of"):
        pie_wedges(_DF, scale="diameter", **_KW)


def test_no_rows_give_no_wedges():
    wedges = pie_wedges(_DF.iloc[:0], **_KW)
    assert len(wedges) == 0
    assert {"start", "sweep", "end", "size", "wedge_s", "full_s"} <= set(wedges.columns)


def test_a_wedge_ends_where_the_next_one_of_its_pie_begins():
    wedges = pie_wedges(_FIRST, angle="share", start_angle=0.0, **_KW)
    assert wedges["end"].tolist() == [-90.0, -180.0, -360.0]
    assert wedges["end"].tolist()[:-1] == wedges["start"].tolist()[1:]


def test_the_marker_sizes_are_the_radius_in_points_squared():
    full = pie_wedges(_FIRST, **_KW)  # the default full radius: 20 points
    assert full["wedge_s"].tolist() == [400.0] * 3
    assert full["full_s"].tolist() == [400.0] * 3
    sized = pie_wedges(_FIRST, radius="level", max_radius=10.0, **_KW)
    assert sized["size"].tolist() == [0.5, 1.0, 0.25]  # the fraction of the full radius
    assert sized["wedge_s"].tolist() == [25.0, 100.0, 6.25]  # (10 x 0.5)^2, 10^2, (10 x 0.25)^2
    assert sized["full_s"].tolist() == [100.0] * 3  # the size a ring is drawn at
