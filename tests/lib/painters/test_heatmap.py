"""Unit tests for heatmap_panel."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize

from idd_figures.lib.painters.heatmap import heatmap_panel

_DF = pd.DataFrame(
    {
        "spec": ["one", "one", "one", "two", "two"],
        "other": ["p", "q", "r", "p", "r"],
        "agree": [1.0, 0.1, np.nan, 0.5, 0.9],
    }
)
_KW = {"x": "other", "y": "spec", "value": "agree"}


def _matrix(ax):
    mesh = ax.collections[0]
    return np.ma.filled(mesh.get_array().astype(float), np.nan).reshape(
        mesh.get_coordinates().shape[0] - 1, -1
    )


def test_cells_follow_first_appearance_with_the_first_row_on_top():
    fig, ax = plt.subplots()
    assert heatmap_panel(ax, _DF, **_KW) is ax
    matrix = _matrix(ax)
    assert matrix.shape == (2, 3)
    assert matrix[0, :2].tolist() == [1.0, 0.1]
    assert np.isnan(matrix[0, 2])  # a missing value
    assert matrix[1, 0] == 0.5
    assert np.isnan(matrix[1, 1])  # no row for this cell
    assert matrix[1, 2] == 0.9
    assert [t.get_text() for t in ax.get_xticklabels()] == ["p", "q", "r"]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["one", "two"]
    assert ax.get_xlim() == (-0.5, 2.5)
    assert ax.get_ylim() == (1.5, -0.5)  # inverted: "one" is the top row
    assert not ax.texts
    plt.close(fig)


def test_orders_arrange_the_cells_and_leave_out_what_is_not_listed():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _DF, x_order=["r", "p"], y_order=["two", "one", "three"], **_KW)
    matrix = _matrix(ax)
    assert matrix.shape == (3, 2)
    assert matrix[0].tolist() == [0.9, 0.5]
    assert np.isnan(matrix[0 + 1, 0])
    assert matrix[1, 1] == 1.0
    assert np.isnan(matrix[2]).all()  # "three" has no rows
    assert [t.get_text() for t in ax.get_yticklabels()] == ["two", "one", "three"]
    plt.close(fig)


def test_the_colours_use_the_given_cmap_and_norm():
    norm = Normalize(0, 2)
    fig, ax = plt.subplots()
    heatmap_panel(ax, _DF, cmap="Blues", norm=norm, edgecolor="white", linewidth=1.0, **_KW)
    mesh = ax.collections[0]
    assert mesh.norm is norm
    assert mesh.get_cmap().name == "Blues"
    assert mesh.get_linewidth().tolist() == [1.0]
    plt.close(fig)


def test_fmt_writes_each_value_dark_on_light_and_light_on_dark():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _DF, cmap="Greys", norm=Normalize(0, 1), fmt="{:.1f}", **_KW)
    written = {(t.get_position(), t.get_text()): t.get_color() for t in ax.texts}
    assert written == {
        ((0, 0), "1.0"): "white",  # the darkest cell
        ((1, 0), "0.1"): "black",
        ((0, 1), "0.5"): "black",  # mid grey, luminance 0.59: still a light cell
        ((2, 1), "0.9"): "white",
    }
    assert len(ax.texts) == 4  # the empty cells carry no text
    assert {t.get_fontsize() for t in ax.texts} == {8.0}
    plt.close(fig)


def test_text_style_overrides_the_size_and_the_colour():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _DF, fmt="{:.2f}", text_style={"fontsize": 5, "color": "red"}, **_KW)
    assert {t.get_color() for t in ax.texts} == {"red"}
    assert {t.get_fontsize() for t in ax.texts} == {5.0}
    plt.close(fig)


def test_tick_options_and_axis_labels():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _DF, tick_rotation=45, tick_fontsize=6, xlabel="other", ylabel="spec", **_KW)
    tick = ax.get_xticklabels()[0]
    assert (tick.get_rotation(), tick.get_ha(), tick.get_fontsize()) == (45.0, "right", 6.0)
    assert ax.get_yticklabels()[0].get_fontsize() == 6.0
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("other", "spec")
    plt.close(fig)


def test_the_axes_shape_is_left_alone():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _DF, **_KW)
    assert ax.get_aspect() == "auto"  # matplotlib's untouched default; no aspect is set
    plt.close(fig)


def test_two_rows_for_one_cell_raise():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="more than one row for a cell"):
        heatmap_panel(ax, pd.concat([_DF, _DF.iloc[[0]]]), **_KW)
    plt.close(fig)
