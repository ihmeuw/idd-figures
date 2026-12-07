"""Unit tests for layers_panel: several painter calls on one Axes, as one painter."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from idd_figures.lib.layouts.grids import cell, facet_grid, grid, paint, panel_grid
from idd_figures.lib.painters.annotations import reference_lines
from idd_figures.lib.painters.layers import layers_panel
from idd_figures.lib.painters.scatter import scatter_panel

_DF = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0], "y": [1.0, 4.0, 9.0, 16.0], "g": list("aabb")})


def test_layers_draw_in_order_on_one_axes():
    fig, ax = plt.subplots()
    out = layers_panel(
        ax,
        _DF,
        layers=[
            (scatter_panel, {"x": "x", "y": "y"}),
            (reference_lines, {"h": [5.0]}),
        ],
    )
    assert out is ax
    assert len(ax.collections) == 1
    assert len(ax.lines) == 1
    plt.close(fig)


def test_a_layer_can_bring_its_own_frame_or_derive_one():
    other = pd.DataFrame({"x": [9.0], "y": [9.0]})
    fig, ax = plt.subplots()
    layers_panel(
        ax,
        _DF,
        layers=[
            (scatter_panel, {"x": "x", "y": "y"}, other),
            (scatter_panel, {"x": "x", "y": "y"}, lambda d: d[d["g"] == "a"]),
        ],
    )
    assert len(ax.collections[0].get_offsets()) == 1
    assert len(ax.collections[1].get_offsets()) == 2
    plt.close(fig)


def test_a_malformed_layer_raises():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="a layer is"):
        layers_panel(ax, _DF, layers=[(scatter_panel,)])
    plt.close(fig)


def test_layers_fill_a_grid_cell_and_a_facet():
    stack = [(scatter_panel, {"x": "x", "y": "y"}), (reference_lines, {"v": [2.5]})]
    fig = panel_grid(
        grid((1, 1), [cell((0, 0), paint(layers_panel, _DF, layers=stack), name="a")]),
        figsize=(4, 3),
    )
    assert len(fig.axes_by_name["a"].lines) == 1
    plt.close(fig)

    fig = facet_grid(_DF, layers_panel, col="g", panel_kwargs={"layers": stack}, figsize=(6, 3))
    for ax in fig.axes:
        assert len(ax.collections[0].get_offsets()) == 2  # each facet got its own rows
        assert len(ax.lines) == 1
    plt.close(fig)
