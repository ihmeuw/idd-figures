"""Unit tests for heatmap_panel."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize
from matplotlib.ticker import AutoLocator

from idd_figures.lib.frames import level_order
from idd_figures.lib.helpers.heatmap import heatmap_cells, text_tones
from idd_figures.lib.helpers.ticks import category_ticks
from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
from idd_figures.lib.painters.heatmap import heatmap_panel

_DF = pd.DataFrame(
    {
        "spec": ["one", "one", "one", "two", "two"],
        "other": ["p", "q", "r", "p", "r"],
        "agree": [1.0, 0.1, np.nan, 0.5, 0.9],
    }
)
_CELLS = heatmap_cells(_DF, x="other", y="spec")


def _drawn(ax):
    """Every drawn cell: its (left, right, bottom, top) and its value (nan when it is empty)."""
    cells = ax.collections[0]
    values = np.ma.filled(cells.get_array().astype(float), np.nan)
    boxes = [path.get_extents().extents.tolist() for path in cells.get_paths()]  # x0, y0, x1, y1
    return {(x0, x1, y0, y1): value for (x0, y0, x1, y1), value in zip(boxes, values, strict=True)}


def test_each_row_is_the_rectangle_between_its_four_edges():
    fig, ax = plt.subplots()
    assert heatmap_panel(ax, _CELLS, value="agree") is ax
    drawn = _drawn(ax)
    assert len(drawn) == 6
    assert drawn[-0.5, 0.5, 0.5, 1.5] == 1.0  # "one", "p": the first row is drawn at y = 1
    assert drawn[0.5, 1.5, 0.5, 1.5] == 0.1
    assert np.isnan(drawn[1.5, 2.5, 0.5, 1.5])  # a missing value
    assert drawn[-0.5, 0.5, -0.5, 0.5] == 0.5
    assert np.isnan(drawn[0.5, 1.5, -0.5, 0.5])  # the cell the frame had no row for
    assert drawn[1.5, 2.5, -0.5, 0.5] == 0.9
    assert isinstance(ax.xaxis.get_major_locator(), AutoLocator)  # the painter names no tick
    assert isinstance(ax.yaxis.get_major_locator(), AutoLocator)
    assert ax.get_xlim() == (-0.5, 2.5)  # the outermost edges, no margin; no limit is set
    assert ax.get_ylim() == (-0.5, 1.5)  # the axis is not turned over
    assert not ax.texts
    fig.canvas.draw()
    faces = ax.collections[0].get_facecolor()
    assert faces[2][3] == 0  # an empty cell is not coloured
    assert faces[0][3] == 1
    plt.close(fig)


def test_the_painter_places_nothing():
    placed = pd.DataFrame(  # the caller's own cells, of any size
        {
            "x0": [5.0, 6.0, 6.0],
            "x1": [6.0, 8.0, 7.0],
            "y0": [2.0, 2.0, 4.0],
            "y1": [3.0, 3.0, 4.5],
            "cx": [5.5, 7.0, 6.5],
            "cy": [2.5, 2.5, 4.25],
            "agree": [0.1, 0.2, 0.3],
        }
    )
    sides = ("x0", "x1", "y0", "y1")
    fig, ax = plt.subplots()
    heatmap_panel(ax, placed, value="agree", edges=sides, x="cx", y="cy", fmt="{:.1f}")
    assert _drawn(ax) == {  # the cells are where the rows say
        (5.0, 6.0, 2.0, 3.0): 0.1,
        (6.0, 8.0, 2.0, 3.0): 0.2,
        (6.0, 7.0, 4.0, 4.5): 0.3,
    }
    assert ax.get_xlim() == (5.0, 8.0)
    assert ax.get_ylim() == (2.0, 4.5)
    assert [t.get_position() for t in ax.texts] == [(5.5, 2.5), (7.0, 2.5), (6.5, 4.25)]
    edges = r"no column \['left', 'right', 'bottom', 'top'\] for the cells' edges"
    with pytest.raises(ValueError, match=edges):
        heatmap_panel(ax, _DF, value="agree")  # a table that was not given its cells
    removed = {"x_order": ["r", "p"]}
    with pytest.raises(TypeError, match="x_order"):
        heatmap_panel(ax, _CELLS, value="agree", **removed)
    plt.close(fig)


def test_the_orders_given_to_the_helper_arrange_the_cells():
    cells = heatmap_cells(
        _DF, x="other", y="spec", x_order=["r", "p"], y_order=["two", "one", "three"]
    )
    fig, ax = plt.subplots()
    heatmap_panel(ax, cells, value="agree")
    drawn = _drawn(ax)
    assert len(drawn) == 6
    assert drawn[-0.5, 0.5, 1.5, 2.5] == 0.9  # "two", "r": the first listed row, on top
    assert drawn[0.5, 1.5, 1.5, 2.5] == 0.5
    assert np.isnan(drawn[-0.5, 0.5, 0.5, 1.5])
    assert drawn[0.5, 1.5, 0.5, 1.5] == 1.0
    # "three" has no rows and keeps its place
    assert np.isnan(drawn[-0.5, 0.5, -0.5, 0.5])
    assert np.isnan(drawn[0.5, 1.5, -0.5, 0.5])
    plt.close(fig)


def test_a_norm_without_limits_takes_the_values_range_on_the_call():
    norm = Normalize()
    fig, ax = plt.subplots()
    heatmap_panel(ax, _CELLS, value="agree", norm=norm)
    assert (norm.vmin, norm.vmax) == (0.1, 1.0)  # ready for a colour bar built from it next
    plt.close(fig)


def test_the_colours_use_the_given_cmap_and_norm():
    norm = Normalize(0, 2)
    fig, ax = plt.subplots()
    heatmap_panel(
        ax, _CELLS, value="agree", cmap="Blues", norm=norm, edgecolor="white", linewidth=1.0
    )
    mesh = ax.collections[0]
    assert mesh.norm is norm
    assert mesh.get_cmap().name == "Blues"
    assert mesh.get_linewidth().tolist() == [1.0]
    plt.close(fig)


def test_fmt_writes_each_value_in_the_colour_its_row_holds():
    look = {"cmap": "Greys", "norm": Normalize(0, 1)}
    toned = text_tones(_CELLS, value="agree", **look)
    fig, ax = plt.subplots()
    heatmap_panel(ax, toned, value="agree", fmt="{:.1f}", text_color="text_color", **look)
    written = {(t.get_position(), t.get_text()): t.get_color() for t in ax.texts}
    assert written == {  # the first row, "one", is at y = 1
        ((0, 1), "1.0"): "white",  # the darkest cell
        ((1, 1), "0.1"): "black",
        ((0, 0), "0.5"): "black",  # mid grey, luminance 0.59: still a light cell
        ((2, 0), "0.9"): "white",
    }
    assert len(ax.texts) == 4  # the empty cells carry no text
    assert {t.get_fontsize() for t in ax.texts} == {8.0}
    plt.close(fig)


def test_without_a_colour_column_the_painter_chooses_no_tone():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _CELLS, value="agree", cmap="Greys", norm=Normalize(0, 1), fmt="{:.1f}")
    assert {t.get_color() for t in ax.texts} == {plt.rcParams["text.color"]}
    plt.close(fig)


def test_text_style_sets_the_size_and_the_colour():
    fig, ax = plt.subplots()
    heatmap_panel(
        ax, _CELLS, value="agree", fmt="{:.2f}", text_style={"fontsize": 5, "color": "red"}
    )
    assert {t.get_color() for t in ax.texts} == {"red"}
    assert {t.get_fontsize() for t in ax.texts} == {5.0}
    plt.close(fig)


def test_the_painter_sets_no_label_and_takes_none():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _CELLS, value="agree")
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("", "")
    removed = {"xlabel": "other"}
    with pytest.raises(TypeError, match="xlabel"):
        heatmap_panel(ax, _CELLS, value="agree", **removed)
    plt.close(fig)


def test_a_cell_names_the_categories_with_category_ticks():
    columns = level_order(_DF["other"])
    rows = level_order(_DF["spec"])
    spec = grid(
        (1, 1),
        [
            cell(
                (0, 0),
                paint(heatmap_panel, _CELLS, value="agree"),
                name="table",
                xticks=category_ticks(columns, rotation=45),
                yticks=category_ticks(rows, reverse=True),
                xlabel="other",
            )
        ],
    )
    fig = panel_grid(spec, figsize=(3, 3))
    ax = fig.axes_by_name["table"]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["p", "q", "r"]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["two", "one"]  # bottom to top
    assert ax.get_xticklabels()[0].get_rotation() == 45
    assert ax.get_xlabel() == "other"
    plt.close(fig)


def test_the_axes_shape_is_left_alone():
    fig, ax = plt.subplots()
    heatmap_panel(ax, _CELLS, value="agree")
    assert ax.get_aspect() == "auto"  # matplotlib's untouched default; no aspect is set
    plt.close(fig)


def test_two_rows_for_one_cell_raise():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="more than one row for a cell"):
        heatmap_panel(ax, pd.concat([_CELLS, _CELLS.iloc[[0]]]), value="agree")
    plt.close(fig)


def test_no_rows_draw_nothing():
    fig, ax = plt.subplots()
    assert heatmap_panel(ax, _CELLS.iloc[:0], value="agree") is ax
    assert not ax.collections
    plt.close(fig)
