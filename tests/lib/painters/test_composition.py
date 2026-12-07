"""Unit tests for composition_panel (needs the optional mpltern dependency)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize, to_rgba

pytest.importorskip("mpltern")

from idd_figures.lib.painters.composition import composition_panel

_DF = pd.DataFrame(
    {
        "top": [0.2, 0.6, 0.1],
        "left": [0.3, 0.2, 0.1],
        "right": [0.5, 0.2, 0.8],
        "v": [0.0, 5.0, 10.0],
        "name": ["p", "q", "r"],
        "flag": [True, False, True],
    }
)
_KW = {"components": ["top", "left", "right"], "color_col": "v"}


def _ternary():
    fig = plt.figure(figsize=(4, 4), dpi=100)
    return fig, fig.add_subplot(projection="ternary")


def test_draws_one_point_per_row_and_returns_the_axes():
    fig, tax = _ternary()
    out = composition_panel(tax, _DF, **_KW)
    assert out is tax
    assert len(tax.collections[0].get_offsets()) == 3
    plt.close(fig)


def test_gridlines_false_draws_no_grid():
    # visible=False with a line width used to switch the grid on
    def grid_lines_shown(tax):
        tax.figure.canvas.draw()
        return any(
            line.get_visible()
            for axis in (tax.taxis, tax.laxis, tax.raxis)
            for line in axis.get_gridlines()
        )

    fig, tax = _ternary()
    composition_panel(tax, _DF, gridlines=False, **_KW)
    assert not grid_lines_shown(tax)
    plt.close(fig)

    fig, tax = _ternary()
    composition_panel(tax, _DF, **_KW)
    assert grid_lines_shown(tax)
    plt.close(fig)


def test_a_shared_norm_gives_two_calls_the_same_colour_for_the_same_value():
    norm = Normalize(0, 10)
    fig, tax = _ternary()
    composition_panel(tax, _DF, norm=norm, alpha=1.0, **_KW)
    composition_panel(tax, _DF.iloc[1:2], norm=norm, alpha=1.0, marker="x", **_KW)
    fig.canvas.draw()
    every_row, one_row = tax.collections
    assert np.allclose(every_row.get_facecolor()[1], one_row.get_facecolor()[0])
    plt.close(fig)


def test_edge_and_marker_options_reach_the_marks():
    fig, tax = _ternary()
    composition_panel(tax, _DF, edgecolors="red", linewidths=1.2, marker="s", **_KW)
    marks = tax.collections[0]
    assert tuple(marks.get_edgecolor()[0]) == to_rgba("red", 0.4)  # the marks' alpha
    assert marks.get_linewidth()[0] == 1.2
    plt.close(fig)


def test_text_is_written_beside_the_chosen_points():
    fig, tax = _ternary()
    composition_panel(tax, _DF, text="name", text_where="flag", text_style={"fontsize": 8}, **_KW)
    assert [t.get_text() for t in tax.texts] == ["p", "r"]
    assert tax.texts[0].get_fontsize() == 8
    # each label is anchored on its point, in the plane the marks are drawn in
    points = np.asarray(tax.collections[0].get_offsets())
    assert np.allclose(tax.texts[0].xy, points[0])
    assert np.allclose(tax.texts[1].xy, points[2])
    plt.close(fig)


def _pixel_at_point(fig, tax, index):
    """The rendered colour at the centre of point ``index``."""
    fig.canvas.draw()
    image = np.asarray(fig.canvas.buffer_rgba())
    x, y = tax.transData.transform(np.asarray(tax.collections[0].get_offsets())[index])
    return image[image.shape[0] - 1 - round(y), round(x)]


def test_a_negative_share_row_is_drawn_once_the_limits_reach_it():
    # shares that sum to 1 with one negative entry: the point lies outside the triangle
    df = pd.DataFrame({"top": [0.6], "left": [-0.2], "right": [0.6], "v": [1.0]})
    options = {"s": 400, "alpha": 1.0, "cmap": "gray", "norm": Normalize(1, 2), "gridlines": False}

    fig, tax = _ternary()
    tax.set_ternary_lim(-0.4, 1.4, -0.4, 1.4, -0.4, 1.4)
    composition_panel(tax, df, **options, **_KW)
    assert _pixel_at_point(fig, tax, 0)[:3].tolist() == [0, 0, 0]  # the black dot
    plt.close(fig)

    fig, tax = _ternary()
    composition_panel(tax, df, **options, **_KW)
    assert _pixel_at_point(fig, tax, 0)[:3].tolist() == [255, 255, 255]  # clipped at 0..1
    plt.close(fig)


def test_unit_triangle_outlines_zero_to_one_and_leaves_the_limits_alone():
    fig, tax = _ternary()
    tax.set_ternary_lim(-0.4, 1.4, -0.4, 1.4, -0.4, 1.4)
    composition_panel(tax, _DF, **_KW)
    assert not tax.lines
    composition_panel(tax, _DF, unit_triangle={"color": "red"}, **_KW)
    (outline,) = tax.lines
    assert outline.get_color() == "red"
    assert outline.get_linewidth() == 0.8
    # the three corners of the unit triangle, closed
    corners = tax.transProjection.transform([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 0, 0]])
    assert np.allclose(outline.get_xydata(), corners)
    assert tax.get_tlim() == pytest.approx((-0.4, 1.4))
    plt.close(fig)
