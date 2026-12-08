"""Unit tests for bars_panel and for range_bars_panel's options (its base behaviour is in test_painters)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import LineCollection, PathCollection

from idd_figures.lib.painters.bars import bars_panel, range_bars_panel

_STATS = pd.DataFrame(
    {
        "gid": [1, 1, 2, 2],
        "arm": ["control", "treated", "control", "treated"],
        "lo": [1.0, 2.0, 2.0, 3.0],
        "hi": [3.0, 5.0, 4.0, 9.0],
        "med": [2.0, 3.0, 3.0, 6.0],
        "mean": [2.0, 4.0, 3.0, 5.0],
        "label": ["one", "one", "two", "two"],
    }
)
_VALUES = pd.DataFrame(
    {
        "gid": [1, 1, 1, 2, 2, 2],
        "arm": ["control", "treated", "treated", "control", "control", "treated"],
        "value": [2.0, 3.0, 4.0, 2.5, 3.5, 6.0],
    }
)
_KW = {"group_col": "gid", "years": ("control", "treated"), "pair_col": "arm"}


def test_pair_col_names_the_column_that_tells_the_two_bars_apart():
    fig, ax = plt.subplots()
    out = range_bars_panel(ax, _STATS, values_df=_VALUES, **_KW)
    assert out is ax
    # two groups x two bars: one range line each
    assert len(ax.lines) == 4
    assert [t.get_text() for t in ax.get_xticklabels()] == ["1", "2"]  # as the rows list them
    plt.close(fig)


def test_the_groups_run_in_the_rows_order_and_nothing_is_ranked():
    # group 2 has the larger treated median (6 against 3): listed first, it is drawn first
    fig, ax = plt.subplots()
    range_bars_panel(ax, _STATS.iloc[::-1], **_KW)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["2", "1"]
    plt.close(fig)


def test_group_order_orders_the_groups_leaves_out_the_unlisted_and_refuses_the_unknown():
    fig, ax = plt.subplots()
    range_bars_panel(ax, _STATS, group_order=[2, 1], **_KW)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["2", "1"]
    plt.close(fig)
    fig, ax = plt.subplots()
    range_bars_panel(ax, _STATS, group_order=[2], **_KW)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["2"]
    assert len(ax.lines) == 2  # one group's two range lines
    with pytest.raises(ValueError, match=r"no rows for: \[7\]"):
        range_bars_panel(ax, _STATS, group_order=[2, 7], **_KW)
    plt.close(fig)


def test_a_caller_sorts_by_region_then_size_and_color_by_colours_each_region():
    stats = pd.DataFrame(
        {
            "gid": [1, 1, 2, 2, 3, 3],
            "arm": ["control", "treated"] * 3,
            "lo": 1.0,
            "hi": 9.0,
            "med": [2.0, 5.0, 2.0, 7.0, 2.0, 3.0],
            "mean": 4.0,
            "region": ["south", "south", "north", "north", "south", "south"],
        }
    )
    end = stats[stats["arm"] == "treated"].sort_values(["region", "med"], ascending=[True, False])
    fig, ax = plt.subplots()
    range_bars_panel(
        ax,
        stats,
        group_order=end["gid"].tolist(),
        color_by="region",
        colors={"north": "red", "south": "blue"},
        **_KW,
    )
    assert [t.get_text() for t in ax.get_xticklabels()] == ["2", "1", "3"]  # north, then south
    treated = [line.get_color() for line in ax.lines[1::2]]  # each group's second bar
    assert treated == ["red", "blue", "blue"]
    plt.close(fig)


def test_a_frame_without_the_name_column_is_labelled_by_group_id():
    # before pair_col/name_col were options, a frame without "group_name" raised a KeyError
    fig, ax = plt.subplots()
    range_bars_panel(ax, _STATS, **_KW)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["1", "2"]
    plt.close(fig)


def test_name_col_names_the_ticks_and_the_painter_styles_none_of_them():
    fig, (plain, drawn) = plt.subplots(1, 2)
    plain.set_xticks([0, 1], ["a", "b"])
    range_bars_panel(drawn, _STATS, name_col="label", **_KW)
    ticks = drawn.get_xticklabels()
    assert [t.get_text() for t in ticks] == ["one", "two"]
    assert list(drawn.get_xticks()) == [0, 1]
    untouched = plain.get_xticklabels()[0]
    assert ticks[0].get_rotation() == untouched.get_rotation() == 0
    assert ticks[0].get_fontsize() == untouched.get_fontsize()
    plt.close(fig)


def test_the_painter_sets_no_limit_and_no_scale():
    fig, (linear, log2) = plt.subplots(1, 2)
    log2.set_yscale("log", base=2)  # whoever makes the Axes sets its scale
    for ax in (linear, log2):
        range_bars_panel(ax, _STATS, values_df=_VALUES, **_KW)
        assert ax.get_autoscalex_on()
        assert ax.get_autoscaley_on()
    assert linear.get_yscale() == "linear"
    assert linear.get_ylim()[0] > 0  # the y-axis is not pulled down to 0
    assert log2.get_yscale() == "log"
    plt.close(fig)


def test_the_values_are_drawn_as_given_and_relative_is_not_an_option():
    fig, ax = plt.subplots()
    range_bars_panel(ax, _STATS, **_KW)
    ends = [tuple(line.get_ydata()) for line in ax.lines]
    assert ends == [(1.0, 3.0), (2.0, 5.0), (2.0, 4.0), (3.0, 9.0)]  # lo to hi, undivided
    with pytest.raises(TypeError, match="relative"):
        range_bars_panel(ax, _STATS, **{**_KW, "relative": True})
    plt.close(fig)


def test_bar_styles_reach_the_marks():
    fig, ax = plt.subplots()
    range_bars_panel(
        ax,
        _STATS,
        values_df=_VALUES,
        bar_lw=3.0,
        mean_lw=1.0,
        med_s=50,
        dot_s=9,
        dot_alpha=0.5,
        pair_offset=0.1,
        **_KW,
    )
    assert all(line.get_linewidth() == 3.0 for line in ax.lines)
    # each bar sits pair_offset from its group's tick
    assert [line.get_xdata()[0] for line in ax.lines] == pytest.approx([-0.1, 0.1, 0.9, 1.1])
    ticks = [c for c in ax.collections if isinstance(c, LineCollection)]  # the mean ticks
    points = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert len(ticks) == 4
    assert all(np.allclose(c.get_linewidth(), 1.0) for c in ticks)
    sizes = sorted({float(c.get_sizes()[0]) for c in points})
    assert sizes == [9.0, 50.0]  # the unit dots and the median diamonds
    dots = next(c for c in points if c.get_sizes()[0] == 9)
    assert dots.get_alpha() == 0.5
    plt.close(fig)


def test_ylabel_labels_the_y_axis_and_none_leaves_it_bare():
    fig, (named, bare) = plt.subplots(1, 2)
    range_bars_panel(named, _STATS, ylabel="years", **_KW)
    range_bars_panel(bare, _STATS, **_KW)
    assert named.get_ylabel() == "years"
    assert bare.get_ylabel() == ""
    plt.close(fig)


# ---------------------------------------------------------------------------
# bars_panel
# ---------------------------------------------------------------------------

_PARTS = pd.DataFrame(
    {
        "country": ["A", "A", "A", "B", "B", "B"],
        "part": ["x", "y", "z", "x", "y", "z"],
        "value": [1.0, 2.0, -0.5, 3.0, -1.0, 0.5],
        "lo": [0.8, 1.5, -0.7, 2.5, -1.2, 0.4],
        "hi": [1.2, 2.5, -0.3, 3.5, -0.8, 0.6],
    }
)
_BARS = {"x": "country", "value": "value", "hue": "part"}


def _boxes(ax):
    """(x, y, width, height) of every bar, one list per series, in drawing order."""
    return [
        [(r.get_x(), r.get_y(), r.get_width(), r.get_height()) for r in container.patches]
        for container in ax.containers
    ]


def test_stacked_bars_pile_positive_values_up_and_negative_values_down():
    fig, ax = plt.subplots()
    assert bars_panel(ax, _PARTS, **_BARS) is ax
    x_bars, y_bars, z_bars = _boxes(ax)
    # A: x 0..1, y 1..3, z 0..-0.5; B: x 0..3, y 0..-1, z 3..3.5
    assert [(b[1], b[3]) for b in x_bars] == [(0.0, 1.0), (0.0, 3.0)]
    assert [(b[1], b[3]) for b in y_bars] == [(1.0, 2.0), (0.0, -1.0)]
    assert [(b[1], b[3]) for b in z_bars] == [(0.0, -0.5), (3.0, 0.5)]
    # every bar fills the slot's width and is centred on the slot
    assert all(b[2] == pytest.approx(0.8) for b in x_bars + y_bars + z_bars)
    assert [b[0] + b[2] / 2 for b in x_bars] == pytest.approx([0.0, 1.0])
    assert [t.get_text() for t in ax.get_xticklabels()] == ["A", "B"]
    assert list(ax.get_xticks()) == [0, 1]
    plt.close(fig)


def test_grouped_bars_sit_side_by_side_from_the_base():
    fig, ax = plt.subplots()
    bars_panel(ax, _PARTS, arrangement="grouped", width=0.6, **_BARS)
    x_bars, y_bars, z_bars = _boxes(ax)
    assert all(b[1] == 0.0 for b in x_bars + y_bars + z_bars)
    assert all(b[2] == pytest.approx(0.2) for b in x_bars + y_bars + z_bars)
    centres = [[b[0] + b[2] / 2 for b in bars] for bars in (x_bars, y_bars, z_bars)]
    assert centres[0] == pytest.approx([-0.2, 0.8])
    assert centres[1] == pytest.approx([0.0, 1.0])
    assert centres[2] == pytest.approx([0.2, 1.2])
    plt.close(fig)


def test_horizontal_bars_run_along_x_with_the_categories_on_y():
    fig, ax = plt.subplots()
    bars_panel(ax, _PARTS, horizontal=True, **_BARS)
    x_bars, y_bars, _ = _boxes(ax)
    # (x, y, width, height): the value is the width, the stack start is x
    assert [(b[0], b[2]) for b in y_bars] == [(1.0, 2.0), (0.0, -1.0)]
    assert [b[1] + b[3] / 2 for b in x_bars] == pytest.approx([0.0, 1.0])
    assert [t.get_text() for t in ax.get_yticklabels()] == ["A", "B"]
    assert not [t.get_text() for t in ax.get_xticklabels() if t.get_text() in ("A", "B")]
    plt.close(fig)


def test_orders_choose_and_arrange_what_is_drawn():
    fig, ax = plt.subplots()
    bars_panel(ax, _PARTS, x_order=["B", "A", "C"], hue_order=["z", "x"], **_BARS)
    z_bars, x_bars = _boxes(ax)  # y is not listed: not drawn
    assert [t.get_text() for t in ax.get_xticklabels()] == ["B", "A", "C"]
    # B is slot 0, A slot 1, the empty C slot has no bar; z is drawn first, so x stacks on it
    assert [(round(b[0] + b[2] / 2, 6), b[1], b[3]) for b in z_bars] == [
        (0.0, 0.0, 0.5),
        (1.0, 0.0, -0.5),
    ]
    assert [(round(b[0] + b[2] / 2, 6), b[1], b[3]) for b in x_bars] == [
        (0.0, 0.5, 3.0),
        (1.0, 0.0, 1.0),
    ]
    plt.close(fig)


def test_default_orders_are_first_appearance_for_x_and_for_hue():
    df = _PARTS.iloc[::-1]  # B before A, z before x
    fig, ax = plt.subplots()
    bars_panel(ax, df, **_BARS)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["B", "A"]
    assert [c.get_label() for c in ax.containers] == ["z", "y", "x"]
    plt.close(fig)


def test_colors_and_labels_are_per_series_and_reach_the_legend():
    fig, ax = plt.subplots()
    bars_panel(
        ax,
        _PARTS,
        colors={"x": "red", "y": "blue", "z": "green"},
        labels={"x": "first", "z": "_nolegend_"},
        edgecolor="white",
        linewidth=0.3,
        alpha=0.5,
        zorder=4,
        **_BARS,
    )
    faces = [container.patches[0].get_facecolor() for container in ax.containers]
    assert faces[0] == (1.0, 0.0, 0.0, 0.5)
    assert faces[1] == (0.0, 0.0, 1.0, 0.5)
    assert ax.containers[0].patches[0].get_edgecolor() == (1.0, 1.0, 1.0, 0.5)
    assert ax.containers[0].patches[0].get_linewidth() == 0.3
    assert ax.containers[0].patches[0].get_zorder() == 4
    _, legend_labels = ax.get_legend_handles_labels()
    assert legend_labels == ["first", "y"]
    plt.close(fig)


def test_bars_without_hue_are_one_series_in_one_colour():
    df = pd.DataFrame({"name": ["a", "b", "c"], "v": [1.0, np.nan, 3.0]})
    fig, ax = plt.subplots()
    bars_panel(ax, df, x="name", value="v", colors="0.3", labels="all")
    (bars,) = _boxes(ax)
    assert [(round(b[0] + b[2] / 2, 6), b[3]) for b in bars] == [(0.0, 1.0), (2.0, 3.0)]  # no b bar
    assert ax.containers[0].get_label() == "all"
    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b", "c"]
    plt.close(fig)


def test_a_waterfall_is_bars_with_a_base_column():
    steps = pd.DataFrame({"label": ["start", "gain", "loss"], "value": [5.0, 2.0, -3.0]})
    # the caller's three lines: where each step starts, its sign, and the total from zero
    steps["base"] = steps["value"].cumsum() - steps["value"]
    steps["kind"] = np.where(steps["value"] < 0, "negative", "positive")
    total = {"label": "total", "value": steps["value"].sum(), "base": 0.0, "kind": "total"}
    frame = pd.concat([steps, pd.DataFrame([total])], ignore_index=True)
    fig, ax = plt.subplots()
    bars_panel(
        ax,
        frame,
        x="label",
        value="value",
        base="base",
        hue="kind",
        colors={"positive": "C0", "negative": "C3", "total": "0.3"},
    )
    drawn = {round(b[0] + b[2] / 2, 6): (b[1], b[3]) for bars in _boxes(ax) for b in bars}
    assert drawn == {0.0: (0.0, 5.0), 1.0: (5.0, 2.0), 2.0: (7.0, -3.0), 3.0: (0.0, 4.0)}
    assert [t.get_text() for t in ax.get_xticklabels()] == ["start", "gain", "loss", "total"]
    low, high = ax.get_ylim()
    assert low == 0.0  # bars from zero keep the axis on zero
    assert high > 7.0  # the step down from the top (start 7) leaves the margin above it
    plt.close(fig)


def test_floating_bars_do_not_pin_the_axis_limit_on_either_orientation():
    df = pd.DataFrame({"name": ["a", "b"], "value": [-2.0, 1.0], "base": [5.0, 1.0]})
    fig, ax = plt.subplots()
    bars_panel(ax, df, x="name", value="value", base="base", horizontal=True)
    low, high = ax.get_xlim()
    assert low < 1.0 and high > 5.0  # a margin beyond both extreme starts
    plt.close(fig)


def test_intervals_are_drawn_at_each_bars_end_shifted_by_the_stack():
    fig, ax = plt.subplots()
    bars_panel(ax, _PARTS, hue_order=["x", "y"], lo="lo", hi="hi", **_BARS)
    x_ends, y_ends = [
        sorted((seg[0][0], seg[0][1], seg[1][1]) for seg in c.get_segments())
        for c in ax.collections
        if isinstance(c, LineCollection)
    ]
    assert x_ends == pytest.approx([(0.0, 0.8, 1.2), (1.0, 2.5, 3.5)])
    # y stacks on x in A (start 1) and hangs below zero in B (start 0)
    assert y_ends[0] == pytest.approx((0.0, 2.5, 3.5))
    assert y_ends[1] == pytest.approx((1.0, -1.2, -0.8))
    plt.close(fig)


def test_interval_style_passes_to_interval_bars_and_follows_the_orientation():
    fig, ax = plt.subplots()
    bars_panel(
        ax,
        _PARTS,
        hue_order=["x"],
        lo="lo",
        hi="hi",
        horizontal=True,
        zorder=3,
        err_style={"color": "red", "capsize": 2},
        **_BARS,
    )
    (segments,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    assert sorted((s[0][1], s[0][0], s[1][0]) for s in segments.get_segments()) == pytest.approx(
        [(0.0, 0.8, 1.2), (1.0, 2.5, 3.5)]
    )
    assert segments.get_zorder() == 3.5
    assert tuple(segments.get_colors()[0]) == (1.0, 0.0, 0.0, 1.0)
    caps = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert len(caps) == 2  # the caps at the two ends
    assert caps[0].get_sizes().tolist() == [16.0]  # 2 * capsize points long
    plt.close(fig)


def test_a_bar_without_an_interval_gets_none():
    df = _PARTS[_PARTS["part"] == "x"].assign(lo=[0.8, np.nan])
    fig, ax = plt.subplots()
    bars_panel(ax, df, x="country", value="value", lo="lo", hi="hi")
    (segments,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    assert len(segments.get_segments()) == 1
    plt.close(fig)


def test_value_fmt_writes_each_bars_value():
    fig, ax = plt.subplots()
    bars_panel(
        ax,
        _PARTS,
        arrangement="grouped",
        hue_order=["x", "y"],
        value_fmt="%.1f",
        value_style={"fontsize": 5},
        **_BARS,
    )
    written = [t for t in ax.texts if t.get_text()]
    assert sorted(t.get_text() for t in written) == ["-1.0", "1.0", "2.0", "3.0"]
    assert {t.get_fontsize() for t in written} == {5.0}
    plt.close(fig)


def test_two_calls_with_offsets_put_two_stacks_in_each_slot():
    fig, ax = plt.subplots()
    for shift in (-0.2, 0.2):
        bars_panel(ax, _PARTS, hue_order=["x"], width=0.4, offset=shift, **_BARS)
    first, second = _boxes(ax)
    assert [b[0] + b[2] / 2 for b in first] == pytest.approx([-0.2, 0.8])
    assert [b[0] + b[2] / 2 for b in second] == pytest.approx([0.2, 1.2])
    assert all(b[2] == pytest.approx(0.4) for b in first + second)
    assert list(ax.get_xticks()) == [0, 1]  # the ticks stay on the slots
    plt.close(fig)


def test_slots_are_named_and_the_tick_style_is_left_to_the_caller():
    fig, ax = plt.subplots()
    untouched = ax.get_xticklabels()[0].get_fontsize()
    bars_panel(ax, _PARTS, xlabel="country", ylabel="v", **_BARS)
    tick = ax.get_xticklabels()[0]
    assert (tick.get_rotation(), tick.get_fontsize(), tick.get_ha()) == (0.0, untouched, "center")
    assert all(t.get_text() for t in ax.get_xticklabels())  # the painter names its slots
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("country", "v")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=6)  # the caller's
    tick = ax.get_xticklabels()[0]
    assert (tick.get_rotation(), tick.get_fontsize(), tick.get_ha()) == (45.0, 6.0, "right")
    plt.close(fig)


def test_two_rows_for_one_bar_raise():
    df = pd.concat([_PARTS, _PARTS.iloc[[0]]], ignore_index=True)
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="more than one row of 'x'"):
        bars_panel(ax, df, **_BARS)
    plt.close(fig)


def test_an_unknown_arrangement_raises():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="arrangement must be one of"):
        bars_panel(ax, _PARTS, arrangement="dodged", **_BARS)
    plt.close(fig)
