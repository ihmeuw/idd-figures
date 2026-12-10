"""Unit tests for the standalone composition layout (needs the optional mpltern dependency)."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

pytest.importorskip("mpltern")

from idd_figures.lib.layouts.composition import corner_labels, plot_composition
from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
from idd_figures.lib.painters.composition import composition_panel

_DF = pd.DataFrame({"top": [0.2, 0.6], "left": [0.3, -0.2], "right": [0.5, 0.6], "v": [0.0, 1.0]})
_KW = {"components": ["top", "left", "right"], "color_col": "v"}


def test_plot_composition_keeps_the_unit_triangle_by_default():
    fig = plot_composition(_DF, **_KW)
    tax = fig.axes[0]
    assert tax.get_tlim() == pytest.approx((0.0, 1.0))
    assert len(fig.axes) == 2  # the ternary axes and the colour bar's
    plt.close(fig)


def test_ternary_lim_widens_the_view():
    fig = plot_composition(_DF, ternary_lim=(-0.4, 1.4, -0.4, 1.4, -0.4, 1.4), **_KW)
    tax = fig.axes[0]
    assert tax.get_tlim() == pytest.approx((-0.4, 1.4))
    assert tax.get_llim() == pytest.approx((-0.4, 1.4))
    assert tax.get_rlim() == pytest.approx((-0.4, 1.4))
    plt.close(fig)


def _grid_lines_shown(tax):
    tax.figure.canvas.draw()
    return any(
        line.get_visible()
        for axis in (tax.taxis, tax.laxis, tax.raxis)
        for line in axis.get_gridlines()
    )


def test_gridlines_is_the_layouts_and_false_draws_no_grid():
    # the painter sets no grid; visible=False with a line width used to switch it on
    fig = plot_composition(_DF, **_KW)
    assert _grid_lines_shown(fig.axes[0])
    plt.close(fig)
    fig = plot_composition(_DF, gridlines=False, **_KW)
    assert not _grid_lines_shown(fig.axes[0])
    plt.close(fig)


def test_plot_composition_names_the_corners():
    fig = plot_composition(_DF, labels=["T", "L", "R"], **_KW)
    tax = fig.axes[0]
    assert (tax.get_tlabel(), tax.get_llabel(), tax.get_rlabel()) == ("T", "L", "R")
    plt.close(fig)
    named = _DF.rename(columns={"top": "health_index", "left": "years_of_school"})
    fig = plot_composition(
        named, components=["health_index", "years_of_school", "right"], color_col="v"
    )
    tax = fig.axes[0]
    assert (tax.get_tlabel(), tax.get_llabel(), tax.get_rlabel()) == (
        "health",
        "years of school",
        "right",
    )
    plt.close(fig)


def test_corner_labels_name_the_corners_of_a_ternary_cell():
    import mpltern  # noqa: F401 -- registers the "ternary" projection

    calls = corner_labels("T", "L", "R")
    assert [(call.method, call.args) for call in calls] == [
        ("set_tlabel", ("T",)),
        ("set_llabel", ("L",)),
        ("set_rlabel", ("R",)),
    ]
    spec = grid(
        (1, 1),
        [
            cell(
                (0, 0),
                paint(composition_panel, _DF, **_KW),
                name="shares",
                projection="ternary",
                axes=calls,
            )
        ],
    )
    fig = panel_grid(spec, figsize=(4, 4))
    tax = fig.axes_by_name["shares"]
    assert (tax.get_tlabel(), tax.get_llabel(), tax.get_rlabel()) == ("T", "L", "R")
    plt.close(fig)


def test_text_is_written_beside_the_chosen_points_by_the_figure_function():
    import numpy as np
    import pandas as pd

    rows = pd.DataFrame(
        {
            "top": [0.2, 0.6, 0.1],
            "left": [0.3, 0.2, 0.1],
            "right": [0.5, 0.2, 0.8],
            "v": [0.0, 5.0, 10.0],
            "name": ["p", "q", "r"],
            "flag": [True, False, True],
        }
    )
    fig = plot_composition(
        rows,
        components=["top", "left", "right"],
        color_col="v",
        text="name",
        text_where="flag",
        text_style={"fontsize": 8},
    )
    tax = fig.axes[0]
    assert [t.get_text() for t in tax.texts] == ["p", "r"]
    assert tax.texts[0].get_fontsize() == 8
    # each label is anchored on its point, in the plane the marks are drawn in
    points = np.asarray(tax.collections[0].get_offsets())
    assert np.allclose(tax.texts[0].xy, points[0])
    assert np.allclose(tax.texts[1].xy, points[2])
    plt.close(fig)


def test_text_in_a_cell_is_point_labels_on_rows_the_cell_places_on_its_axes():
    from idd_figures.lib.helpers.composition import ternary_xy
    from idd_figures.lib.layouts.grids import on_axes
    from idd_figures.lib.painters.annotations import point_labels

    rows = _DF.assign(name=["p", "q"])
    content = [
        paint(composition_panel, rows, **_KW),
        paint(
            point_labels,
            on_axes(ternary_xy, rows, components=_KW["components"]),
            x="x",
            y="y",
            text="name",
        ),
    ]
    spec = grid((1, 1), [cell((0, 0), content, projection="ternary", name="shares")])
    fig = panel_grid(spec, figsize=(4, 4))
    tax = fig.axes_by_name["shares"]
    assert [t.get_text() for t in tax.texts] == ["p", "q"]
    plt.close(fig)
