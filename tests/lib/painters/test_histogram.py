"""Unit tests for histogram_panel."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from matplotlib.patches import StepPatch

from idd_figures.lib.painters.histogram import histogram_panel

_DF = pd.DataFrame(
    {
        "v": [0.5, 1.5, 1.6, 2.5, 2.6, 2.7, np.nan, 9.0],
        "w": [1.0, 2.0, 2.0, 1.0, 1.0, np.nan, 5.0, 1.0],
    }
)
_EDGES = [0.0, 1.0, 2.0, 3.0]


def _shapes(ax):
    return [p for p in ax.patches if isinstance(p, StepPatch)]


def test_counts_the_values_inside_the_edges_and_returns_the_axes():
    fig, ax = plt.subplots()
    assert histogram_panel(ax, _DF, value="v", bins=_EDGES) is ax
    (shape,) = _shapes(ax)
    counts, edges, _ = shape.get_data()
    assert counts.tolist() == [1, 2, 3]  # 9.0 is outside the edges, NaN is left out
    assert edges.tolist() == _EDGES
    assert shape.get_fill()
    assert ax.get_ylim()[0] == 0.0  # the shape stands on zero
    plt.close(fig)


def test_weights_sum_per_bin_and_drop_rows_without_a_weight():
    fig, ax = plt.subplots()
    histogram_panel(ax, _DF, value="v", weights="w", bins=_EDGES)
    counts, _, _ = _shapes(ax)[0].get_data()
    assert counts.tolist() == [1.0, 4.0, 2.0]  # the 2.7 row has no weight
    plt.close(fig)


def test_density_scales_to_unit_area():
    fig, ax = plt.subplots()
    histogram_panel(ax, _DF, value="v", bins=_EDGES, density=True)
    counts, edges, _ = _shapes(ax)[0].get_data()
    assert float(np.sum(counts * np.diff(edges))) == pytest.approx(1.0)
    plt.close(fig)


def test_a_number_of_bins_spans_the_samples_own_range():
    fig, ax = plt.subplots()
    histogram_panel(ax, _DF, value="v", bins=4)
    counts, edges, _ = _shapes(ax)[0].get_data()
    assert len(counts) == 4
    assert (edges[0], edges[-1]) == (0.5, 9.0)
    assert counts.sum() == 7
    plt.close(fig)


def test_fill_outline_and_label_options():
    fig, ax = plt.subplots()
    histogram_panel(
        ax,
        _DF,
        value="v",
        bins=_EDGES,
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
    assert outline.get_zorder() == 4
    assert ax.get_legend_handles_labels()[1] == ["sample"]  # one entry, on the filled shape
    plt.close(fig)


def test_fill_false_draws_the_outline_alone_in_the_colour():
    fig, ax = plt.subplots()
    histogram_panel(ax, _DF, value="v", bins=_EDGES, fill=False, color="green", label="s")
    (outline,) = _shapes(ax)
    assert not outline.get_fill()
    assert outline.get_edgecolor() == to_rgba("green")
    assert ax.get_legend_handles_labels()[1] == ["s"]
    plt.close(fig)


def test_x_margin_zero_puts_the_outer_edges_on_the_axes_sides():
    fig, ax = plt.subplots()
    histogram_panel(ax, _DF, value="v", bins=_EDGES, x_margin=0, xlabel="value", ylabel="rows")
    assert ax.get_xlim() == (0.0, 3.0)
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("value", "rows")
    plt.close(fig)

    fig, ax = plt.subplots()
    histogram_panel(ax, _DF, value="v", bins=_EDGES)
    low, high = ax.get_xlim()
    assert low < 0.0 and high > 3.0  # matplotlib's own margin, left alone
    plt.close(fig)


def test_two_samples_overlay_on_one_axes():
    fig, ax = plt.subplots()
    histogram_panel(ax, _DF, value="v", bins=_EDGES, color="C0", alpha=0.5)
    histogram_panel(ax, _DF.assign(v=_DF["v"] + 0.5), value="v", bins=_EDGES, color="C1", alpha=0.5)
    first, second = _shapes(ax)
    assert first.get_data()[0].tolist() == [1, 2, 3]
    assert second.get_data()[0].tolist() == [0, 1, 3]  # 1.0 | 2.0, 2.1 and 3.0 (last edge closed)
    plt.close(fig)


def test_an_empty_sample_draws_nothing():
    fig, ax = plt.subplots()
    histogram_panel(ax, pd.DataFrame({"v": [np.nan, np.inf]}), value="v", density=True)
    assert not _shapes(ax)
    plt.close(fig)


# --- the x scale is read from the Axes, never set -----------------------------------

_POSITIVE = pd.DataFrame({"v": [1.0, 3.0, 10.0, 30.0, 100.0, 1000.0]})


def test_a_number_of_bins_on_a_log_axis_is_even_in_log_space():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    histogram_panel(ax, _POSITIVE, value="v", bins=3)
    counts, edges, _ = _shapes(ax)[0].get_data()
    assert edges.tolist() == pytest.approx([1.0, 10.0, 100.0, 1000.0])
    assert counts.tolist() == [2, 2, 2]
    assert ax.get_xscale() == "log"
    plt.close(fig)


def test_the_painter_does_not_set_the_scale():
    fig, ax = plt.subplots()
    histogram_panel(ax, _POSITIVE, value="v", bins=3)
    _, edges, _ = _shapes(ax)[0].get_data()
    assert ax.get_xscale() == "linear"
    assert np.diff(edges).tolist() == pytest.approx([333.0] * 3)
    plt.close(fig)


def test_edges_are_used_as_given_on_a_log_axis():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    histogram_panel(ax, _POSITIVE, value="v", bins=[1.0, 50.0, 2000.0])
    counts, edges, _ = _shapes(ax)[0].get_data()
    assert edges.tolist() == [1.0, 50.0, 2000.0]
    assert counts.tolist() == [4, 2]
    plt.close(fig)


def test_a_value_that_is_not_positive_raises_on_a_log_axis():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    with pytest.raises(ValueError, match="not positive"):
        histogram_panel(ax, pd.DataFrame({"v": [0.0, 1.0, 10.0]}), value="v", bins=3)
    histogram_panel(ax, pd.DataFrame({"v": [0.0, 1.0, 10.0]}), value="v", bins=[0.5, 5.0, 50.0])
    assert _shapes(ax)[0].get_data()[0].tolist() == [1, 1]  # with edges, 0 is simply outside
    plt.close(fig)


def test_one_distinct_value_on_a_log_axis_gets_a_decade_of_bins():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    histogram_panel(ax, pd.DataFrame({"v": [10.0, 10.0]}), value="v", bins=2)
    counts, edges, _ = _shapes(ax)[0].get_data()
    assert edges.tolist() == pytest.approx([10**0.5, 10.0, 10**1.5])
    assert counts.sum() == 2
    plt.close(fig)


def test_a_number_of_bins_on_another_scale_needs_the_edges():
    fig, ax = plt.subplots()
    ax.set_xscale("symlog")
    with pytest.raises(ValueError, match="pass the bin edges"):
        histogram_panel(ax, _POSITIVE, value="v", bins=3)
    histogram_panel(ax, _POSITIVE, value="v", bins=[0.0, 20.0, 2000.0])
    assert _shapes(ax)[0].get_data()[0].tolist() == [3, 3]
    plt.close(fig)
