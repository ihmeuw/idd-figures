"""Unit tests for trajectory_panel's options (the base behaviour is covered in test_painters)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

from idd_figures.lib.helpers.order import sort_within
from idd_figures.lib.painters.annotations import interval_bars, point_labels
from idd_figures.lib.painters.trajectory import plot_trajectory, trajectory_panel

_DF = pd.DataFrame(
    {
        "x": [1.0, 2.0, 3.0, 4.0, 1.5, 2.5, 3.5],
        "y": [1.0, 3.0, 2.0, 4.0, 2.0, 2.5, 1.0],
        "t": [2000, 2010, 2020, 2030, 2000, 2010, 2020],
        "unit": ["a", "a", "a", "a", "b", "b", "b"],
        "decade": [True, False, True, False, True, False, True],
        "lo": [0.5, 1.5, 2.5, 3.5, 1.0, 2.0, 3.0],
        "hi": [1.5, 2.5, 3.5, 4.5, 2.0, 3.0, 4.0],
        "is_end": [True, False, False, True, True, False, True],
        "name": ["a0", "a1", "a2", "a3", "b0", "b1", "b2"],
    }
)
_A = _DF[_DF["unit"] == "a"]
_KW = {"x": "x", "y": "y"}  # the rows are in the order of t: the painter joins them as they run


def test_the_line_its_markers_and_its_ends_each_sit_at_a_level_of_their_own():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, **_KW)
    along, first, last = ax.collections
    levels = [ax.lines[0].get_zorder(), along.get_zorder(), first.get_zorder(), last.get_zorder()]
    assert levels == [2, 3, 4, 4]  # the defaults: each over the one before
    plt.close(fig)

    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, zorder=7, marker_zorder=7.5, end_zorder=9, **_KW)
    along, first, last = ax.collections
    levels = [ax.lines[0].get_zorder(), along.get_zorder(), first.get_zorder(), last.get_zorder()]
    assert levels == [7, 7.5, 9, 9]
    plt.close(fig)

    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, zorder=7, **_KW)  # the line alone is raised: nothing follows it
    along, first, _ = ax.collections
    assert (ax.lines[0].get_zorder(), along.get_zorder(), first.get_zorder()) == (7, 3, 4)
    plt.close(fig)


def test_alpha_reaches_the_line_and_its_markers_and_leaves_the_ends_opaque():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, alpha=0.3, **_KW)
    assert ax.lines[0].get_alpha() == 0.3
    along, first, last = ax.collections
    assert along.get_alpha() == 0.3
    assert first.get_alpha() is None
    assert last.get_alpha() is None
    plt.close(fig)


def test_marker_s_none_draws_the_line_and_the_ends_only():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, marker_s=None, **_KW)
    assert len(ax.lines) == 1
    assert len(ax.collections) == 2  # the two end markers
    plt.close(fig)


def test_marker_where_selects_the_rows_that_get_a_marker():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, marker_where="decade", end_markers=None, **_KW)
    (along,) = ax.collections
    assert np.asarray(along.get_offsets()).tolist() == [[1.0, 1.0], [3.0, 2.0]]
    plt.close(fig)


def test_end_values_choose_the_rows_that_get_the_end_markers():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, marker_s=None, end_col="t", end_values=(2010, 2020), **_KW)
    first, last = ax.collections
    assert np.asarray(first.get_offsets()).tolist() == [[2.0, 3.0]]
    assert np.asarray(last.get_offsets()).tolist() == [[3.0, 2.0]]
    plt.close(fig)


def test_without_end_values_the_end_markers_are_on_the_first_and_last_row():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _A.iloc[[2, 0, 3, 1]], marker_s=None, **_KW)
    first, last = ax.collections
    assert np.asarray(first.get_offsets()).tolist() == [[3.0, 2.0]]  # the rows' order, not t's
    assert np.asarray(last.get_offsets()).tolist() == [[2.0, 3.0]]
    plt.close(fig)


def test_end_col_and_end_values_come_together():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="given together"):
        trajectory_panel(ax, _A, end_values=(2010, 2020), **_KW)
    with pytest.raises(ValueError, match="given together"):
        trajectory_panel(ax, _A, end_col="t", **_KW)
    plt.close(fig)


def test_the_painter_joins_the_rows_in_the_order_given_and_does_not_sort():
    shuffled = _A.iloc[[2, 0, 3, 1]]
    fig, ax = plt.subplots()
    trajectory_panel(ax, shuffled, **_KW)
    assert ax.lines[0].get_xdata().tolist() == [3.0, 1.0, 4.0, 2.0]
    with pytest.raises(TypeError, match="order"):
        trajectory_panel(ax, shuffled, **{**_KW, "order": "t"})  # ordering rows is the caller's
    plt.close(fig)


def test_plot_trajectory_sorts_each_path_by_order_and_reads_end_values_from_it():
    shuffled = _DF.iloc[[6, 2, 0, 5, 3, 1, 4]]  # b appears first
    ax = plot_trajectory(
        shuffled, x="x", y="y", order="t", group="unit", marker_s=None, end_values=(2010, 2020)
    )
    assert [line.get_xdata().tolist() for line in ax.lines] == [
        [1.5, 2.5, 3.5],
        [1.0, 2.0, 3.0, 4.0],
    ]
    ends = [np.asarray(marks.get_offsets()).tolist() for marks in ax.collections]
    assert ends == [[[2.5, 2.5]], [[3.5, 1.0]], [[2.0, 3.0]], [[3.0, 2.0]]]  # b's two, then a's
    plt.close(ax.figure)
    ax = plot_trajectory(shuffled[shuffled["unit"] == "a"], x="x", y="y")  # no order: as they run
    assert ax.lines[0].get_xdata().tolist() == [3.0, 1.0, 4.0, 2.0]
    plt.close(ax.figure)


def test_end_hollow_gives_a_white_face_and_an_edge_in_the_path_colour():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _A, marker_s=None, color="red", end_hollow=(True, False), **_KW)
    first, last = ax.collections
    assert tuple(first.get_facecolor()[0]) == to_rgba("white")
    assert tuple(first.get_edgecolor()[0]) == to_rgba("red")
    assert tuple(last.get_facecolor()[0]) == to_rgba("red")
    assert tuple(last.get_edgecolor()[0]) == to_rgba("k")
    plt.close(fig)


def test_intervals_follow_the_paths_colours_as_a_separate_call():
    colors = {"a": "red", "b": "blue"}
    fig, ax = plt.subplots()
    trajectory_panel(ax, _DF, group="unit", colors=colors, marker_s=None, end_markers=None, **_KW)
    interval_bars(
        ax,
        _DF,
        x="x",
        y="y",
        xerr=("lo", "hi"),
        where="is_end",
        hue="unit",
        color=colors,
        linewidth=2.0,
        alpha=0.6,
    )
    bars_a, bars_b = ax.collections
    assert len(bars_a.get_segments()) == 2
    assert np.asarray(bars_a.get_segments()[0]).tolist() == [[0.5, 1.0], [1.5, 1.0]]
    assert tuple(bars_a.get_color()[0]) == to_rgba("red", 0.6)
    assert tuple(bars_b.get_color()[0]) == to_rgba("blue", 0.6)
    assert bars_a.get_linewidth()[0] == 2.0
    plt.close(fig)


def test_text_follows_the_paths_colours_as_a_separate_call():
    colors = {"a": "red", "b": "blue"}
    fig, ax = plt.subplots()
    trajectory_panel(ax, _DF, group="unit", colors=colors, **_KW)
    point_labels(
        ax, _DF, x="x", y="y", text="name", where="is_end", hue="unit", color=colors, fontsize=8
    )
    assert [t.get_text() for t in ax.texts] == ["a0", "a3", "b0", "b2"]
    assert [t.get_color() for t in ax.texts] == ["red", "red", "blue", "blue"]
    assert ax.texts[0].get_fontsize() == 8
    plt.close(fig)


def test_labels_give_the_lines_their_legend_entries():
    fig, ax = plt.subplots()
    trajectory_panel(ax, _DF, group="unit", labels={"a": "Unit A"}, **_KW)
    _, names = ax.get_legend_handles_labels()
    assert names == ["Unit A"]  # "b" has no label, so no entry
    plt.close(fig)


def test_paths_follow_the_first_appearance_in_the_rows_or_group_order():
    labels = {"a": "A", "b": "B"}
    fig, ax = plt.subplots()
    backwards = sort_within(_DF.iloc[::-1], "t", within="unit")  # b first, each path by t
    trajectory_panel(ax, backwards, group="unit", labels=labels, **_KW)
    assert [line.get_label() for line in ax.lines] == ["B", "A"]
    assert ax.get_legend_handles_labels()[1] == ["B", "A"]
    assert ax.lines[0].get_xdata().tolist() == [1.5, 2.5, 3.5]
    plt.close(fig)
    fig, ax = plt.subplots()
    trajectory_panel(ax, backwards, group="unit", group_order=["a", "b"], labels=labels, **_KW)
    assert [line.get_label() for line in ax.lines] == ["A", "B"]
    plt.close(fig)
    fig, ax = plt.subplots()
    trajectory_panel(ax, _DF, group="unit", group_order=["b"], labels=labels, **_KW)
    assert [line.get_label() for line in ax.lines] == ["B"]  # a group not listed is not drawn
    plt.close(fig)
