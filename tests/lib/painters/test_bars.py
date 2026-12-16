"""Unit tests for bars_panel and range_bars_panel.

The painters draw the positions they are handed, so most tests here take the
caller's two steps, helper then painter (``_bars`` and ``_range_bars`` below),
and check what is drawn. The helpers' own tests are in
tests/lib/helpers/test_bars.py.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.ticker import AutoLocator

from idd_figures.lib.frames import level_order
from idd_figures.lib.helpers.bars import bar_positions, range_bar_positions, range_dot_positions
from idd_figures.lib.helpers.ticks import category_ticks
from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
from idd_figures.lib.painters.bars import bars_panel, plot_range_bars, range_bars_panel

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
# (lo, hi) of each group's two range lines, as _STATS holds them
_GROUP_1 = [(1.0, 3.0), (2.0, 5.0)]
_GROUP_2 = [(2.0, 4.0), (3.0, 9.0)]


def _range_bars(
    ax,
    stats,
    *,
    group_col,
    years,
    pair_col,
    values_df=None,
    group_order=None,
    pair_offset=None,
    **draw,
):
    """A caller's two steps: place the bars (and the unit dots), then paint them."""
    place = {
        "group_col": group_col,
        "years": years,
        "pair_col": pair_col,
        "group_order": level_order(stats[group_col], group_order),
        "pair_offset": pair_offset,
    }
    dots = None if values_df is None else range_dot_positions(values_df, **place)
    return range_bars_panel(
        ax,
        range_bar_positions(stats, **place),
        years=years,
        pair_col=pair_col,
        group_col=group_col,
        values_df=dots,
        **draw,
    )


def _ranges(ax):
    """(lo, hi) of every range line, in drawing order: group by group, left to right."""
    return [tuple(line.get_ydata()) for line in ax.lines]


def test_pair_col_names_the_column_that_tells_the_two_bars_apart():
    fig, ax = plt.subplots()
    out = _range_bars(ax, _STATS, values_df=_VALUES, **_KW)
    assert out is ax
    # two groups x two bars: one range line each
    assert len(ax.lines) == 4
    assert _ranges(ax) == _GROUP_1 + _GROUP_2  # as the rows list them
    assert [line.get_xdata()[0] for line in ax.lines] == pytest.approx([-0.21, 0.21, 0.79, 1.21])
    plt.close(fig)


def test_the_groups_run_in_the_rows_order_and_nothing_is_ranked():
    # group 2 has the larger treated median (6 against 3): listed first, it is drawn first
    fig, ax = plt.subplots()
    _range_bars(ax, _STATS.iloc[::-1], **_KW)
    assert _ranges(ax) == _GROUP_2 + _GROUP_1
    plt.close(fig)


def test_group_order_orders_the_groups_and_leaves_out_the_unlisted():
    fig, ax = plt.subplots()
    _range_bars(ax, _STATS, group_order=[2, 1], **_KW)
    assert _ranges(ax) == _GROUP_2 + _GROUP_1
    plt.close(fig)
    fig, ax = plt.subplots()
    _range_bars(ax, _STATS, group_order=[2], **_KW)
    assert _ranges(ax) == _GROUP_2  # one group's two range lines
    plt.close(fig)


def test_the_range_bars_painter_draws_each_bar_at_the_position_in_its_row():
    placed = _STATS.assign(  # no helper: the caller's own places
        position=[5.0, 6.5, 20.0, 21.0],
        tick_left=[4.0, 6.4, 19.0, 20.5],
        tick_right=[5.5, 6.6, 20.5, 23.0],
    )
    fig, ax = plt.subplots()
    range_bars_panel(ax, placed, years=("control", "treated"), pair_col="arm")
    assert [line.get_xdata().tolist() for line in ax.lines] == [
        [5.0] * 2,
        [6.5] * 2,
        [20.0] * 2,
        [21.0] * 2,
    ]
    assert _ranges(ax) == _GROUP_1 + _GROUP_2
    # the tick at each mean runs between the two ends in its row, whatever they are
    ticks = [c.get_segments()[0].tolist() for c in ax.collections if isinstance(c, LineCollection)]
    assert ticks == [
        [[4.0, 2.0], [5.5, 2.0]],
        [[6.4, 4.0], [6.6, 4.0]],
        [[19.0, 3.0], [20.5, 3.0]],
        [[20.5, 5.0], [23.0, 5.0]],
    ]
    for moved in ("group_order", "pair_offset", "seed", "bar_width"):
        with pytest.raises(TypeError, match=moved):
            range_bars_panel(ax, placed, years=("control", "treated"), pair_col="arm", **{moved: 1})
    plt.close(fig)


