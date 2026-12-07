"""Unit tests for the bar painters' options (range_bars_panel's base behaviour is in test_painters)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import LineCollection, PathCollection

from idd_figures.lib.painters.bars import range_bars_panel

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
    # two groups x two bars: one range line each (plus none for the absolute form)
    assert len(ax.lines) == 4
    assert [t.get_text() for t in ax.get_xticklabels()] == ["1", "2"]  # ordered by treated median
    plt.close(fig)


def test_a_frame_without_the_name_column_is_labelled_by_group_id():
    # before pair_col/name_col were options, a frame without "group_name" raised a KeyError
    fig, ax = plt.subplots()
    range_bars_panel(ax, _STATS, **_KW)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["1", "2"]
    plt.close(fig)


def test_name_col_and_tick_options_set_the_tick_labels():
    fig, ax = plt.subplots()
    range_bars_panel(ax, _STATS, name_col="label", tick_rotation=45, tick_fontsize=11, **_KW)
    ticks = ax.get_xticklabels()
    assert [t.get_text() for t in ticks] == ["one", "two"]
    assert ticks[0].get_rotation() == 45
    assert ticks[0].get_fontsize() == 11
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


def test_ylabel_labels_both_forms_and_relative_keeps_its_default():
    fig, (absolute, relative, named) = plt.subplots(1, 3)
    range_bars_panel(absolute, _STATS, ylabel="years", **_KW)
    range_bars_panel(relative, _STATS, relative=True, **_KW)
    range_bars_panel(named, _STATS, relative=True, ylabel="ratio", **_KW)
    assert absolute.get_ylabel() == "years"
    assert relative.get_ylabel() == "relative to group mean"
    assert named.get_ylabel() == "ratio"
    plt.close(fig)
