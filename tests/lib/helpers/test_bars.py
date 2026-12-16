"""Unit tests for the bar helpers: where each bar goes."""

import numpy as np
import pandas as pd
import pytest

from idd_figures.lib.helpers.bars import bar_positions, range_bar_positions, range_dot_positions

_PARTS = pd.DataFrame(
    {
        "country": ["A", "A", "A", "B", "B", "B"],
        "part": ["x", "y", "z", "x", "y", "z"],
        "value": [1.0, 2.0, -0.5, 3.0, -1.0, 0.5],
        "lo": [-0.2, -0.5, -0.2, -0.5, -0.2, -0.1],
        "hi": [0.2, 0.5, 0.2, 0.5, 0.2, 0.1],
    }
)
_KW = {"x": "country", "value": "value", "hue": "part"}


def _placed(bars, columns=("position", "start", "width")):
    """{(country, part): (position, start, width)} of the rows that are drawn."""
    return {
        (row.country, row.part): tuple(getattr(row, name) for name in columns)
        for row in bars.itertuples()
    }


def test_stacked_bars_pile_positive_values_up_and_negative_values_down():
    placed = _placed(bar_positions(_PARTS, **_KW))
    # A: x 0..1, y 1..3, z 0..-0.5; B: x 0..3, y 0..-1, z 3..3.5
    assert placed == {
        ("A", "x"): (0.0, 0.0, 0.8),
        ("A", "y"): (0.0, 1.0, 0.8),
        ("A", "z"): (0.0, 0.0, 0.8),
        ("B", "x"): (1.0, 0.0, 0.8),
        ("B", "y"): (1.0, 0.0, 0.8),
        ("B", "z"): (1.0, 3.0, 0.8),
    }


def test_grouped_bars_sit_side_by_side_from_the_base():
    placed = _placed(bar_positions(_PARTS, arrangement="grouped", width=0.6, **_KW))
    assert all(start == 0.0 for _, start, _ in placed.values())
    assert all(width == pytest.approx(0.2) for _, _, width in placed.values())
    assert [placed["A", part][0] for part in "xyz"] == pytest.approx([-0.2, 0.0, 0.2])
    assert [placed["B", part][0] for part in "xyz"] == pytest.approx([0.8, 1.0, 1.2])


def test_orders_choose_and_arrange_what_is_placed():
    bars = bar_positions(_PARTS, x_order=["B", "A", "C"], hue_order=["z", "x"], **_KW)
    placed = _placed(bars)
    # y is not listed; B is slot 0, A slot 1; z is first, so x stacks on it where both are positive
    assert placed == {
        ("B", "z"): (0.0, 0.0, 0.8),
        ("A", "z"): (1.0, 0.0, 0.8),
        ("B", "x"): (0.0, 0.5, 0.8),
        ("A", "x"): (1.0, 0.0, 0.8),
    }
    # drawing order: series by series, each in the order of its slots
    assert list(zip(bars["part"], bars["country"], strict=True)) == [
        ("z", "B"), ("z", "A"), ("x", "B"), ("x", "A"),
    ]  # fmt: skip


def test_default_orders_are_first_appearance_for_x_and_for_hue():
    bars = bar_positions(_PARTS.iloc[::-1], **_KW)  # B before A, z before x
    assert list(dict.fromkeys(bars["part"])) == ["z", "y", "x"]
    placed = _placed(bars)
    assert placed["B", "z"][0] == 0.0
    assert placed["A", "z"][0] == 1.0
    assert placed["B", "x"][1] == 0.5  # x stacks on z in B


def test_without_hue_every_row_is_one_bar_in_its_slot():
    df = pd.DataFrame({"name": ["a", "b", "c"], "v": [1.0, np.nan, 3.0]})
    bars = bar_positions(df, x="name", value="v")
    assert bars["position"].tolist() == [0.0, 1.0, 2.0]
    assert bars["start"].tolist() == [0.0, 0.0, 0.0]
    assert len(bars) == 3  # the row with a missing value is kept (the painter draws no bar)


def test_a_missing_value_counts_as_zero_in_its_stack():
    holed = _PARTS.assign(value=_PARTS["value"].where(_PARTS.index != 0))  # (A, x) is missing
    placed = _placed(bar_positions(holed, **_KW))
    assert placed["A", "y"][1] == 0.0  # y starts from the base, x adding nothing
    assert placed["B", "z"][1] == 3.0


