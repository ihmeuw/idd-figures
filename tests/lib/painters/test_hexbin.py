"""Unit tests for hexbin_panel."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import LogNorm

from idd_figures.lib.painters.hexbin import hexbin_panel

_RNG = np.random.default_rng(0)
_DF = pd.DataFrame(
    {
        "x": np.append(_RNG.normal(size=500), [np.nan, 0.0]),
        "y": np.append(_RNG.normal(size=500), [0.0, np.nan]),
        "z": np.append(np.full(500, 2.0), [9.0, 9.0]),
    }
)


def test_bins_count_the_complete_rows_and_return_the_axes():
    fig, ax = plt.subplots()
    assert hexbin_panel(ax, _DF, x="x", y="y", gridsize=10) is ax
    (bins,) = ax.collections
    counts = bins.get_array()
    assert counts.sum() == 500  # the two rows with a missing coordinate are left out
    assert counts.min() >= 1  # mincnt=1: empty bins are not drawn
    assert bins.get_linewidths().tolist() == [0.0]
    plt.close(fig)


def test_value_and_reduce_colour_the_bins_by_a_statistic():
    fig, ax = plt.subplots()
    hexbin_panel(ax, _DF, x="x", y="y", value="z", gridsize=10)
    assert set(ax.collections[0].get_array().tolist()) == {2.0}  # the mean of a constant
    plt.close(fig)

    fig, ax = plt.subplots()
    hexbin_panel(ax, _DF, x="x", y="y", value="z", reduce=np.sum, gridsize=10)
    assert ax.collections[0].get_array().sum() == 1000.0
    plt.close(fig)


def test_a_norm_without_limits_is_scaled_by_the_panel():
    norm = LogNorm()
    fig, ax = plt.subplots()
    hexbin_panel(ax, _DF, x="x", y="y", gridsize=10, norm=norm, cmap="magma", alpha=0.8)
    bins = ax.collections[0]
    assert bins.norm is norm
    assert (norm.vmin, norm.vmax) == (bins.get_array().min(), bins.get_array().max())
    assert bins.get_cmap().name == "magma"
    assert bins.get_alpha() == 0.8
    plt.close(fig)


def test_gridsize_extent_and_mincnt_set_the_bins():
    fig, ax = plt.subplots()
    hexbin_panel(ax, _DF, x="x", y="y", gridsize=(4, 2), extent=(-4, 4, -4, 4), mincnt=20)
    counts = ax.collections[0].get_array()
    assert counts.min() >= 20
    centres = ax.collections[0].get_offsets()
    assert centres[:, 0].min() >= -4 and centres[:, 0].max() <= 4
    plt.close(fig)


def test_axis_labels():
    fig, ax = plt.subplots()
    hexbin_panel(ax, _DF, x="x", y="y", xlabel="first", ylabel="second")
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("first", "second")
    plt.close(fig)


# --- the scales are read from the Axes ----------------------------------------------

_POSITIVE = pd.DataFrame(
    {"x": 10 ** _RNG.normal(size=400), "y": 10 ** _RNG.normal(size=400), "z": np.full(400, 2.0)}
)


def test_bins_are_regular_in_log_space_on_log_axes():
    fig, (ax, reference) = plt.subplots(1, 2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    hexbin_panel(ax, _POSITIVE, x="x", y="y", gridsize=8)
    reference.hexbin(
        _POSITIVE["x"], _POSITIVE["y"], gridsize=8, mincnt=1, xscale="log", yscale="log"
    )
    drawn, expected = ax.collections[0], reference.collections[0]
    assert drawn.get_array().tolist() == expected.get_array().tolist()
    assert drawn.get_array().sum() == 400
    assert len(drawn.get_paths()) == len(expected.get_paths())
    assert (ax.get_xscale(), ax.get_yscale()) == ("log", "log")
    plt.close(fig)


def test_one_log_axis_is_enough():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    hexbin_panel(ax, _POSITIVE.assign(y=np.log10(_POSITIVE["y"])), x="x", y="y", gridsize=8)
    assert ax.collections[0].get_array().sum() == 400
    assert (ax.get_xscale(), ax.get_yscale()) == ("log", "linear")
    plt.close(fig)


def test_linear_axes_stay_linear():
    fig, ax = plt.subplots()
    hexbin_panel(ax, _DF, x="x", y="y", gridsize=10)
    assert (ax.get_xscale(), ax.get_yscale()) == ("linear", "linear")
    plt.close(fig)


def test_a_value_that_is_not_positive_raises_on_a_log_axis():
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    with pytest.raises(ValueError, match="non-positive"):
        hexbin_panel(ax, _DF, x="x", y="y", gridsize=10)
    plt.close(fig)


def test_another_scale_raises():
    fig, ax = plt.subplots()
    ax.set_yscale("symlog")
    with pytest.raises(ValueError, match="linear or log axes"):
        hexbin_panel(ax, _DF, x="x", y="y", gridsize=10)
    plt.close(fig)
