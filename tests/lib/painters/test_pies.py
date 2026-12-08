"""Unit tests for pies_panel."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

from idd_figures.lib.painters.pies import pies_panel

_DF = pd.DataFrame(
    {
        "slot": [0.0, 0.0, 0.0, 1.0, 1.0, 1.0],
        "part": ["a", "b", "c", "a", "b", "c"],
        "share": [1.0, 1.0, 2.0, 0.0, 0.0, 0.0],
        "level": [0.5, 1.0, 0.25, 1.0, 0.5, 0.5],
        "total": [4.0, 4.0, 4.0, 1.0, 1.0, 1.0],
    }
)
_KW = {"x": "slot", "hue": "part"}
_COLORS = {"a": "red", "b": "blue", "c": "green"}


def _extents(collection):
    """Each wedge path's (xmin, ymin, xmax, ymax), rounded."""
    return [tuple(np.round(p.get_extents().extents, 6) + 0.0) for p in collection.get_paths()]


def test_wedges_sweep_their_share_clockwise_from_the_top_and_return_the_axes():
    fig, ax = plt.subplots()
    assert pies_panel(ax, _DF[_DF["slot"] == 0.0], angle="share", colors=_COLORS, **_KW) is ax
    (wedges,) = ax.collections
    # a: the quarter from 12 to 3 o'clock, b: 3 to 6, c: the left half
    assert _extents(wedges) == [
        (0.0, 0.0, 1.0, 1.0),
        (0.0, -1.0, 1.0, 0.0),
        (-1.0, -1.0, 0.0, 1.0),
    ]
    assert wedges.get_offsets().tolist() == [[0.0, 0.0]] * 3
    assert wedges.get_sizes().tolist() == [400.0] * 3  # max_radius 20 points, squared
    assert [tuple(c) for c in wedges.get_facecolor()] == [to_rgba(_COLORS[k]) for k in "abc"]
    assert tuple(wedges.get_edgecolor()[0]) == to_rgba("white")
    plt.close(fig)


def test_no_angle_column_and_a_zero_sum_both_give_equal_sweeps():
    fig, ax = plt.subplots()
    pies_panel(ax, _DF, **_KW)  # angle=None
    (wedges,) = ax.collections
    assert len(wedges.get_paths()) == 6
    first = _extents(wedges)[:3]
    plt.close(fig)

    fig, ax = plt.subplots()
    pies_panel(ax, _DF[_DF["slot"] == 1.0], angle="share", **_KW)  # shares sum to zero
    assert _extents(ax.collections[0]) == first
    plt.close(fig)


def test_the_wedges_are_drawn_in_points_at_the_data_position():
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    pies_panel(
        ax,
        _DF[_DF["slot"] == 0.0].assign(height=2.0),
        y="height",
        angle="share",
        colors=_COLORS,
        max_radius=18.0,
        linewidth=0,
        **_KW,
    )
    ax.set_xlim(-1, 1)
    ax.set_ylim(1, 3)
    fig.canvas.draw()
    image = np.asarray(fig.canvas.buffer_rgba())
    centre_x, centre_y = ax.transData.transform((0.0, 2.0))
    reach = 18.0 * fig.dpi / 72  # the radius in pixels

    def pixel(dx, dy):
        row = round(image.shape[0] - (centre_y + dy * reach))
        return image[row, round(centre_x + dx * reach)][:3].tolist()

    assert pixel(0.5, 0.5) == [255, 0, 0]  # a: upper right
    assert pixel(0.5, -0.5) == [0, 0, 255]  # b: lower right
    assert pixel(-0.6, 0.0) == [0, 128, 0]  # c: left half
    assert pixel(1.15, 0.0) == [255, 255, 255]  # beyond the radius
    assert pixel(0.0, 1.15) == [255, 255, 255]
    plt.close(fig)