def test_base_names_where_each_bar_starts_and_stacks_go_on_from_it():
    steps = pd.DataFrame({"label": ["start", "gain", "loss"], "value": [5.0, 2.0, -3.0]})
    steps["base"] = steps["value"].cumsum() - steps["value"]
    bars = bar_positions(steps, x="label", value="value", base="base")
    assert bars["start"].tolist() == [0.0, 5.0, 7.0]
    assert bars["position"].tolist() == [0.0, 1.0, 2.0]


def test_width_and_offset_put_two_stacks_in_each_slot():
    left = bar_positions(_PARTS, hue_order=["x"], width=0.4, offset=-0.2, **_KW)
    right = bar_positions(_PARTS, hue_order=["x"], width=0.4, offset=0.2, **_KW)
    assert left["position"].tolist() == pytest.approx([-0.2, 0.8])
    assert right["position"].tolist() == pytest.approx([0.2, 1.2])
    assert left["width"].tolist() == [0.4, 0.4]


def test_interval_ends_are_measured_from_where_the_bar_starts():
    bars = bar_positions(_PARTS, hue_order=["x", "y"], interval=("lo", "hi"), **_KW)
    ends = _placed(bars, ("start", "interval_lo", "interval_hi"))
    assert ends["A", "x"] == pytest.approx((0.0, -0.2, 0.2))
    assert ends["A", "y"] == pytest.approx((1.0, 0.5, 1.5))  # y stacks on x in A
    assert ends["B", "y"] == pytest.approx((0.0, -0.2, 0.2))  # and hangs from zero in B
    assert "interval_lo" not in bar_positions(_PARTS, **_KW).columns


def test_by_places_each_group_separately_with_its_own_slots():
    two = pd.concat(
        [_PARTS.assign(panel="left"), _PARTS[_PARTS["country"] == "B"].assign(panel="right")]
    )
    bars = bar_positions(two, by="panel", **_KW)
    right = bars[bars["panel"] == "right"]
    assert right["position"].tolist() == [0.0, 0.0, 0.0]  # B is the first slot of its panel
    assert _placed(bars[bars["panel"] == "left"]) == _placed(bar_positions(_PARTS, **_KW))
    assert list(dict.fromkeys(bars["panel"])) == ["left", "right"]  # group by group
    with pytest.raises(ValueError, match="by="):
        bar_positions(two, **_KW)  # B's bars twice without the grouping


