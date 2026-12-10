"""Unit tests for polygons_panel."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import LogNorm, to_rgba

from idd_figures.lib.helpers.hexbin import hexbin_bins
from idd_figures.lib.painters.polygons import polygons_panel

_SHAPES = pd.DataFrame(
    {
        "shape": ["t", "t", "t", "s", "s", "s", "s"],
        "x": [0.0, 1.0, 0.0, 2.0, 3.0, 3.0, 2.0],
        "y": [0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 1.0],
        "v": [5.0, 5.0, 5.0, 50.0, 50.0, 50.0, 50.0],
    }
)


def test_one_polygon_per_value_of_the_polygon_column_in_data_order():
    fig, ax = plt.subplots()
    assert polygons_panel(ax, _SHAPES, x="x", y="y", polygon="shape") is ax
    (drawn,) = ax.collections
    triangle, square = drawn.get_paths()
    assert triangle.vertices[:3].tolist() == [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]
    assert square.vertices[:4].tolist() == [[2.0, 0.0], [3.0, 0.0], [3.0, 1.0], [2.0, 1.0]]
    plt.close(fig)


def test_flat_colour_and_outline():
    fig, ax = plt.subplots()
    polygons_panel(
        ax,
        _SHAPES,
        x="x",
        y="y",
        polygon="shape",
        color="red",
        edgecolor="black",
        linewidths=1.5,
        alpha=0.5,
        zorder=4,
        label="shapes",
    )
    drawn = ax.collections[0]
    assert drawn.get_facecolor()[0].tolist() == list(to_rgba("red", 0.5))
    assert drawn.get_edgecolor()[0].tolist() == list(to_rgba("black", 0.5))
    assert drawn.get_linewidths().tolist() == [1.5]
    assert drawn.get_zorder() == 4
    assert drawn.get_label() == "shapes"
    assert drawn.get_array() is None
    plt.close(fig)


def test_value_colours_each_polygon_and_scales_a_norm_without_limits():
    norm = LogNorm()
    fig, ax = plt.subplots()
    polygons_panel(ax, _SHAPES, x="x", y="y", polygon="shape", value="v", cmap="magma", norm=norm)
    drawn = ax.collections[0]
    assert drawn.get_array().tolist() == [5.0, 50.0]
    assert drawn.norm is norm
    assert (norm.vmin, norm.vmax) == (5.0, 50.0)  # scaled when painted, before any draw
    assert drawn.get_cmap().name == "magma"
    plt.close(fig)


def test_a_norm_with_limits_keeps_them():
    norm = plt.Normalize(0, 100)
    fig, ax = plt.subplots()
    polygons_panel(ax, _SHAPES, x="x", y="y", polygon="shape", value="v", norm=norm)
    assert (norm.vmin, norm.vmax) == (0, 100)
    plt.close(fig)


def test_the_view_grows_to_the_polygons_and_set_limits_stay():
    fig, (free, fixed) = plt.subplots(1, 2)
    fixed.set_xlim(-10, 10)
    for ax in (free, fixed):
        polygons_panel(ax, _SHAPES, x="x", y="y", polygon="shape")
    low, high = free.get_xlim()
    assert low <= 0
    assert high >= 3
    assert fixed.get_xlim() == (-10, 10)
    plt.close(fig)


def test_nothing_on_the_axes_but_the_polygons():
    fig, ax = plt.subplots()
    polygons_panel(ax, _SHAPES, x="x", y="y", polygon="shape", value="v")
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("", "")
    assert (ax.get_xscale(), ax.get_yscale()) == ("linear", "linear")
    plt.close(fig)


def test_the_polygons_have_the_zorder_of_matplotlibs_collections_unless_given():
    _, ax = plt.subplots()
    polygons_panel(ax, _SHAPES, x="x", y="y", polygon="shape")
    hexbin = plt.subplots()[1].hexbin([0.0, 1.0], [0.0, 1.0], gridsize=2)
    assert ax.collections[0].get_zorder() == hexbin.get_zorder() == 1
    polygons_panel(ax, _SHAPES, x="x", y="y", polygon="shape", zorder=3)
    assert ax.collections[1].get_zorder() == 3
    plt.close("all")


def test_an_empty_frame_draws_nothing():
    fig, ax = plt.subplots()
    assert polygons_panel(ax, _SHAPES.iloc[:0], x="x", y="y", polygon="shape") is ax
    assert not ax.collections
    plt.close(fig)


def test_a_hexbin_is_the_helpers_bins_drawn_as_polygons():
    rng = np.random.default_rng(0)
    cloud = pd.DataFrame({"x": 10 ** rng.normal(size=400), "y": rng.normal(size=400)})
    bins = hexbin_bins(cloud, x="x", y="y", gridsize=8, xscale="log")
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    polygons_panel(ax, bins, x="x", y="y", polygon="bin", value="count")
    drawn = ax.collections[0]
    assert drawn.get_array().sum() == 400
    assert len(drawn.get_paths()) == bins["bin"].nunique()
    assert ax.get_xscale() == "log"  # the painter leaves the scale as the cell set it
    low, high = ax.get_xlim()
    assert low <= cloud["x"].min()
    assert high >= cloud["x"].max()
    assert drawn.get_linewidths().tolist() == [0.0]
    assert pytest.approx(drawn.norm.vmax) == bins["count"].max()
    plt.close(fig)
