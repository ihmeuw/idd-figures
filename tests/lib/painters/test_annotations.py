"""Unit tests for the annotation painters (reference lines, point labels, corner text, legend)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import PathCollection
from matplotlib.colors import to_rgba

from idd_figures.lib.painters.annotations import (
    _SidedRectangle,
    axes_legend,
    corner_text,
    interval_bars,
    panel_letter,
    point_labels,
    reference_lines,
    shaded_region,
)
from idd_figures.lib.style import legend_handles

_DF = pd.DataFrame(
    {
        "x": [1.0, 2.0, 3.0, np.nan],
        "y": [4.0, 5.0, 6.0, 7.0],
        "name": ["a", "b", None, "d"],
        "show": [True, False, True, True],
    }
)


def test_reference_lines_draws_each_kind_in_one_style():
    fig, ax = plt.subplots()
    out = reference_lines(
        ax,
        h=[0.2, 0.4],
        v=0.5,
        identity=True,
        slopes=[(2.0, 1.0)],
        color="red",
        linestyle=":",
        linewidth=1.5,
        alpha=0.3,
        zorder=4,
    )
    assert out is ax
    assert len(ax.lines) == 5
    for line in ax.lines:
        assert line.get_color() == "red"
        assert line.get_linestyle() == ":"
        assert line.get_linewidth() == 1.5
        assert line.get_alpha() == 0.3
        assert line.get_zorder() == 4
    plt.close(fig)


def test_reference_lines_accepts_the_data_argument_of_a_grid_cell():
    fig, ax = plt.subplots()
    reference_lines(ax, None, h=0)
    assert len(ax.lines) == 1
    plt.close(fig)


def test_identity_and_sloped_lines_leave_the_data_limits_alone():
    fig, ax = plt.subplots()
    ax.scatter([10.0, 11.0], [20.0, 21.0])
    before = ax.dataLim.frozen().get_points()
    reference_lines(ax, identity=True, slopes=[(1.0, -5.0)])
    assert np.array_equal(ax.dataLim.get_points(), before)
    plt.close(fig)


def test_identity_line_before_any_data_does_not_enter_the_limits():
    fig, ax = plt.subplots()
    reference_lines(ax, identity=True)
    ax.scatter([10.0, 11.0], [20.0, 21.0])
    fig.canvas.draw()
    assert ax.get_xlim()[0] > 9
    assert ax.get_ylim()[0] > 19
    plt.close(fig)


def test_identity_line_holds_on_log_axes():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.scatter([10.0, 1000.0], [10.0, 1000.0])
    reference_lines(ax, identity=True)
    fig.canvas.draw()
    plt.close(fig)


def test_sloped_line_on_a_log_axis_raises():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    with pytest.raises(TypeError, match="slope"):
        reference_lines(ax, slopes=[(1.0, 0.0)])
    plt.close(fig)


def test_point_labels_skips_missing_rows_and_honours_where():
    fig, ax = plt.subplots()
    out = point_labels(ax, _DF, x="x", y="y", text="name")
    assert out is ax
    # row 2 has no text and row 3 has no x
    assert [t.get_text() for t in ax.texts] == ["a", "b"]
    plt.close(fig)

    fig, ax = plt.subplots()
    point_labels(ax, _DF, x="x", y="y", text="name", where="show")
    assert [t.get_text() for t in ax.texts] == ["a"]
    plt.close(fig)


def test_point_labels_offset_and_text_kwargs_reach_the_annotation():
    fig, ax = plt.subplots()
    point_labels(
        ax, _DF, x="x", y="y", text="name", offset=(5, -3), fontsize=9, color="blue", ha="right"
    )
    note = ax.texts[0]
    assert note.xyann == (5, -3)
    assert note.get_fontsize() == 9
    assert note.get_color() == "blue"
    assert note.get_ha() == "right"
    assert note.xy == (1.0, 4.0)
    plt.close(fig)


@pytest.mark.parametrize(
    ("corner", "ha", "va", "xy", "inside"),
    [
        ("upper left", "left", "top", (0.0, 1.0), (4, -4)),
        ("upper right", "right", "top", (1.0, 1.0), (-4, -4)),
        ("lower left", "left", "bottom", (0.0, 0.0), (4, 4)),
        ("lower right", "right", "bottom", (1.0, 0.0), (-4, 4)),
    ],
)
def test_corner_text_anchors_inside_the_named_corner(corner, ha, va, xy, inside):
    fig, ax = plt.subplots()
    out = corner_text(ax, text="n = 12", corner=corner)
    assert out is ax
    note = ax.texts[0]
    assert note.get_text() == "n = 12"
    assert (note.get_ha(), note.get_va()) == (ha, va)
    assert note.xy == xy
    assert note.xyann == inside  # without an offset: 4 points INTO the axes from the corner
    plt.close(fig)


def test_corner_text_offset_is_the_shift_from_the_corner_as_given():
    fig, ax = plt.subplots()
    corner_text(ax, text="n = 12", corner="lower right", offset=(-6, 9))
    note = ax.texts[0]
    assert note.xyann == (-6, 9)  # the painter turns no sign: the caller writes the shift
    assert (note.get_ha(), note.get_va()) == ("right", "bottom")
    removed = {"pad": 6}  # the argument the painter built the shift from
    with pytest.raises(AttributeError, match="pad"):
        corner_text(ax, text="n = 12", **removed)
    plt.close(fig)


def test_corner_text_rejects_an_unknown_corner():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="corner must be one of"):
        corner_text(ax, text="x", corner="center")
    plt.close(fig)


@pytest.mark.parametrize("loc", ["best", 0])
def test_axes_legend_refuses_automatic_placement(loc):
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1], label="a")
    with pytest.raises(ValueError, match="explicit loc"):
        axes_legend(ax, loc=loc)
    plt.close(fig)


def test_axes_legend_requires_loc():
    import inspect

    loc = inspect.signature(axes_legend).parameters["loc"]
    assert loc.kind is inspect.Parameter.KEYWORD_ONLY
    assert loc.default is inspect.Parameter.empty


def test_axes_legend_uses_the_labelled_artists_once_each():
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1], label="a")
    ax.plot([0, 1], [1, 0], label="a")
    ax.plot([0, 1], [1, 1], label="b")
    out = axes_legend(ax, loc="upper left", fontsize=5)
    assert out is ax
    legend = ax.get_legend()
    assert [t.get_text() for t in legend.get_texts()] == ["a", "b"]
    assert legend.get_texts()[0].get_fontsize() == 5
    assert not legend.get_frame_on()
    plt.close(fig)


def test_axes_legend_draws_nothing_without_entries():
    fig, ax = plt.subplots()
    axes_legend(ax, loc="upper left")
    assert ax.get_legend() is None
    plt.close(fig)


def test_axes_legend_takes_built_handles():
    fig, ax = plt.subplots()
    handles, labels = legend_handles({"north": "C0", "south": "C1"})
    axes_legend(ax, loc="lower right", handles=handles, labels=labels)
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["north", "south"]
    plt.close(fig)


def test_interval_caps_mark_both_ends_at_the_marker_size_given():
    df = pd.DataFrame({"x": [1.0, 2.0], "y": [5.0, 6.0], "lo": [0.5, 1.5], "hi": [1.5, 2.5]})
    fig, ax = plt.subplots()
    interval_bars(ax, df, x="x", y="y", xerr=("lo", "hi"), cap_s=36, color="red", linewidth=1.5)
    caps = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert [c.get_offsets().tolist() for c in caps] == [
        [[0.5, 5.0], [1.5, 6.0]],
        [[1.5, 5.0], [2.5, 6.0]],
    ]
    assert all(c.get_sizes().tolist() == [36.0] for c in caps)  # cap_s, as given
    assert all(c.get_linewidths().tolist() == [1.5] for c in caps)
    plt.close(fig)

    fig, ax = plt.subplots()
    interval_bars(ax, df, x="x", y="y", yerr=("lo", "hi"), cap_s=36)
    caps = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert [c.get_offsets().tolist() for c in caps] == [
        [[1.0, 0.5], [2.0, 1.5]],
        [[1.0, 1.5], [2.0, 2.5]],
    ]
    plt.close(fig)

    fig, ax = plt.subplots()
    interval_bars(ax, df, x="x", y="y", xerr=("lo", "hi"))
    assert not [c for c in ax.collections if isinstance(c, PathCollection)]  # none by default
    removed = {"capsize": 3}  # a length the painter squared into a marker size
    with pytest.raises(TypeError, match="capsize"):
        interval_bars(ax, df, x="x", y="y", xerr=("lo", "hi"), **removed)
    plt.close(fig)


def test_point_labels_take_a_colour_per_hue_value():
    df = pd.DataFrame({"x": [1.0, 2.0], "y": [1.0, 2.0], "name": ["p", "q"], "g": ["a", "b"]})
    fig, ax = plt.subplots()
    point_labels(ax, df, x="x", y="y", text="name", hue="g", color={"a": "red", "b": "blue"})
    assert [t.get_color() for t in ax.texts] == ["red", "blue"]
    plt.close(fig)


def test_interval_bars_take_a_colour_per_hue_value_and_one_colour_for_all():
    df = pd.DataFrame(
        {"x": [1.0, 2.0], "y": [1.0, 2.0], "lo": [0.5, 1.5], "hi": [1.5, 2.5], "g": ["b", "a"]}
    )
    fig, ax = plt.subplots()
    out = interval_bars(
        ax, df, x="x", y="y", xerr=("lo", "hi"), hue="g", color={"a": "red", "b": "blue"}
    )
    assert out is ax
    first, second = ax.collections  # one collection per group, in the rows' order
    assert tuple(first.get_color()[0]) == to_rgba("blue")
    assert tuple(second.get_color()[0]) == to_rgba("red")
    plt.close(fig)

    fig, ax = plt.subplots()
    interval_bars(ax, df, x="x", y="y", xerr=("lo", "hi"), hue="g", color="green")
    assert {tuple(c.get_color()[0]) for c in ax.collections} == {to_rgba("green")}
    plt.close(fig)


# --- shaded_region ---


def test_a_closed_shaded_region_keeps_its_centred_text_and_returns_the_axes():
    fig, ax = plt.subplots()
    out = shaded_region(ax, x=(0, 2), y=(0, 4), text="low")
    assert out is ax
    rectangle = ax.patches[0]
    assert rectangle.get_bbox().extents.tolist() == [0, 0, 2, 4]
    assert rectangle.get_zorder() == 0
    assert rectangle.get_alpha() == 0.15
    assert ax.dataLim.extents.tolist() == [0, 0, 2, 4]  # a closed rectangle is in the data limits
    note = ax.texts[0]
    assert note.xy == (0.5, 0.5)  # the middle of the rectangle: matplotlib places it
    assert note.xycoords is rectangle
    assert (note.get_ha(), note.get_va()) == ("center", "center")
    assert note.get_fontsize() == 11
    assert note.get_zorder() == 1  # over a rectangle at the default level
    fig.canvas.draw()
    drawn = note.get_window_extent()
    expected = ax.transData.transform((1.0, 2.0))  # on linear axes: where the midpoint is drawn
    assert np.allclose([np.mean(drawn.intervalx), np.mean(drawn.intervaly)], expected, atol=1.0)
    plt.close(fig)


def test_the_centred_text_of_a_shaded_region_is_in_the_middle_of_what_is_drawn():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    shaded_region(ax, x=(1.0, 100.0), y=(0.0, 4.0), text="mid")
    fig.canvas.draw()
    drawn = ax.texts[0].get_window_extent()
    middle = ax.transData.inverted().transform((np.mean(drawn.intervalx), np.mean(drawn.intervaly)))
    # halfway across the drawn rectangle is 10 on a log axis, not the sides' mean (50.5)
    assert middle[0] == pytest.approx(10.0, rel=0.05)
    plt.close(fig)


def test_the_text_of_a_shaded_region_keeps_its_own_level():
    fig, ax = plt.subplots()
    shaded_region(ax, x=(0, 2), y=(0, 4), text="low", zorder=5)
    assert ax.patches[0].get_zorder() == 5
    assert ax.texts[0].get_zorder() == 1  # no level is computed from the rectangle's
    shaded_region(ax, x=(0, 2), y=(0, 4), text="low", zorder=5, text_style={"zorder": 6})
    assert ax.texts[1].get_zorder() == 6
    plt.close(fig)


def test_a_closed_shaded_region_widens_a_view_that_is_still_to_be_scaled():
    fig, ax = plt.subplots()
    ax.plot([1.0, 2.0], [0.2, 0.8])  # the view is scaled to this when it is next read
    shaded_region(ax, x=(0.0, 5.0), y=(0.0, 1.0))
    fig.canvas.draw()
    assert ax.get_xlim()[0] <= 0.0
    assert ax.get_xlim()[1] >= 5.0
    assert ax.get_ylim()[0] <= 0.0
    assert ax.get_ylim()[1] >= 1.0
    plt.close(fig)


def test_a_shaded_region_takes_its_sides_in_the_axis_units():
    days = [np.datetime64("2020-01-01"), np.datetime64("2020-03-01")]
    fig, ax = plt.subplots()
    ax.plot(days, [0.0, 1.0])
    shaded_region(ax, x=(days[0], days[1]), y=(0.2, 0.8))
    box = ax.patches[0].get_bbox()
    assert [box.x0, box.x1] == ax.convert_xunits(days).tolist()
    assert [box.y0, box.y1] == [0.2, 0.8]
    plt.close(fig)


def test_shaded_region_takes_the_cells_data_argument_and_draws_no_text_without_one():
    fig, ax = plt.subplots()
    shaded_region(ax, _DF, x=(0, 2), y=(0, 4), color="gold", alpha=0.3, zorder=5)
    rectangle = ax.patches[0]
    assert rectangle.get_facecolor() == to_rgba("gold", 0.3)
    assert rectangle.get_zorder() == 5
    assert not ax.texts
    plt.close(fig)


def test_shaded_region_text_in_an_anchor_corner_with_its_own_style():
    fig, ax = plt.subplots()
    shaded_region(
        ax, x=(0, 2), y=(0, 4), text="low", anchor="upper right", text_style={"fontsize": 8}
    )
    note = ax.texts[0]
    assert note.xy == (2, 4)
    assert (note.get_ha(), note.get_va()) == ("right", "top")
    assert note.xyann == (-4, -4)
    assert note.get_fontsize() == 8
    plt.close(fig)


def test_an_open_shaded_region_follows_the_limits_and_stays_out_of_the_data_limits():
    fig, ax = plt.subplots()
    ax.scatter([1.0, 4.0], [1.0, 4.0])
    shaded_region(ax, x=(None, 2.5), y=(None, 2.5), text="behind", anchor="lower left")
    assert ax.dataLim.x0 == 1.0  # the marks alone
    rectangle = ax.patches[0]
    assert isinstance(rectangle, _SidedRectangle)
    for xlim, ylim in (((-5, 5), (-2, 6)), ((0, 10), (1, 8))):
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        fig.canvas.draw()
        assert rectangle.get_bbox().extents.tolist() == [xlim[0], ylim[0], 2.5, 2.5]
        drawn = rectangle.get_window_extent()
        expected = ax.transData.transform([(xlim[0], ylim[0]), (2.5, 2.5)])
        assert np.allclose(drawn.extents, expected.ravel())
    # both lower-left sides are open: the text is anchored to the axes' corner
    note = ax.texts[0]
    assert note.xy == (0.0, 0.0)
    assert (note.get_ha(), note.get_va()) == ("left", "bottom")
    plt.close(fig)


def test_an_open_shaded_region_needs_an_anchor_for_its_text_and_a_known_one():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="shaded_region: a rectangle with a None side"):
        shaded_region(ax, x=(None, 2), y=(0, 4), text="t")
    with pytest.raises(ValueError, match=r"shaded_region: anchor must be one of .*'lower center'"):
        shaded_region(ax, x=(0, 2), y=(0, 4), text="t", anchor="middle")
    misspelt = {"colour": "red"}
    with pytest.raises(TypeError, match="colour"):
        shaded_region(ax, x=(0, 2), y=(0, 4), **misspelt)
    plt.close(fig)


def test_a_rectangle_off_any_axes_keeps_its_own_box():
    # no Axes, so no view limits to read the open sides from
    assert _SidedRectangle((None, 1.0), (0.0, None)).get_bbox().extents.tolist() == [0, 0, 1, 1]


@pytest.mark.parametrize(
    ("anchor", "point", "inside", "ha", "va"),
    [
        ("lower center", (0.5, 0.0), (0, 4), "center", "bottom"),
        ("upper center", (0.5, 1.0), (0, -4), "center", "top"),
        ("center left", (0.0, 0.5), (4, 0), "left", "center"),
        ("center right", (1.0, 0.5), (-4, 0), "right", "center"),
    ],
)
def test_shaded_region_text_at_the_middle_of_a_side(anchor, point, inside, ha, va):
    fig, ax = plt.subplots()
    shaded_region(ax, x=(0, 2), y=(0, 4), text="band", anchor=anchor)
    note = ax.texts[0]
    assert note.xy == point  # a fraction of the rectangle: matplotlib places it
    assert note.xycoords is ax.patches[0]
    assert note.xyann == inside  # 4 points inside the side
    assert (note.get_ha(), note.get_va()) == (ha, va)
    plt.close(fig)


def test_shaded_region_text_at_fractions_of_the_rectangle():
    fig, ax = plt.subplots()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    shaded_region(ax, x=(2, 6), y=(0, 8), text="at", anchor=(0.25, 0.75))
    shaded_region(ax, x=(2, 6), y=(0, 8), text="left", anchor=[0.0, 0.5], text_style={"ha": "left"})
    at, left = ax.texts
    assert at.xy == (0.25, 0.75)
    assert at.xycoords is ax.patches[0]
    assert (at.get_ha(), at.get_va()) == ("center", "center")
    assert left.get_ha() == "left"  # the caller's alignment over the centring
    fig.canvas.draw()
    drawn = at.get_window_extent()
    expected = ax.transData.transform((3.0, 6.0))  # a quarter across, three quarters up
    assert np.allclose([np.mean(drawn.intervalx), np.mean(drawn.intervaly)], expected, atol=1.0)
    plt.close(fig)


def test_the_text_of_an_open_band_sits_in_the_middle_of_what_is_visible_of_it():
    fig, ax = plt.subplots()
    ax.scatter([1.0, 9.0], [1.0, 9.0])
    shaded_region(ax, x=(None, 4.0), y=(None, None), text="low", anchor="lower center")
    shaded_region(ax, x=(4.0, None), y=(None, None), text="high", anchor=(0.5, 0.9))
    low, high = ax.texts
    for xlim in ((0, 10), (2, 20)):
        ax.set_xlim(xlim)
        ax.set_ylim(0, 10)
        fig.canvas.draw()
        low_at = ax.transData.inverted().transform(
            (np.mean(low.get_window_extent().intervalx), low.get_window_extent().y0)
        )
        high_box = high.get_window_extent()
        high_at = ax.transData.inverted().transform(
            (np.mean(high_box.intervalx), np.mean(high_box.intervaly))
        )
        # halfway between the view's edge and the cut-off, wherever the limits are
        assert low_at[0] == pytest.approx((xlim[0] + 4.0) / 2, abs=0.05)
        assert high_at == pytest.approx(((4.0 + xlim[1]) / 2, 9.0), abs=0.05)
    assert ax.dataLim.intervalx.tolist() == [1.0, 9.0]  # the bands are not in the data limits
    plt.close(fig)


def test_panel_letter_is_bold_at_the_upper_left_of_the_axes_unless_told_otherwise():
    fig, ax = plt.subplots()
    assert panel_letter(ax, letter="a") is ax
    panel_letter(ax, None, letter="B", x=-0.1, y=1.05, fontsize=12, va="bottom", color="red")
    usual, moved = ax.texts
    assert (usual.get_text(), usual.get_position()) == ("a", (0.02, 0.98))
    assert usual.get_transform() == ax.transAxes  # fractions of the Axes, passed on as given
    assert (usual.get_fontsize(), usual.get_fontweight()) == (24, "bold")
    assert (usual.get_ha(), usual.get_va()) == ("left", "top")
    assert moved.get_position() == (-0.1, 1.05)  # outside the Axes' upper left corner
    assert (moved.get_fontsize(), moved.get_va(), moved.get_color()) == (12, "bottom", "red")
    ax.set_xlim(0, 100)  # the letter stays with the Axes, not with the data
    fig.canvas.draw()
    corner = ax.transAxes.transform((0.02, 0.98))
    box = usual.get_window_extent()
    assert np.allclose((box.x0, box.y1), corner, atol=3.0)
    plt.close(fig)