def test_mean_tick_names_the_columns_of_the_ticks_two_ends():
    placed = _STATS.assign(position=[0.0, 1.0, 2.0, 3.0], a=[-0.1, 0.9, 1.9, 2.9], b=0.5)
    fig, ax = plt.subplots()
    range_bars_panel(ax, placed, years=("control", "treated"), pair_col="arm", mean_tick=("a", "b"))
    ticks = [c.get_segments()[0].tolist() for c in ax.collections if isinstance(c, LineCollection)]
    assert [(tick[0][0], tick[1][0]) for tick in ticks] == [
        (-0.1, 0.5),
        (0.9, 0.5),
        (1.9, 0.5),
        (2.9, 0.5),
    ]
    plt.close(fig)
    fig, ax = plt.subplots()
    with pytest.raises(KeyError, match="tick_left"):  # a frame without the ends is not guessed at
        range_bars_panel(ax, placed, years=("control", "treated"), pair_col="arm")
    plt.close(fig)


def test_the_unit_dots_are_drawn_where_their_rows_say_in_their_bars_colour():
    placed = range_bar_positions(_STATS, **_KW).assign(region=["s", "s", "n", "n"])
    dots = _VALUES.assign(position=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    fig, ax = plt.subplots()
    range_bars_panel(
        ax,
        placed,
        years=("control", "treated"),
        pair_col="arm",
        group_col="gid",
        color_by="region",
        colors={"s": "blue", "n": "red"},
        values_df=dots,
        dot_alpha=1.0,
    )
    drawn = [c for c in ax.collections if isinstance(c, PathCollection) and c.get_sizes()[0] == 3]
    assert [np.asarray(c.get_offsets()).tolist() for c in drawn] == [
        [[0.1, 2.0]],  # group 1, control
        [[0.2, 3.0], [0.3, 4.0]],  # group 1, treated
        [[0.4, 2.5], [0.5, 3.5]],  # group 2, control
        [[0.6, 6.0]],  # group 2, treated
    ]
    faces = [tuple(c.get_facecolor()[0]) for c in drawn]
    assert faces[1] == (0.0, 0.0, 1.0, 1.0)  # the treated bar's colour, by its row's region
    assert faces[3] == (1.0, 0.0, 0.0, 1.0)
    assert faces[0] == faces[2]  # the control bars' grey
    with pytest.raises(ValueError, match="values_df needs group_col"):
        range_bars_panel(ax, placed, years=("control", "treated"), pair_col="arm", values_df=dots)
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
    _range_bars(
        ax,
        stats,
        group_order=end["gid"].tolist(),
        color_by="region",
        colors={"north": "red", "south": "blue"},
        **_KW,
    )
    treated = [line.get_color() for line in ax.lines[1::2]]  # each group's second bar
    assert treated == ["red", "blue", "blue"]
    plt.close(fig)


def _diamonds(ax):
    """The diamonds' collections: the scatters drawn at the diamond's default size."""
    return [c for c in ax.collections if isinstance(c, PathCollection) and c.get_sizes()[0] == 28]


@pytest.mark.parametrize("years", ["treated", ("treated",), ["treated"]])
def test_one_value_for_years_draws_one_bar_per_group_on_its_position(years):
    fig, ax = plt.subplots()
    _range_bars(ax, _STATS, group_col="gid", years=years, pair_col="arm", values_df=_VALUES)
    assert _ranges(ax) == [(2.0, 5.0), (3.0, 9.0)]  # the treated bar of each group
    assert [line.get_xdata()[0] for line in ax.lines] == pytest.approx([0.0, 1.0])
    assert [line.get_color() for line in ax.lines] == ["C0", "C0"]  # drawn as a pair's second
    ticks = [c.get_segments()[0].tolist() for c in ax.collections if isinstance(c, LineCollection)]
    assert [(t[0][0], t[1][0]) for t in ticks] == pytest.approx([(-0.19, 0.19), (0.81, 1.19)])
    dots = [c for c in ax.collections if isinstance(c, PathCollection) and c.get_sizes()[0] == 3]
    assert [len(c.get_offsets()) for c in dots] == [2, 1]  # the treated units only
    plt.close(fig)
    with pytest.raises(ValueError, match="one value or a pair"):
        range_bars_panel(ax, range_bar_positions(_STATS, **_KW), years=(1, 2, 3), pair_col="arm")


def test_the_diamond_marks_the_column_it_is_given_or_nothing():
    placed = range_bar_positions(_STATS, **_KW)
    fig, (median, mean, none) = plt.subplots(1, 3)
    range_bars_panel(median, placed, years=_KW["years"], pair_col="arm")
    range_bars_panel(mean, placed, years=_KW["years"], pair_col="arm", diamond_col="mean")
    bare = placed.drop(columns="med")  # no diamond: the frame needs no column for one
    range_bars_panel(none, bare, years=_KW["years"], pair_col="arm", diamond_col=None)
    assert [c.get_offsets()[0][1] for c in _diamonds(median)] == _STATS["med"].tolist()
    assert [c.get_offsets()[0][1] for c in _diamonds(mean)] == _STATS["mean"].tolist()
    assert not _diamonds(none)
    assert len(none.lines) == 4  # the bars are drawn all the same
    plt.close(fig)


def test_each_mark_sits_at_the_level_it_is_given():
    placed = range_bar_positions(_STATS, **_KW)
    dots = range_dot_positions(_VALUES, **_KW)
    draw = {"years": _KW["years"], "pair_col": "arm", "group_col": "gid", "values_df": dots}

    def levels(ax):
        units = [
            c for c in ax.collections if isinstance(c, PathCollection) and c.get_sizes()[0] == 3
        ]
        ticks = [c for c in ax.collections if isinstance(c, LineCollection)]
        return (
            {c.get_zorder() for c in units},
            {line.get_zorder() for line in ax.lines},
            {c.get_zorder() for c in ticks},
            {c.get_zorder() for c in _diamonds(ax)},
        )

    fig, (usual, raised) = plt.subplots(1, 2)
    range_bars_panel(usual, placed, **draw)
    assert levels(usual) == ({1}, {2}, {3}, {4})  # dots, range, mean tick, diamond
    range_bars_panel(
        raised,
        placed,
        dot_zorder=5,
        zorder=2.5,
        mean_zorder=3.5,
        diamond_zorder=4.5,
        dot_color="black",
        dot_alpha=1.0,
        **draw,
    )
    assert levels(raised) == ({5}, {2.5}, {3.5}, {4.5})
    units = [
        c for c in raised.collections if isinstance(c, PathCollection) and c.get_sizes()[0] == 3
    ]
    assert {tuple(c.get_facecolor()[0]) for c in units} == {(0.0, 0.0, 0.0, 1.0)}  # one colour
    plt.close(fig)


def test_plot_range_bars_takes_one_year_and_the_painters_options():
    ax = plot_range_bars(
        _STATS, group_col="gid", years="treated", pair_col="arm", diamond_col=None, zorder=6
    )
    assert [line.get_xdata()[0] for line in ax.lines] == pytest.approx([0.0, 1.0])
    assert {line.get_zorder() for line in ax.lines} == {6}
    assert not _diamonds(ax)
    plt.close(ax.figure)


def test_the_range_bars_painter_names_no_tick_and_labels_no_axis():
    fig, ax = plt.subplots()
    _range_bars(ax, _STATS, **_KW)
    assert isinstance(ax.xaxis.get_major_locator(), AutoLocator)
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("", "")
    for gone in ({"name_col": "label"}, {"ylabel": "years"}):
        with pytest.raises(TypeError, match=next(iter(gone))):
            _range_bars(ax, _STATS, **gone, **_KW)
    plt.close(fig)


def test_plot_range_bars_names_the_groups_and_labels_the_axis_it_makes():
    named = plot_range_bars(_STATS, name_col="label", ylabel="years", **_KW)
    assert [t.get_text() for t in named.get_xticklabels()] == ["one", "two"]
    assert list(named.get_xticks()) == [0, 1]
    assert named.get_ylabel() == "years"
    plt.close(named.figure)
    # a frame without the name column is named by the group ids, in the order drawn
    by_id = plot_range_bars(_STATS, group_order=[2, 1], **_KW)
    assert [t.get_text() for t in by_id.get_xticklabels()] == ["2", "1"]
    assert by_id.get_ylabel() == ""
    plt.close(by_id.figure)


def test_the_painter_sets_no_limit_and_no_scale():
    fig, (linear, log2) = plt.subplots(1, 2)
    log2.set_yscale("log", base=2)  # whoever makes the Axes sets its scale
    for ax in (linear, log2):
        _range_bars(ax, _STATS, values_df=_VALUES, **_KW)
        assert ax.get_autoscalex_on()
        assert ax.get_autoscaley_on()
    assert linear.get_yscale() == "linear"
    assert linear.get_ylim()[0] > 0  # the y-axis is not pulled down to 0
    assert log2.get_yscale() == "log"
    plt.close(fig)


def test_the_values_are_drawn_as_given_and_relative_is_not_an_option():
    fig, ax = plt.subplots()
    _range_bars(ax, _STATS, **_KW)
    ends = [tuple(line.get_ydata()) for line in ax.lines]
    assert ends == [(1.0, 3.0), (2.0, 5.0), (2.0, 4.0), (3.0, 9.0)]  # lo to hi, undivided
    with pytest.raises(TypeError, match="relative"):
        _range_bars(ax, _STATS, **{**_KW, "relative": True})
    plt.close(fig)


def test_bar_styles_reach_the_marks():
    fig, ax = plt.subplots()
    _range_bars(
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


def _bars(
    ax,
    df,
    *,
    x,
    value,
    hue=None,
    x_order=None,
    hue_order=None,
    arrangement="stacked",
    width=0.8,
    offset=0.0,
    base=None,
    lo=None,
    hi=None,
    **draw,
):
    """A caller's two steps: place the bars, then paint them."""
    placed = bar_positions(
        df,
        x=x,
        value=value,
        hue=hue,
        x_order=x_order,
        hue_order=hue_order,
        arrangement=arrangement,
        width=width,
        offset=offset,
        base=base,
        interval=None if lo is None else (lo, hi),
    )
    interval = None if lo is None else ("interval_lo", "interval_hi")
    return bars_panel(
        ax, placed, value=value, hue=hue, hue_order=hue_order, interval=interval, **draw
    )


def _boxes(ax):
    """(x, y, width, height) of every bar, one list per series, in drawing order."""
    return [
        [(r.get_x(), r.get_y(), r.get_width(), r.get_height()) for r in container.patches]
        for container in ax.containers
    ]


def test_stacked_bars_pile_positive_values_up_and_negative_values_down():
    fig, ax = plt.subplots()
    assert _bars(ax, _PARTS, **_BARS) is ax
    x_bars, y_bars, z_bars = _boxes(ax)
    # A: x 0..1, y 1..3, z 0..-0.5; B: x 0..3, y 0..-1, z 3..3.5
    assert [(b[1], b[3]) for b in x_bars] == [(0.0, 1.0), (0.0, 3.0)]
    assert [(b[1], b[3]) for b in y_bars] == [(1.0, 2.0), (0.0, -1.0)]
    assert [(b[1], b[3]) for b in z_bars] == [(0.0, -0.5), (3.0, 0.5)]
    # every bar fills the slot's width and is centred on the slot
    assert all(b[2] == pytest.approx(0.8) for b in x_bars + y_bars + z_bars)
    assert [b[0] + b[2] / 2 for b in x_bars] == pytest.approx([0.0, 1.0])  # A at 0, B at 1
    plt.close(fig)


def test_grouped_bars_sit_side_by_side_from_the_base():
    fig, ax = plt.subplots()
    _bars(ax, _PARTS, arrangement="grouped", width=0.6, **_BARS)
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
    _bars(ax, _PARTS, horizontal=True, **_BARS)
    x_bars, y_bars, _ = _boxes(ax)
    # (x, y, width, height): the value is the width, the stack start is x
    assert [(b[0], b[2]) for b in y_bars] == [(1.0, 2.0), (0.0, -1.0)]
    assert [b[1] + b[3] / 2 for b in x_bars] == pytest.approx([0.0, 1.0])  # A at y=0, B at y=1
    plt.close(fig)


def test_orders_choose_and_arrange_what_is_drawn():
    fig, ax = plt.subplots()
    _bars(ax, _PARTS, x_order=["B", "A", "C"], hue_order=["z", "x"], **_BARS)
    z_bars, x_bars = _boxes(ax)  # y is not listed: not drawn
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
    _bars(ax, df, **_BARS)
    assert [c.get_label() for c in ax.containers] == ["z", "y", "x"]
    z_bars = _boxes(ax)[0]
    # B is slot 0 (z = 0.5 there), A slot 1 (z = -0.5)
    assert [(round(b[0] + b[2] / 2, 6), b[3]) for b in z_bars] == [(0.0, 0.5), (1.0, -0.5)]
    plt.close(fig)


def test_colors_and_labels_are_per_series_and_reach_the_legend():
    fig, ax = plt.subplots()
    _bars(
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
    _bars(ax, df, x="name", value="v", colors="0.3", labels="all")
    (bars,) = _boxes(ax)
    assert [(round(b[0] + b[2] / 2, 6), b[3]) for b in bars] == [(0.0, 1.0), (2.0, 3.0)]  # no b bar
    assert ax.containers[0].get_label() == "all"
    plt.close(fig)


def test_a_waterfall_is_bars_with_a_base_column():
    steps = pd.DataFrame({"label": ["start", "gain", "loss"], "value": [5.0, 2.0, -3.0]})
    # the caller's three lines: where each step starts, its sign, and the total from zero
    steps["base"] = steps["value"].cumsum() - steps["value"]
    steps["kind"] = np.where(steps["value"] < 0, "negative", "positive")
    total = {"label": "total", "value": steps["value"].sum(), "base": 0.0, "kind": "total"}
    frame = pd.concat([steps, pd.DataFrame([total])], ignore_index=True)
    fig, ax = plt.subplots()
    _bars(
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
    low, high = ax.get_ylim()
    assert low == 0.0  # bars from zero keep the axis on zero
    assert high > 7.0  # the step down from the top (start 7) leaves the margin above it
    plt.close(fig)


def test_floating_bars_do_not_pin_the_axis_limit_on_either_orientation():
    df = pd.DataFrame({"name": ["a", "b"], "value": [-2.0, 1.0], "base": [5.0, 1.0]})
    fig, ax = plt.subplots()
    _bars(ax, df, x="name", value="value", base="base", horizontal=True)
    low, high = ax.get_xlim()
    assert low < 1.0 and high > 5.0  # a margin beyond both extreme starts
    plt.close(fig)


def test_intervals_are_drawn_at_each_bars_end_shifted_by_the_stack():
    fig, ax = plt.subplots()
    _bars(ax, _PARTS, hue_order=["x", "y"], lo="lo", hi="hi", **_BARS)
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
    _bars(
        ax,
        _PARTS,
        hue_order=["x"],
        lo="lo",
        hi="hi",
        horizontal=True,
        zorder=3,
        err_style={"color": "red", "cap_s": 16},
        **_BARS,
    )
    (segments,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    assert sorted((s[0][1], s[0][0], s[1][0]) for s in segments.get_segments()) == pytest.approx(
        [(0.0, 0.8, 1.2), (1.0, 2.5, 3.5)]
    )
    assert segments.get_zorder() == 3  # the bars' level: no level is computed from it
    drawn = ax.get_children()
    assert all(drawn.index(segments) > drawn.index(bar) for bar in ax.patches)  # after every bar
    assert tuple(segments.get_colors()[0]) == (1.0, 0.0, 0.0, 1.0)
    caps = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert len(caps) == 2  # the caps at the two ends
    assert caps[0].get_sizes().tolist() == [16.0]  # cap_s, as given
    plt.close(fig)


def test_the_intervals_of_every_series_are_drawn_after_the_last_bar():
    fig, ax = plt.subplots()
    _bars(ax, _PARTS, lo="lo", hi="hi", zorder=3, err_style={"zorder": 7}, **_BARS)
    drawn = ax.get_children()
    intervals = [c for c in ax.collections if isinstance(c, LineCollection)]
    assert len(intervals) > 1  # one per series
    assert min(drawn.index(c) for c in intervals) > max(drawn.index(bar) for bar in ax.patches)
    assert {c.get_zorder() for c in intervals} == {7}  # err_style's own level wins
    plt.close(fig)


def test_a_bar_without_an_interval_gets_none():
    df = _PARTS[_PARTS["part"] == "x"].assign(lo=[0.8, np.nan])
    fig, ax = plt.subplots()
    _bars(ax, df, x="country", value="value", lo="lo", hi="hi")
    (segments,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    assert len(segments.get_segments()) == 1
    plt.close(fig)


def test_a_series_with_no_interval_at_all_adds_no_interval_layer():
    df = _PARTS.assign(lo=_PARTS["lo"].where(_PARTS["part"] == "x"))  # only x has both ends
    fig, ax = plt.subplots()
    _bars(ax, df, hue_order=["x", "y", "z"], lo="lo", hi="hi", **_BARS)
    assert len(ax.patches) == 6  # every bar is drawn
    (segments,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    assert len(segments.get_segments()) == 2  # x's two intervals; y and z add no empty layer
    assert len(ax.collections) == 1
    plt.close(fig)


def test_value_fmt_writes_each_bars_value():
    fig, ax = plt.subplots()
    _bars(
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
        _bars(ax, _PARTS, hue_order=["x"], width=0.4, offset=shift, **_BARS)
    first, second = _boxes(ax)
    assert [b[0] + b[2] / 2 for b in first] == pytest.approx([-0.2, 0.8])
    assert [b[0] + b[2] / 2 for b in second] == pytest.approx([0.2, 1.2])
    assert all(b[2] == pytest.approx(0.4) for b in first + second)
    plt.close(fig)


def test_the_bars_painter_names_no_tick_and_labels_no_axis():
    fig, ax = plt.subplots()
    _bars(ax, _PARTS, **_BARS)
    assert isinstance(ax.xaxis.get_major_locator(), AutoLocator)
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("", "")
    for gone in ({"xlabel": "country"}, {"ylabel": "v"}):
        with pytest.raises(TypeError, match=next(iter(gone))):
            _bars(ax, _PARTS, **gone, **_BARS)
    plt.close(fig)


def test_a_cell_names_the_slots_with_category_ticks():
    spec = grid(
        (1, 1),
        [
            cell(
                (0, 0),
                paint(bars_panel, bar_positions(_PARTS, **_BARS), value="value", hue="part"),
                name="bars",
                xticks=category_ticks(level_order(_PARTS["country"]), rotation=45, ha="right"),
                xlabel="country",
                ylabel="v",
            )
        ],
    )
    fig = panel_grid(spec, figsize=(3, 3))
    ax = fig.axes_by_name["bars"]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["A", "B"]
    assert list(ax.get_xticks()) == [0, 1]
    tick = ax.get_xticklabels()[0]
    assert (tick.get_rotation(), tick.get_ha()) == (45.0, "right")
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("country", "v")
    plt.close(fig)


def test_two_rows_for_one_bar_raise():
    df = pd.concat([_PARTS, _PARTS.iloc[[0]]], ignore_index=True)
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="more than one row of 'x'"):
        _bars(ax, df, **_BARS)
    plt.close(fig)


def test_an_unknown_arrangement_raises():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="arrangement must be one of"):
        _bars(ax, _PARTS, arrangement="dodged", **_BARS)
    plt.close(fig)


def test_the_bars_painter_draws_each_bar_from_the_numbers_in_its_row():
    rows = pd.DataFrame(
        {
            "position": [0.5, 3.0, 7.0],
            "start": [1.0, -2.0, 0.0],
            "value": [2.0, 4.0, np.nan],
            "width": [0.4, 1.0, 0.2],
        }
    )
    fig, ax = plt.subplots()
    bars_panel(ax, rows, value="value")
    (drawn,) = _boxes(ax)  # the row without a value draws no bar
    assert drawn == pytest.approx([(0.3, 1.0, 0.4, 2.0), (2.5, -2.0, 1.0, 4.0)])
    plt.close(fig)


def test_start_none_is_from_zero_and_width_can_be_one_number_or_other_columns():
    rows = pd.DataFrame(
        {"at": [0.0, 1.0], "v": [2.0, 3.0], "from": [1.0, 1.0], "thick": [0.2, 0.6]}
    )
    fig, ax = plt.subplots()
    bars_panel(ax, rows, value="v", position="at", start=None, width=0.5)
    bars_panel(ax, rows, value="v", position="at", start="from", width="thick")
    plain, named = _boxes(ax)
    assert plain == pytest.approx([(-0.25, 0.0, 0.5, 2.0), (0.75, 0.0, 0.5, 3.0)])
    assert named == pytest.approx([(-0.1, 1.0, 0.2, 2.0), (0.7, 1.0, 0.6, 3.0)])
    plt.close(fig)


def test_the_bars_painter_places_and_stacks_nothing():
    placed = bar_positions(_PARTS, **_BARS)
    fig, ax = plt.subplots()
    for moved in ("x", "x_order", "arrangement", "offset", "base", "lo", "hi"):
        with pytest.raises(TypeError, match=moved):
            bars_panel(ax, placed, value="value", hue="part", **{moved: "country"})
    plt.close(fig)
