"""Unit tests for histogram_panel."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from matplotlib.patches import StepPatch

from idd_figures.lib.helpers.histogram import histogram_bins
from idd_figures.lib.painters.histogram import histogram_panel

_BINS = pd.DataFrame({"left": [0.0, 1.0, 2.0], "right": [1.0, 2.0, 3.0], "height": [1.0, 2.0, 3.0]})


def _shapes(ax):
    return [p for p in ax.patches if isinstance(p, StepPatch)]


def test_draws_the_bins_it_is_handed_and_returns_the_axes():
    fig, ax = plt.subplots()
    assert histogram_panel(ax, _BINS) is ax
    (shape,) = _shapes(ax)
    heights, edges, _ = shape.get_data()
    assert heights.tolist() == [1.0, 2.0, 3.0]
    assert edges.tolist() == [0.0, 1.0, 2.0, 3.0]
    assert shape.get_fill()
    assert ax.get_ylim()[0] == 0.0  # the shape stands on zero
    plt.close(fig)


def test_the_columns_are_named_by_arguments():
    fig, ax = plt.subplots()
    renamed = _BINS.rename(columns={"left": "from", "right": "to", "height": "n"})
    histogram_panel(ax, renamed, left="from", right="to", height="n")
    assert _shapes(ax)[0].get_data()[0].tolist() == [1.0, 2.0, 3.0]
    plt.close(fig)


def test_draws_what_the_helper_returns():
    sample = pd.DataFrame({"v": [0.5, 1.5, 1.6, 2.5, 2.6, 2.7]})
    fig, ax = plt.subplots()
    histogram_panel(ax, histogram_bins(sample, value="v", bins=[0.0, 1.0, 2.0, 3.0]))
    heights, edges, _ = _shapes(ax)[0].get_data()
    assert heights.tolist() == [1.0, 2.0, 3.0]
    assert edges.tolist() == [0.0, 1.0, 2.0, 3.0]
    plt.close(fig)


def test_fill_outline_and_label_options():
    fig, ax = plt.subplots()
    histogram_panel(
        ax,
        _BINS,
        color="red",
        alpha=0.5,
        outline="black",
        outline_lw=2.0,
        label="sample",
        zorder=3,
    )
    filled, outline = _shapes(ax)
    assert filled.get_facecolor() == to_rgba("red", 0.5)
    assert filled.get_zorder() == 3
    assert not outline.get_fill()
    assert outline.get_edgecolor() == to_rgba("black")
    assert outline.get_linewidth() == 2.0
    assert outline.get_zorder() == 2  # outline_zorder's default: no level is computed from zorder
    assert ax.get_legend_handles_labels()[1] == ["sample"]  # one entry, on the filled shape
    plt.close(fig)


def test_the_outline_sits_at_its_own_level():
    fig, ax = plt.subplots()
    histogram_panel(ax, _BINS, outline="black")
    filled, outline = _shapes(ax)
    assert (filled.get_zorder(), outline.get_zorder()) == (1, 2)  # the outline over the fill
    plt.close(fig)
    fig, ax = plt.subplots()
    histogram_panel(ax, _BINS, outline="black", zorder=3, outline_zorder=3.5)
    filled, outline = _shapes(ax)
    assert (filled.get_zorder(), outline.get_zorder()) == (3, 3.5)
    plt.close(fig)
    fig, ax = plt.subplots()
    histogram_panel(ax, _BINS, fill=False, outline_zorder=6)
    (outline,) = _shapes(ax)
    assert outline.get_zorder() == 6
    plt.close(fig)


def test_fill_false_draws_the_outline_alone_in_the_colour():
    fig, ax = plt.subplots()
    histogram_panel(ax, _BINS, fill=False, color="green", label="s")
    (outline,) = _shapes(ax)
    assert not outline.get_fill()
    assert outline.get_edgecolor() == to_rgba("green")
    assert ax.get_legend_handles_labels()[1] == ["s"]
    plt.close(fig)


def test_the_painter_sets_nothing_on_the_axes():
    fig, ax = plt.subplots()
    histogram_panel(ax, _BINS)
    low, high = ax.get_xlim()
    assert low < 0.0 and high > 3.0  # matplotlib's own margin, left alone
    assert (ax.get_xlabel(), ax.get_ylabel(), ax.get_xscale()) == ("", "", "linear")
    plt.close(fig)


def test_two_samples_overlay_on_one_axes():
    fig, ax = plt.subplots()
    histogram_panel(ax, _BINS, color="C0", alpha=0.5)
    histogram_panel(ax, _BINS.assign(height=[0.0, 1.0, 3.0]), color="C1", alpha=0.5)
    first, second = _shapes(ax)
    assert first.get_data()[0].tolist() == [1.0, 2.0, 3.0]
    assert second.get_data()[0].tolist() == [0.0, 1.0, 3.0]
    plt.close(fig)


def test_a_frame_without_rows_draws_nothing():
    fig, ax = plt.subplots()
    histogram_panel(ax, _BINS.iloc[:0])
    assert not _shapes(ax)
    plt.close(fig)


def test_bins_that_do_not_adjoin_raise():
    fig, ax = plt.subplots()
    two_samples = pd.concat([_BINS, _BINS], ignore_index=True)
    with pytest.raises(ValueError, match="in order and adjoining"):
        histogram_panel(ax, two_samples)
    plt.close(fig)