def test_radius_column_scales_each_wedge_by_radius_or_by_area():
    fig, ax = plt.subplots()
    pies_panel(ax, _DF[_DF["slot"] == 0.0], radius="level", max_radius=10.0, **_KW)
    assert ax.collections[0].get_sizes().tolist() == [25.0, 100.0, 6.25]  # radii 5, 10, 2.5
    plt.close(fig)

    fig, ax = plt.subplots()
    pies_panel(ax, _DF[_DF["slot"] == 0.0], radius="level", scale="area", max_radius=10.0, **_KW)
    assert ax.collections[0].get_sizes().tolist() == pytest.approx([50.0, 100.0, 25.0])
    plt.close(fig)


def test_a_value_per_pie_sizes_whole_pies_against_full_value():
    fig, ax = plt.subplots()
    pies_panel(ax, _DF, radius="total", max_radius=10.0, **_KW)  # full value: the largest, 4
    assert ax.collections[0].get_sizes().tolist() == [100.0] * 3 + [6.25] * 3
    plt.close(fig)

    fig, ax = plt.subplots()
    pies_panel(ax, _DF, radius="total", full_value=8.0, max_radius=10.0, **_KW)
    assert ax.collections[0].get_sizes().tolist() == [25.0] * 3 + [1.5625] * 3
    plt.close(fig)


def test_hue_order_picks_and_orders_the_wedges_and_the_cycle_colours_them():
    fig, ax = plt.subplots()
    pies_panel(ax, _DF[_DF["slot"] == 0.0], hue_order=["c", "a"], **_KW)
    (wedges,) = ax.collections
    assert _extents(wedges) == [(0.0, -1.0, 1.0, 1.0), (-1.0, -1.0, 0.0, 1.0)]  # c right, a left
    assert [tuple(c) for c in wedges.get_facecolor()] == [to_rgba("C0"), to_rgba("C1")]
    plt.close(fig)


def test_a_single_wedge_is_a_full_circle_and_empty_wedges_are_skipped():
    df = pd.DataFrame({"slot": [0.0, 0.0], "part": ["a", "b"], "share": [3.0, 0.0]})
    fig, ax = plt.subplots()
    pies_panel(ax, df, angle="share", **_KW)
    (wedges,) = ax.collections
    assert _extents(wedges) == [(-1.0, -1.0, 1.0, 1.0)]
    plt.close(fig)


def test_ring_draws_the_full_circle_behind_every_pie():
    fig, ax = plt.subplots()
    pies_panel(ax, _DF, radius="level", max_radius=10.0, ring=True, zorder=3, **_KW)
    rings, wedges = ax.collections
    assert rings.get_offsets().tolist() == [[0.0, 0.0], [1.0, 0.0]]
    assert rings.get_sizes().tolist() == [100.0, 100.0]
    assert rings.get_facecolor().size == 0  # an outline only
    assert rings.get_zorder() == 2.5
    assert wedges.get_zorder() == 3
    plt.close(fig)

    fig, ax = plt.subplots()
    pies_panel(ax, _DF, ring={"facecolor": "0.9", "linestyle": "-"}, **_KW)
    assert tuple(ax.collections[0].get_facecolor()[0]) == to_rgba("0.9")
    plt.close(fig)


def test_pies_sit_at_their_x_and_y():
    df = _DF.assign(height=[5.0] * 3 + [7.0] * 3)
    fig, ax = plt.subplots()
    pies_panel(ax, df, y="height", **_KW)
    offsets = ax.collections[0].get_offsets().tolist()
    assert offsets == [[0.0, 5.0]] * 3 + [[1.0, 7.0]] * 3
    plt.close(fig)


def test_an_unknown_scale_raises():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="scale must be one of"):
        pies_panel(ax, _DF, scale="diameter", **_KW)
    plt.close(fig)


def test_without_hue_order_the_wedges_follow_the_first_appearance_in_the_rows():
    fig, ax = plt.subplots()
    one = _DF[_DF["slot"] == 0.0].iloc[::-1]  # c (half), then b and a (a quarter each)
    pies_panel(ax, one, angle="share", colors=_COLORS, **_KW)
    (wedges,) = ax.collections
    assert [tuple(c) for c in wedges.get_facecolor()] == [
        to_rgba("green"),
        to_rgba("blue"),
        to_rgba("red"),
    ]
    assert _extents(wedges)[0] == (0.0, -1.0, 1.0, 1.0)  # c is the first wedge: the right half
    plt.close(fig)