def test_two_rows_for_one_bar_raise():
    df = pd.concat([_PARTS, _PARTS.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="more than one row of 'x' for 'A'"):
        bar_positions(df, **_KW)
    with pytest.raises(ValueError, match="more than one row for 'A'"):
        bar_positions(_PARTS, x="country", value="value")


def test_an_unknown_arrangement_raises():
    with pytest.raises(ValueError, match="arrangement must be one of"):
        bar_positions(_PARTS, arrangement="dodged", **_KW)


def test_the_input_is_left_alone_and_the_other_columns_come_along():
    before = _PARTS.copy()
    bars = bar_positions(_PARTS, **_KW)
    assert _PARTS.equals(before)
    assert {"lo", "hi", "country", "part", "value"} <= set(bars.columns)


# ---------------------------------------------------------------------------
# range bars
# ---------------------------------------------------------------------------

_STATS = pd.DataFrame(
    {
        "gid": [1, 1, 2, 2],
        "arm": ["control", "treated", "control", "treated"],
        "med": [2.0, 3.0, 3.0, 6.0],
    }
)
_VALUES = pd.DataFrame(
    {
        "gid": [2, 1, 1, 1, 2, 2],
        "arm": ["treated", "control", "treated", "treated", "control", "control"],
        "value": [6.0, 2.0, 3.0, 4.0, 2.5, 3.5],
    }
)
_PLACE = {"group_col": "gid", "years": ("control", "treated"), "pair_col": "arm"}


def test_each_group_has_a_position_and_its_two_bars_sit_to_either_side():
    bars = range_bar_positions(_STATS, **_PLACE)
    assert bars["position"].tolist() == pytest.approx([-0.21, 0.21, 0.79, 1.21])
    assert bars["med"].tolist() == [2.0, 3.0, 3.0, 6.0]
    assert "position" not in _STATS.columns


def test_each_bar_has_the_two_ends_of_its_mean_tick_half_a_width_to_either_side():
    bars = range_bar_positions(_STATS, **_PLACE)  # the default width: 0.38
    assert bars["tick_left"].tolist() == pytest.approx([-0.40, 0.02, 0.60, 1.02])
    assert bars["tick_right"].tolist() == pytest.approx([-0.02, 0.40, 0.98, 1.40])
    wide = range_bar_positions(_STATS, bar_width=0.2, pair_offset=0.25, **_PLACE)
    assert wide["tick_left"].tolist() == pytest.approx([-0.35, 0.15, 0.65, 1.15])
    assert wide["tick_right"].tolist() == pytest.approx([-0.15, 0.35, 0.85, 1.35])
    # a dot has a position only: the tick belongs to the bar
    dots = range_dot_positions(_VALUES, **_PLACE)
    assert "position" in dots.columns
    assert not {"tick_left", "tick_right"} & set(dots.columns)


def test_pair_offset_and_bar_width_set_the_distance_from_the_groups_position():
    assert range_bar_positions(_STATS, pair_offset=0.1, **_PLACE)["position"].tolist() == (
        pytest.approx([-0.1, 0.1, 0.9, 1.1])
    )
    assert range_bar_positions(_STATS, bar_width=0.2, **_PLACE)["position"].tolist() == (
        pytest.approx([-0.12, 0.12, 0.88, 1.12])
    )


@pytest.mark.parametrize("years", ["treated", ("treated",), ["treated"]])
def test_one_value_for_years_puts_one_bar_on_each_groups_position(years):
    place = {"group_col": "gid", "years": years, "pair_col": "arm"}
    bars = range_bar_positions(_STATS, **place)
    assert bars["arm"].tolist() == ["treated", "treated"]
    assert bars["position"].tolist() == [0.0, 1.0]
    assert bars["position"].dtype == "float64"
    assert bars["tick_left"].tolist() == pytest.approx([-0.19, 0.81])
    assert bars["tick_right"].tolist() == pytest.approx([0.19, 1.19])
    # the offset is a pair's: it does not move a bar that is alone
    assert range_bar_positions(_STATS, pair_offset=0.3, **place)["position"].tolist() == [0.0, 1.0]
    dots = range_dot_positions(_VALUES, group_order=[1, 2], **place)
    assert dots["value"].tolist() == [3.0, 4.0, 6.0]
    assert (np.abs(dots["position"].to_numpy() - [0.0, 0.0, 1.0]) <= 0.5 * 0.38 * 0.7).all()


def test_years_is_one_value_or_a_pair():
    for wrong in ((), (1, 2, 3)):
        with pytest.raises(ValueError, match="one value or a pair"):
            range_bar_positions(_STATS, group_col="gid", years=wrong, pair_col="arm")


def test_the_groups_run_in_the_rows_order_or_in_group_order():
    backwards = range_bar_positions(_STATS.iloc[::-1], **_PLACE)  # group 2 appears first
    assert backwards["gid"].tolist() == [2, 2, 1, 1]
    assert backwards["arm"].tolist() == ["control", "treated"] * 2  # first of years first
    assert backwards["position"].tolist() == pytest.approx([-0.21, 0.21, 0.79, 1.21])
    ordered = range_bar_positions(_STATS, group_order=[2, 1], **_PLACE)
    assert ordered["gid"].tolist() == [2, 2, 1, 1]


def test_an_unlisted_group_or_pair_value_is_left_out_and_an_empty_group_keeps_its_place():
    only = range_bar_positions(_STATS, group_order=[7, 2], **_PLACE)
    assert only["gid"].tolist() == [2, 2]
    assert only["position"].tolist() == pytest.approx([0.79, 1.21])  # 7 holds position 0, empty
    third = pd.concat([_STATS, _STATS.iloc[[0]].assign(arm="other")])
    assert len(range_bar_positions(third, **_PLACE)) == 4


def test_the_dots_sit_at_their_bar_plus_seeded_noise_within_the_spread():
    # the unit values list group 2 first: they are given the order the bars were placed in
    place = {**_PLACE, "group_order": [1, 2], "bar_width": 0.4}
    dots = range_dot_positions(_VALUES, **place)
    bars = range_bar_positions(_VALUES, **place)
    assert dots["value"].tolist() == bars["value"].tolist() == [2.0, 3.0, 4.0, 2.5, 3.5, 6.0]
    moved = dots["position"].to_numpy() - bars["position"].to_numpy()
    assert (np.abs(moved) <= 0.5 * 0.4 * 0.7).all()  # spread: 0.7 of the bar's width
    assert len(set(moved.round(12))) == len(moved)  # each dot has its own draw
    again = range_dot_positions(_VALUES, **place)
    assert again["position"].tolist() == dots["position"].tolist()  # the seed fixes it
    other = range_dot_positions(_VALUES, seed=1, **place)
    assert other["position"].tolist() != dots["position"].tolist()


def test_a_spread_of_zero_leaves_the_dots_on_their_bar():
    dots = range_dot_positions(_VALUES, spread=0.0, **_PLACE)
    assert dots["position"].tolist() == range_bar_positions(_VALUES, **_PLACE)["position"].tolist()
