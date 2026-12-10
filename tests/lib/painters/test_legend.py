"""Unit tests for the bin-legend painter: it draws the swatches it is handed."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from idd_figures.lib.bins import map_bin_labels
from idd_figures.lib.colors import binned_colormap
from idd_figures.lib.helpers.legend import bin_swatches
from idd_figures.lib.painters.legend import bin_legend_panel


def test_discrete_legend_draws_one_patch_per_bin():
    _, _, colors = binned_colormap([0, 25, 50, 75, 100])
    labels = map_bin_labels([0, 25, 50, 75, 100])
    fig, ax = plt.subplots()
    out = bin_legend_panel(ax, bin_swatches(colors, labels))
    assert out is ax
    assert len(ax.patches) == 4
    assert [text.get_text() for text in ax.texts] == list(labels)
    # the painter sets nothing on the Axes: the swatches are placed in fractions of it
    assert ax.axison
    assert ax.get_autoscalex_on()
    assert ax.get_autoscaley_on()
    assert all(patch.get_data_transform() is ax.transAxes for patch in ax.patches)
    assert all(text.get_transform() is ax.transAxes for text in ax.texts)
    plt.close(fig)


def test_each_swatch_and_label_is_drawn_where_its_row_says():
    rows = pd.DataFrame(
        {
            "left": [0.1, 0.6],
            "bottom": [0.5, 0.2],
            "width": [0.3, 0.2],
            "height": [0.4, 0.1],
            "color": ["red", (0.0, 0.0, 1.0, 1.0)],
            "label": ["low", None],
            "label_x": [0.25, 0.7],
            "label_y": [0.42, 0.1],
        }
    )
    fig, ax = plt.subplots()
    bin_legend_panel(ax, rows, edgecolor="green", edge_lw=2.0, fontsize=6)
    first, second = ax.patches
    assert (first.get_x(), first.get_y(), first.get_width(), first.get_height()) == (
        0.1,
        0.5,
        0.3,
        0.4,
    )
    assert (second.get_x(), second.get_y(), second.get_width(), second.get_height()) == (
        0.6,
        0.2,
        0.2,
        0.1,
    )
    assert first.get_facecolor() == (1.0, 0.0, 0.0, 1.0)
    assert second.get_facecolor() == (0.0, 0.0, 1.0, 1.0)
    assert first.get_edgecolor() == (0.0, 0.5019607843137255, 0.0, 1.0)
    assert first.get_linewidth() == 2.0
    (text,) = ax.texts  # the row without a label gets no text
    assert (text.get_text(), text.get_position(), text.get_fontsize()) == ("low", (0.25, 0.42), 6)
    assert (text.get_ha(), text.get_va()) == ("center", "top")
    plt.close(fig)


def test_the_painter_takes_no_layout_or_colorbar_option():
    _, _, colors = binned_colormap([0, 50, 100])
    fig, ax = plt.subplots()
    for moved in ({"margin": 0.1}, {"use_colorbar": True}, {"colors": colors}, {"ticks": [0, 1]}):
        with pytest.raises(TypeError):
            bin_legend_panel(ax, bin_swatches(colors), **moved)
    plt.close(fig)
