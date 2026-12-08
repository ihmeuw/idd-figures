"""Unit tests for scatter_panel's options (the base behaviour is covered in test_painters)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize, to_rgba

from idd_figures.lib.colors import category_codes
from idd_figures.lib.painters.annotations import interval_bars, point_labels, reference_lines
from idd_figures.lib.painters.scatter import _OpenRectangle, scatter_panel

_DF = pd.DataFrame(
    {
        "x": [1.0, 2.0, 3.0, 4.0],
        "y": [2.0, 4.0, 1.0, 3.0],
        "lo": [0.5, 1.5, 2.5, 3.5],
        "hi": [1.5, 2.5, 3.5, 4.5],
        "g": ["b", "a", "b", "c"],
        "v": [0.0, 5.0, 10.0, 5.0],
        "name": ["p", "q", "r", "s"],
        "flag": [True, False, False, True],
    }
)


def _segments(collection):
    return [np.asarray(s).tolist() for s in collection.get_segments()]


def test_legacy_ref_lines_keep_their_look():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", ref_lines={"h": 0, "v": 0})
    horizontal, vertical = ax.lines
    for line in (horizontal, vertical):
        assert line.get_color() == "grey"
        assert line.get_linestyle() == "--"
        assert line.get_linewidth() == 0.8
        assert line.get_zorder() == 1
    assert horizontal.get_alpha() is None
    assert vertical.get_alpha() == 0.5
    plt.close(fig)


def test_other_reference_lines_are_a_separate_call_and_other_keys_raise():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y")
    reference_lines(ax, identity=True, color="black")
    reference_lines(ax, v=[2.5], linestyle=":", alpha=1.0)
    identity, vertical = ax.lines
    assert identity.get_color() == "black"
    assert vertical.get_linestyle() == ":"
    assert vertical.get_alpha() == 1.0
    with pytest.raises(ValueError, match="identity"):
        scatter_panel(ax, _DF, x="x", y="y", ref_lines={"h": 0, "identity": True})
    plt.close(fig)


def test_hue_order_sets_draw_order_and_legend_entries():
    fig, ax = plt.subplots()
    scatter_panel(
        ax,
        _DF,
        x="x",
        y="y",
        hue="g",
        colors={"a": "red", "b": "blue"},
        hue_order=["b", "z", "a"],
        missing_color="0.8",
    )
    assert [c.get_label() for c in ax.collections] == ["b", "z", "a"]
    assert [len(c.get_offsets()) for c in ax.collections] == [2, 0, 1]  # "c" is unlisted
    plt.close(fig)


def test_missing_color_colours_a_group_the_palette_lacks():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", hue="g", colors={"a": "red"}, missing_color="0.8")
    by_label = {c.get_label(): c for c in ax.collections}
    assert tuple(by_label["a"].get_facecolor()[0]) == to_rgba("red")
    assert tuple(by_label["b"].get_facecolor()[0]) == to_rgba("0.8")
    plt.close(fig)


def test_color_col_maps_values_and_a_shared_norm_gives_shared_colours():
    norm = Normalize(0, 10)
    fig, (ax1, ax2) = plt.subplots(1, 2)
    scatter_panel(ax1, _DF, x="x", y="y", color_col="v", cmap="viridis", norm=norm)
    scatter_panel(ax2, _DF.iloc[:2], x="x", y="y", color_col="v", cmap="viridis", norm=norm)
    fig.canvas.draw()
    first, second = ax1.collections[0], ax2.collections[0]
    assert first.get_array().tolist() == _DF["v"].tolist()
    # the value 5.0 is row 1 in both panels and is the same colour in both
    assert np.allclose(first.get_facecolor()[1], second.get_facecolor()[1])
    plt.close(fig)


def test_color_col_and_hue_together_raise():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="give one"):
        scatter_panel(ax, _DF, x="x", y="y", color_col="v", hue="g", colors={"a": "red"})
    plt.close(fig)


def test_intervals_are_a_separate_call_drawn_under_the_marks():
    fig, ax = plt.subplots()
    interval_bars(
        ax, _DF, x="x", y="y", xerr=("lo", "hi"), yerr=("lo", "hi"), color="red", linewidth=2.0
    )
    scatter_panel(ax, _DF, x="x", y="y")
    horizontal, vertical, marks = ax.collections
    assert _segments(horizontal)[0] == [[0.5, 2.0], [1.5, 2.0]]
    assert _segments(vertical)[0] == [[1.0, 0.5], [1.0, 1.5]]
    assert tuple(horizontal.get_color()[0]) == to_rgba("red")
    assert horizontal.get_linewidth()[0] == 2.0
    assert horizontal.get_zorder() < marks.get_zorder()
    plt.close(fig)


def test_interval_bars_where_selects_rows():
    fig, ax = plt.subplots()
    out = interval_bars(ax, _DF, x="x", y="y", xerr=("lo", "hi"), where="flag")
    assert out is ax
    assert len(_segments(ax.collections[0])) == 2
    plt.close(fig)


def test_jitter_is_seeded_bounded_and_leaves_the_frame_alone():
    before = _DF.copy()
    offsets = []
    for _ in range(2):
        fig, ax = plt.subplots()
        scatter_panel(ax, _DF, x="x", y="y", jitter=0.2, seed=3)
        offsets.append(np.asarray(ax.collections[0].get_offsets()))
        plt.close(fig)
    assert np.array_equal(offsets[0], offsets[1])
    assert np.all(np.abs(offsets[0][:, 0] - _DF["x"]) <= 0.2)
    assert np.any(offsets[0][:, 0] != _DF["x"])
    assert np.array_equal(offsets[0][:, 1], _DF["y"])
    pd.testing.assert_frame_equal(_DF, before)


def test_jitter_pair_moves_y():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", jitter=(0.0, 0.3))
    moved = np.asarray(ax.collections[0].get_offsets())
    assert np.array_equal(moved[:, 0], _DF["x"])
    assert np.any(moved[:, 1] != _DF["y"])
    assert np.all(np.abs(moved[:, 1] - _DF["y"]) <= 0.3)
    plt.close(fig)


def test_rasterized_reaches_the_marks():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", rasterized=True)
    assert ax.collections[0].get_rasterized()
    plt.close(fig)


def test_text_beside_chosen_points_is_a_separate_call():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y")
    point_labels(ax, _DF, x="x", y="y", text="name", where="flag", fontsize=9)
    assert [t.get_text() for t in ax.texts] == ["p", "s"]
    assert ax.texts[0].get_fontsize() == 9
    plt.close(fig)


def test_closed_shade_keeps_its_centred_text():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", shade={"x": (0, 2), "y": (0, 4), "text": "low"})
    note = ax.texts[0]
    assert note.get_position() == (1.0, 2.0)
    assert (note.get_ha(), note.get_va()) == ("center", "center")
    assert note.get_fontsize() == 11
    plt.close(fig)


def test_shade_text_in_an_anchor_corner_with_its_own_style():
    fig, ax = plt.subplots()
    scatter_panel(
        ax,
        _DF,
        x="x",
        y="y",
        shade={
            "x": (0, 2),
            "y": (0, 4),
            "text": "low",
            "anchor": "upper right",
            "text_style": {"fontsize": 8},
        },
    )
    note = ax.texts[0]
    assert note.xy == (2, 4)
    assert (note.get_ha(), note.get_va()) == ("right", "top")
    assert note.xyann == (-4, -4)
    assert note.get_fontsize() == 8
    plt.close(fig)


def test_open_shade_follows_the_limits_and_stays_out_of_the_data_limits():
    fig, ax = plt.subplots()
    scatter_panel(
        ax,
        _DF,
        x="x",
        y="y",
        shade={"x": (None, 2.5), "y": (None, 2.5), "text": "behind", "anchor": "lower left"},
    )
    assert ax.dataLim.x0 == 1.0  # the marks alone
    rectangle = ax.patches[0]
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


def test_open_shade_text_needs_an_anchor():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="anchor"):
        scatter_panel(ax, _DF, x="x", y="y", shade={"x": (None, 2), "y": (0, 4), "text": "t"})
    plt.close(fig)


@pytest.mark.parametrize(
    "shade",
    [
        {"x": (0, 2), "y": (0, 4), "colour": "red"},
        {"x": (0, 2), "y": (0, 4), "text": "t", "anchor": "middle"},
    ],
)
def test_shade_rejects_unknown_keys_and_anchors(shade):
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="shade:"):
        scatter_panel(ax, _DF, x="x", y="y", shade=shade)
    plt.close(fig)


# --- the charts that are compositions of scatter_panel, not painters of their own ---


def test_dot_interval_chart_is_intervals_then_hollow_dots_on_category_codes():
    names = ["north", "south", "east", "west"]
    df = _DF.assign(row=category_codes(names, names))
    fig, ax = plt.subplots()
    interval_bars(ax, df, x="x", y="row", xerr=("lo", "hi"))
    scatter_panel(ax, df, x="x", y="row", color="white", edgecolors="C0", linewidths=1.0)
    ax.set_yticks(range(len(names)), names)
    intervals, dots = ax.collections
    assert len(_segments(intervals)) == 4
    assert tuple(dots.get_facecolor()[0]) == to_rgba("white")  # a hollow dot
    assert tuple(dots.get_edgecolor()[0]) == to_rgba("C0")
    plt.close(fig)


def test_dumbbell_is_a_segment_and_two_scatters_and_the_segment_runs_either_way():
    df = pd.DataFrame({"row": [0.0, 1.0], "start": [1.0, 5.0], "end": [3.0, 2.0]})
    fig, ax = plt.subplots()
    interval_bars(ax, df, x="start", y="row", xerr=("start", "end"))
    scatter_panel(ax, df, x="start", y="row", color="0.5")
    scatter_panel(ax, df, x="end", y="row", color="C0")
    segment, starts, ends = ax.collections
    # row 1 ends below its start; the segment is drawn all the same
    assert _segments(segment) == [[[1.0, 0.0], [3.0, 0.0]], [[5.0, 1.0], [2.0, 1.0]]]
    assert len(starts.get_offsets()) == len(ends.get_offsets()) == 2
    plt.close(fig)


def test_strip_chart_is_a_jittered_scatter_with_a_centre_mark():
    rng = np.random.default_rng(0)
    names = ["a", "b"]
    df = pd.DataFrame({"label": np.repeat(names, 20), "value": rng.normal(size=40)})
    df["slot"] = category_codes(df["label"], names)
    centres = df.groupby("label", as_index=False).agg(slot=("slot", "first"), mid=("value", "mean"))
    fig, ax = plt.subplots()
    scatter_panel(ax, df, x="slot", y="value", jitter=0.15, s_default=6, alpha=0.5, linewidths=0)
    scatter_panel(
        ax, centres, x="slot", y="mid", marker="_", s_default=400, color="black", edgecolors=None
    )
    dots, marks = ax.collections
    assert np.all(np.abs(np.asarray(dots.get_offsets())[:, 0] - df["slot"]) <= 0.15)
    assert len(marks.get_offsets()) == 2
    plt.close(fig)


def test_an_open_rectangle_off_any_axes_keeps_its_own_box():
    # no Axes, so no view limits to read the open sides from
    assert _OpenRectangle((None, 1.0), (0.0, None)).get_bbox().extents.tolist() == [0, 0, 1, 1]


def test_without_hue_order_the_groups_follow_the_first_appearance_in_the_rows():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", hue="g", colors={"a": "red", "b": "blue", "c": "green"})
    assert [c.get_label() for c in ax.collections] == ["b", "a", "c"]
    assert [len(c.get_offsets()) for c in ax.collections] == [2, 1, 1]
    plt.close(fig)
