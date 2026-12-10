"""Unit tests for pies_panel (the wedges are computed by helpers.pies.pie_wedges)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from matplotlib.ticker import AutoLocator

from idd_figures.lib.helpers.pies import pie_wedges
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
_FIRST = _DF[_DF["slot"] == 0.0]


def _extents(collection):
    """Each wedge path's (xmin, ymin, xmax, ymax), rounded."""
    return [tuple(np.round(p.get_extents().extents, 6) + 0.0) for p in collection.get_paths()]


def test_each_row_is_a_wedge_from_its_start_to_its_end_and_the_axes_is_returned():
    rows = pd.DataFrame(  # no helper: the caller's own angles and marker sizes
        {
            "slot": [0.0, 0.0, 0.0],
            "part": ["a", "b", "c"],
            "start": [90.0, 0.0, -90.0],
            "end": [0.0, -90.0, -270.0],
            "sweep": [90.0, 90.0, 180.0],
            "wedge_s": [400.0, 100.0, 400.0],
        }
    )
    fig, ax = plt.subplots()
    assert pies_panel(ax, rows, colors=_COLORS, **_KW) is ax
    (wedges,) = ax.collections
    # a: the quarter from 12 to 3 o'clock, b: 3 to 6, c: the left half
    assert _extents(wedges) == [
        (0.0, 0.0, 1.0, 1.0),
        (0.0, -1.0, 1.0, 0.0),
        (-1.0, -1.0, 0.0, 1.0),
    ]
    assert wedges.get_offsets().tolist() == [[0.0, 0.0]] * 3
    assert wedges.get_sizes().tolist() == [400.0, 100.0, 400.0]  # the sizes in the rows
    assert [tuple(c) for c in wedges.get_facecolor()] == [to_rgba(_COLORS[k]) for k in "abc"]
    assert tuple(wedges.get_edgecolor()[0]) == to_rgba("white")
    plt.close(fig)


def test_the_angle_and_size_columns_can_be_named():
    rows = pd.DataFrame(
        {
            "slot": [0.0],
            "part": ["a"],
            "from": [90.0],
            "to": [-90.0],
            "over": [180.0],
            "reach": [25.0],
            "whole": [64.0],
        }
    )
    names = {"start": "from", "end": "to", "sweep": "over", "s": "reach", "ring_s": "whole"}
    fig, ax = plt.subplots()
    pies_panel(ax, rows, ring=True, **names, **_KW)
    rings, wedges = ax.collections
    assert _extents(wedges) == [(0.0, -1.0, 1.0, 1.0)]
    assert wedges.get_sizes().tolist() == [25.0]
    assert rings.get_sizes().tolist() == [64.0]
    plt.close(fig)


def test_the_painter_takes_sizes_and_no_radius_to_square():
    wedges = pie_wedges(_FIRST, **_KW)
    fig, ax = plt.subplots()
    for removed in ({"max_radius": 10.0}, {"size": "size"}):
        with pytest.raises(TypeError, match=next(iter(removed))):
            pies_panel(ax, wedges, **{**_KW, **removed})
    plt.close(fig)


def test_the_wedges_are_drawn_in_points_at_the_data_position():
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    pies_panel(
        ax,
        pie_wedges(_FIRST.assign(height=2.0), y="height", angle="share", max_radius=18.0, **_KW),
        y="height",
        colors=_COLORS,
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


def test_each_wedge_is_as_large_as_its_row_says():
    fig, ax = plt.subplots()
    pies_panel(ax, pie_wedges(_FIRST, radius="level", max_radius=10.0, **_KW), **_KW)
    assert ax.collections[0].get_sizes().tolist() == [25.0, 100.0, 6.25]  # radii 5, 10, 2.5
    plt.close(fig)


def test_the_colour_cycle_follows_the_first_appearance_in_the_rows():
    fig, ax = plt.subplots()
    pies_panel(ax, pie_wedges(_FIRST, hue_order=["c", "a"], **_KW), **_KW)
    (wedges,) = ax.collections
    assert _extents(wedges) == [(0.0, -1.0, 1.0, 1.0), (-1.0, -1.0, 0.0, 1.0)]  # c right, a left
    assert [tuple(c) for c in wedges.get_facecolor()] == [to_rgba("C0"), to_rgba("C1")]
    plt.close(fig)


def test_a_full_sweep_is_a_circle_and_wedges_without_sweep_or_size_are_skipped():
    df = pd.DataFrame({"slot": [0.0, 0.0], "part": ["a", "b"], "share": [3.0, 0.0]})
    fig, ax = plt.subplots()
    pies_panel(ax, pie_wedges(df, angle="share", **_KW), **_KW)
    (wedges,) = ax.collections
    assert _extents(wedges) == [(-1.0, -1.0, 1.0, 1.0)]
    plt.close(fig)

    fig, ax = plt.subplots()
    sized = pie_wedges(df.assign(level=[0.0, 1.0]), radius="level", **_KW)
    pies_panel(ax, sized, **_KW)
    assert len(ax.collections[0].get_paths()) == 1  # the wedge of size 0 is not drawn
    plt.close(fig)


def test_ring_draws_the_full_circle_behind_every_pie():
    fig, ax = plt.subplots()
    wedges = pie_wedges(_DF, radius="level", max_radius=10.0, **_KW)
    pies_panel(ax, wedges, ring=True, zorder=3, **_KW)
    rings, drawn = ax.collections  # the ring first: at the wedges' level it is behind them
    assert rings.get_offsets().tolist() == [[0.0, 0.0], [1.0, 0.0]]
    assert rings.get_sizes().tolist() == [100.0, 100.0]  # full_s, the full radius squared
    assert rings.get_facecolor().size == 0  # an outline only
    assert rings.get_zorder() == 3  # the wedges' level: no level is computed from it
    assert drawn.get_zorder() == 3
    plt.close(fig)

    fig, ax = plt.subplots()
    look = {"facecolor": "0.9", "linestyle": "-", "zorder": 0.5}
    pies_panel(ax, pie_wedges(_DF, **_KW), ring=look, zorder=3, **_KW)
    assert tuple(ax.collections[0].get_facecolor()[0]) == to_rgba("0.9")
    assert ax.collections[0].get_zorder() == 0.5  # the ring's own level, when its dict gives one
    plt.close(fig)


def test_pies_sit_at_their_x_and_y():
    df = _DF.assign(height=[5.0] * 3 + [7.0] * 3)
    fig, ax = plt.subplots()
    pies_panel(ax, pie_wedges(df, y="height", **_KW), y="height", **_KW)
    offsets = ax.collections[0].get_offsets().tolist()
    assert offsets == [[0.0, 5.0]] * 3 + [[1.0, 7.0]] * 3
    plt.close(fig)


def test_nothing_on_the_axes_but_the_pies():
    fig, ax = plt.subplots()
    pies_panel(ax, pie_wedges(_DF, **_KW), **_KW)
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("", "")
    assert isinstance(ax.xaxis.get_major_locator(), AutoLocator)  # no ticks were set
    plt.close(fig)


def test_no_rows_draw_nothing():
    fig, ax = plt.subplots()
    assert pies_panel(ax, pie_wedges(_DF.iloc[:0], **_KW), ring=True, **_KW) is ax
    assert not ax.collections
    plt.close(fig)
