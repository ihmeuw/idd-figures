"""Unit tests for the ternary painters (they need the optional mpltern dependency)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize, to_rgba

pytest.importorskip("mpltern")

from idd_figures.lib.helpers.composition import arrow_steps, scale_shares, ternary_xy
from idd_figures.lib.painters.annotations import point_labels
from idd_figures.lib.painters.composition import composition_arrows_panel, composition_panel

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


def _grid_lines_shown(tax):
    tax.figure.canvas.draw()
    return any(
        line.get_visible()
        for axis in (tax.taxis, tax.laxis, tax.raxis)
        for line in axis.get_gridlines()
    )


def test_the_painter_sets_no_grid_and_leaves_the_callers_grid_alone():
    fig, tax = _ternary()
    composition_panel(tax, _DF, **_KW)
    assert not _grid_lines_shown(tax)
    plt.close(fig)

    fig, tax = _ternary()
    tax.grid(visible=True, linewidth=0.4)
    composition_panel(tax, _DF, **_KW)
    assert _grid_lines_shown(tax)
    with pytest.raises(TypeError, match="gridlines"):
        composition_panel(tax, _DF, **{**_KW, "gridlines": False})
    plt.close(fig)


def test_the_shares_are_drawn_as_given_and_need_not_sum_to_one():
    # the ternary Axes places a row by its shares of the row's sum: no division here
    fig, tax = _ternary()
    composition_panel(tax, _DF, **_KW)
    as_shares = np.asarray(tax.collections[0].get_offsets()).copy()
    plt.close(fig)

    tenfold = _DF.assign(top=_DF["top"] * 10, left=_DF["left"] * 10, right=_DF["right"] * 10)
    fig, tax = _ternary()
    composition_panel(tax, tenfold, **_KW)
    assert np.asarray(tax.collections[0].get_offsets()) == pytest.approx(as_shares)
    with pytest.raises(TypeError, match="normalize"):
        composition_panel(tax, _DF, **{**_KW, "normalize": True})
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


def test_text_beside_the_points_is_a_separate_call_on_their_place_in_the_plane():
    fig, tax = _ternary()
    composition_panel(tax, _DF, **_KW)
    placed = ternary_xy(tax, _DF, components=_KW["components"])  # math that needs the Axes
    point_labels(tax, placed, x="x", y="y", text="name", where="flag", fontsize=8)
    assert [t.get_text() for t in tax.texts] == ["p", "r"]
    assert tax.texts[0].get_fontsize() == 8
    # each label is anchored on its point, in the plane the marks are drawn in
    points = np.asarray(tax.collections[0].get_offsets())
    assert np.allclose(tax.texts[0].xy, points[0])
    assert np.allclose(tax.texts[1].xy, points[2])
    with pytest.raises(TypeError, match="text"):
        composition_panel(tax, _DF, **{**_KW, "text": "name"})  # the painter projects nothing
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
    options = {"s": 400, "alpha": 1.0, "cmap": "gray", "norm": Normalize(1, 2)}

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


# ---------------------------------------------------------------------------
# composition_arrows_panel
# ---------------------------------------------------------------------------

_MOVES = pd.DataFrame(
    {
        "t0": [6.0, 0.2],
        "l0": [2.0, 0.5],
        "r0": [2.0, 0.3],
        "t1": [0.3, 0.1],
        "l1": [0.3, 0.2],
        "r1": [0.4, 0.7],
        "v": [1.0, 3.0],
    }
)
_ENDS = {"start": ["t0", "l0", "r0"], "end": ["t1", "l1", "r1"]}
# every triple on the scale the Axes puts its points on (the first tail sums to 10 as given)
_ON_SCALE = arrow_steps(_MOVES, _ENDS["start"], _ENDS["end"])  # the caller's step
_TAIL = {"start": _ENDS["start"]}  # the painter takes the tail; the step columns have defaults


def _projected(tax, shares):
    shares = np.asarray(shares, dtype=float)
    return tax.transProjection.transform(shares / shares.sum(axis=1, keepdims=True))


def test_arrows_run_from_the_start_shares_to_the_end_shares():
    fig, tax = _ternary()
    assert composition_arrows_panel(tax, _ON_SCALE, **_TAIL) is tax
    (arrows,) = tax.collections
    tails = _projected(tax, _MOVES[_ENDS["start"]])
    heads = _projected(tax, _MOVES[_ENDS["end"]])
    assert np.allclose(arrows.get_offsets(), tails)
    assert np.allclose(np.column_stack([arrows.U, arrows.V]), heads - tails)
    assert (arrows.angles, arrows.scale_units, arrows.scale) == ("xy", "xy", 1)
    assert tuple(arrows.get_facecolor()[0]) == to_rgba("C0", 0.8)
    assert arrows.width == 0.004
    plt.close(fig)


def test_arrows_take_one_colour_or_a_value_through_the_given_norm():
    fig, tax = _ternary()
    composition_arrows_panel(tax, _ON_SCALE, color="red", alpha=1.0, width=0.01, zorder=5, **_TAIL)
    arrows = tax.collections[0]
    assert tuple(arrows.get_facecolor()[0]) == to_rgba("red")
    assert (arrows.width, arrows.get_zorder()) == (0.01, 5)
    plt.close(fig)

    norm = Normalize(0, 4)
    fig, tax = _ternary()
    composition_arrows_panel(tax, _ON_SCALE, color_col="v", cmap="magma", norm=norm, **_TAIL)
    arrows = tax.collections[0]
    assert arrows.get_array().tolist() == [1.0, 3.0]
    assert arrows.norm is norm
    assert arrows.get_cmap().name == "magma"
    plt.close(fig)


def test_the_painters_name_no_corner_and_take_no_labels():
    fig, tax = _ternary()
    tax.set_tlabel("T")  # the cell's
    composition_panel(tax, _DF, **_KW)
    composition_arrows_panel(tax, _ON_SCALE, **_TAIL)
    assert (tax.get_tlabel(), tax.get_llabel(), tax.get_rlabel()) == ("T", "", "")
    with pytest.raises(TypeError, match="labels"):
        composition_panel(tax, _DF, **{**_KW, "labels": ["T", "L", "R"]})
    with pytest.raises(TypeError, match="labels"):
        composition_arrows_panel(tax, _ON_SCALE, **{**_TAIL, "labels": ["a", "b", "c"]})
    plt.close(fig)


def test_the_arrows_are_the_tail_and_the_step_in_the_rows_and_nothing_is_computed():
    # the step columns are the caller's own, and not the difference of anything in the frame
    own = _ON_SCALE.assign(dt=[0.1, 0.0], dl=[-0.1, 0.2], dr=[0.0, -0.2])
    fig, tax = _ternary()
    composition_arrows_panel(tax, own, start=_ENDS["start"], step=("dt", "dl", "dr"))
    (arrows,) = tax.collections
    tails = own[_ENDS["start"]].to_numpy()
    heads = tails + own[["dt", "dl", "dr"]].to_numpy()
    expected = _projected(tax, pd.DataFrame(heads)) - _projected(tax, pd.DataFrame(tails))
    assert np.allclose(np.column_stack([arrows.U, arrows.V]), expected)
    plt.close(fig)

    fig, tax = _ternary()
    removed = {**_ENDS}  # the head's shares: the painter subtracted the tail from them
    with pytest.raises(TypeError, match="end"):
        composition_arrows_panel(tax, _ON_SCALE, **removed)
    with pytest.raises(KeyError, match="step_top"):  # no step in the rows: none is worked out
        composition_arrows_panel(tax, scale_shares(_MOVES, _ENDS["start"]), **_TAIL)
    assert not tax.collections
    plt.close(fig)


def test_arrows_follow_an_axes_made_with_another_sum():
    fig = plt.figure(figsize=(4, 4), dpi=100)
    tax = fig.add_subplot(projection="ternary", ternary_sum=100.0)
    percent = arrow_steps(_MOVES, _ENDS["start"], _ENDS["end"], total=100.0)
    composition_arrows_panel(tax, percent, **_TAIL)
    (arrows,) = tax.collections
    tails = tax.transProjection.transform(percent[_ENDS["start"]].to_numpy())
    heads = tax.transProjection.transform(percent[_ENDS["end"]].to_numpy())
    assert np.allclose(arrows.get_offsets(), tails)
    assert np.allclose(np.column_stack([arrows.U, arrows.V]), heads - tails)
    plt.close(fig)
