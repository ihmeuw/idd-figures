"""Unit tests for the bin legend as a cell's content, and the colour bar in its rectangle."""

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import Normalize

from idd_figures.lib.bins import map_bin_labels
from idd_figures.lib.colors import binned_colormap
from idd_figures.lib.helpers.legend import bin_swatches
from idd_figures.lib.layouts.grids import (
    Colorbar,
    Paint,
    axes_call,
    bin_legend_cell,
    cell,
    colorbar,
    grid,
    paint,
    panel_grid,
)
from idd_figures.lib.painters.legend import bin_legend_panel


def _mappable():
    sm = plt.cm.ScalarMappable(norm=Normalize(0, 100))
    sm.set_array([])
    return sm


def _one_cell(content):
    return panel_grid(grid((1, 1), [cell((0, 0), content, name="key")]), figsize=(4, 1))


def _pixels(fig):
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba()).copy()


def test_bin_legend_cell_fills_a_grid_cell_with_the_frame_off():
    _, _, colors = binned_colormap([0, 25, 50, 75, 100])
    labels = map_bin_labels([0, 25, 50, 75, 100])
    content = bin_legend_cell(colors=colors, labels=labels, fontsize=7, margin=0.1)
    assert isinstance(content, Paint)
    assert content.painter is bin_legend_panel
    assert content.kwargs == {"edgecolor": "black", "edge_lw": 0.5, "fontsize": 7}
    assert content.data.equals(bin_swatches(colors, labels, margin=0.1))  # the helper's rows
    assert [(call.method, call.args) for call in content.axes or []] == [("axis", ("off",))]
    fig = _one_cell(content)
    key = fig.axes_by_name["key"]
    assert len(key.patches) == 4
    assert not key.axison  # the cell's doing, asked for by the content
    assert key.texts[0].get_fontsize() == 7
    plt.close(fig)


def test_bin_legend_cell_is_the_two_calls_a_caller_can_write_out():
    _, _, colors = binned_colormap([0, 25, 50, 75, 100])
    labels = map_bin_labels([0, 25, 50, 75, 100])
    short = _one_cell(bin_legend_cell(colors=colors, labels=labels, spacing=0.03, edge_lw=1.0))
    written = panel_grid(
        grid(
            (1, 1),
            [
                cell(
                    (0, 0),
                    paint(
                        bin_legend_panel, bin_swatches(colors, labels, spacing=0.03), edge_lw=1.0
                    ),
                    axes=[axes_call("axis", "off")],
                )
            ],
        ),
        figsize=(4, 1),
    )
    assert np.array_equal(_pixels(short), _pixels(written))
    plt.close(short)
    plt.close(written)


def test_the_discrete_form_needs_colors_and_rejects_ticks():
    _, _, colors = binned_colormap([0, 50, 100])
    with pytest.raises(ValueError, match="discrete legend requires colors"):
        bin_legend_cell(labels=["a"])
    with pytest.raises(ValueError, match="colorbar mode"):
        bin_legend_cell(colors=colors, ticks=[0, 50, 100])


def test_the_colorbar_form_needs_a_mappable():
    with pytest.raises(ValueError, match="requires mappable"):
        bin_legend_cell(use_colorbar=True)


def test_the_colorbar_form_is_a_colorbar_in_an_axes_the_layout_makes():
    content = bin_legend_cell(mappable=_mappable(), use_colorbar=True)
    assert isinstance(content, Colorbar)  # no painter: a painter makes no Axes
    assert content.inset == pytest.approx((0.05, 0.45, 0.9, 0.4))
    fig = _one_cell(content)
    key = fig.axes_by_name["key"]
    assert not key.axison  # the cell's own Axes, frame off
    (cax,) = key.child_axes  # the bar's Axes, made by the layout inside it
    assert [t.get_text() for t in cax.get_xticklabels() if t.get_text()]  # numeric ticks show
    plt.close(fig)


def test_the_colorbar_label_lands_on_the_bar():
    fig = _one_cell(bin_legend_cell(mappable=_mappable(), use_colorbar=True, cbar_label="HDI"))
    cax = fig.axes_by_name["key"].child_axes[0]
    assert cax.get_xlabel() == "HDI"  # a horizontal bar is labelled along x
    plt.close(fig)


def test_the_colorbar_ticks_pin_positions_and_labels():
    ticks = [0, 25, 50, 100]
    content = bin_legend_cell(
        mappable=_mappable(),
        use_colorbar=True,
        ticks=ticks,
        labels=["a", "b", "c", "d"],
        fontsize=6,
    )
    fig = _one_cell(content)
    cax = fig.axes_by_name["key"].child_axes[0]
    assert np.allclose(cax.get_xticks(), ticks)  # positions are the declared values
    assert [t.get_text() for t in cax.get_xticklabels()] == ["a", "b", "c", "d"]
    assert cax.get_xticklabels()[0].get_fontsize() == 6
    plt.close(fig)


def test_the_colorbar_fills_the_rectangle_the_swatches_would():
    content = bin_legend_cell(
        mappable=_mappable(), use_colorbar=True, bin_bottom=0.45, bin_top=0.85, margin=0.05
    )
    fig = _one_cell(content)
    key = fig.axes_by_name["key"]
    fig.canvas.draw()
    cell_box, bar_box = key.get_position(), key.child_axes[0].get_position()
    assert bar_box.height / cell_box.height == pytest.approx(0.85 - 0.45, abs=0.02)
    assert (bar_box.y0 - cell_box.y0) / cell_box.height == pytest.approx(0.45, abs=0.02)
    assert (bar_box.x0 - cell_box.x0) / cell_box.width == pytest.approx(0.05, abs=0.02)
    plt.close(fig)


def test_a_colorbar_cell_takes_an_inset_and_calls_on_the_bar():
    content = colorbar(
        _mappable(),
        orientation="horizontal",
        inset=(0.2, 0.5, 0.6, 0.3),
        bar_calls=[axes_call("set_label", "deaths"), axes_call("outline.set_linewidth", 2.0)],
    )
    fig = _one_cell(content)
    key = fig.axes_by_name["key"]
    (cax,) = key.child_axes
    assert cax.get_xlabel() == "deaths"
    fig.canvas.draw()
    cell_box, bar_box = key.get_position(), cax.get_position()
    assert bar_box.width / cell_box.width == pytest.approx(0.6, abs=0.02)
    plt.close(fig)


def test_a_colorbar_cell_without_an_inset_fills_its_axes():
    fig = _one_cell(colorbar(_mappable(), orientation="horizontal"))
    key = fig.axes_by_name["key"]
    assert not key.child_axes
    assert key.axison
    assert [t.get_text() for t in key.get_xticklabels() if t.get_text()]
    plt.close(fig)


def test_bar_calls_must_be_axes_call_items():
    with pytest.raises(TypeError, match="axes_call"):
        _one_cell(colorbar(_mappable(), bar_calls=[("set_label", "x")]))
    plt.close("all")
