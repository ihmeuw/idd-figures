"""Unit tests for scatter_panel's options (the base behaviour is covered in test_painters)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize, to_rgba

from idd_figures.lib.colors import category_codes
from idd_figures.lib.helpers.scatter import jitter
from idd_figures.lib.painters.annotations import interval_bars, point_labels, reference_lines
from idd_figures.lib.painters.scatter import plot_scatter, scatter_panel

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


def test_plot_scatter_ref_lines_keep_their_look():
    fig, ax = plt.subplots()
    plot_scatter(_DF, ax=ax, x="x", y="y", ref_lines={"h": 0, "v": 0})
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
        plot_scatter(_DF, ax=ax, x="x", y="y", ref_lines={"h": 0, "identity": True})
    plt.close(fig)


@pytest.mark.parametrize("gone", [{"ref_lines": {"h": 0}}, {"shade": {"x": (0, 2), "y": (0, 4)}}])
def test_the_painter_draws_the_dots_only_lines_and_shade_are_not_its_options(gone):
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y")
    assert len(ax.collections) == 1
    assert not ax.lines
    assert not ax.patches
    with pytest.raises(TypeError, match=next(iter(gone))):
        scatter_panel(ax, _DF, x="x", y="y", **gone)
    plt.close(fig)


def test_plot_scatter_puts_the_shade_under_the_marks_and_the_lines_after_them():
    fig, ax = plt.subplots()
    out = plot_scatter(
        _DF,
        ax=ax,
        x="x",
        y="y",
        title="t",
        shade={"x": (0, 2), "y": (0, 4), "text": "low"},
        ref_lines={"h": [0, 1], "v": 2},
    )
    assert out is ax
    assert ax.get_title() == "t"
    assert ax.patches[0].get_zorder() == 0  # the rectangle
    assert ax.texts[0].get_text() == "low"
    assert ax.collections[0].get_zorder() == 2  # the dots
    assert [tuple(line.get_ydata()) for line in ax.lines[:2]] == [(0, 0), (1, 1)]
    assert tuple(ax.lines[2].get_xdata()) == (2, 2)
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


def test_the_painter_no_longer_jitters_labels_or_computes_sizes():
    fig, ax = plt.subplots()
    for gone in ({"jitter": 0.2}, {"seed": 3}, {"xlabel": "x"}, {"ylabel": "y"}):
        with pytest.raises(TypeError, match=next(iter(gone))):
            scatter_panel(ax, _DF, x="x", y="y", **gone)
    with pytest.raises(TypeError, match="computed before the painter"):
        scatter_panel(ax, _DF, x="x", y="y", size=("v", np.sqrt))
    plt.close(fig)


def test_size_is_a_number_or_a_column():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", size=12)
    scatter_panel(ax, _DF.assign(dot=_DF["v"] + 1), x="x", y="y", size="dot")
    scatter_panel(ax, _DF, x="x", y="y", s_default=7)
    fixed, by_column, default = ax.collections
    assert fixed.get_sizes().tolist() == [12]
    assert by_column.get_sizes().tolist() == [1.0, 6.0, 11.0, 6.0]
    assert default.get_sizes().tolist() == [7]
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("", "")
    plt.close(fig)


def test_plot_scatter_labels_the_axes_it_makes():
    ax = plot_scatter(_DF, x="x", y="y", xlabel="first", ylabel="second", title="both")
    assert (ax.get_xlabel(), ax.get_ylabel(), ax.get_title()) == ("first", "second", "both")
    plt.close(ax.figure)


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
    moved = jitter(df, {"slot": 0.15})
    scatter_panel(ax, moved, x="slot", y="value", s_default=6, alpha=0.5, linewidths=0)
    scatter_panel(
        ax, centres, x="slot", y="mid", marker="_", s_default=400, color="black", edgecolors=None
    )
    dots, marks = ax.collections
    assert np.all(np.abs(np.asarray(dots.get_offsets())[:, 0] - df["slot"]) <= 0.15)
    assert len(marks.get_offsets()) == 2
    plt.close(fig)


def test_without_hue_order_the_groups_follow_the_first_appearance_in_the_rows():
    fig, ax = plt.subplots()
    scatter_panel(ax, _DF, x="x", y="y", hue="g", colors={"a": "red", "b": "blue", "c": "green"})
    assert [c.get_label() for c in ax.collections] == ["b", "a", "c"]
    assert [len(c.get_offsets()) for c in ax.collections] == [2, 1, 1]
    plt.close(fig)
