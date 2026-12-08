"""Unit tests for beeswarm_panel: the beeswarm engine under the painter contract."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

from idd_figures.idd_beeswarm import idd_beeswarm
from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
from idd_figures.lib.painters.beeswarm import beeswarm_panel

_RNG = np.random.default_rng(11)
_N = 45
_DF = pd.DataFrame(
    {
        "value": _RNG.normal(size=_N),
        "group": np.repeat(["a", "b", "c"], _N // 3),
        "kind": np.tile(["u", "v", "u"], _N // 3),
    }
)
_PALETTE = {"u": "#1f6f8b", "v": "#d95f02"}
_FAST = {"max_iterations": 8, "s_min": 4}
_KW = {"category": "group", "value": "value", **_FAST}


def _offsets(ax):
    return np.vstack([np.asarray(c.get_offsets()) for c in ax.collections])


def test_draws_every_row_once_and_returns_the_axes():
    fig, ax = plt.subplots(figsize=(6, 4))
    before = plt.get_fignums()
    out = beeswarm_panel(ax, _DF, hue="kind", colors=_PALETTE, **_KW)
    assert out is ax
    assert plt.get_fignums() == before  # the painter makes no figure
    assert [c.get_label() for c in ax.collections] == ["u", "v"]
    points = _offsets(ax)
    assert len(points) == _N
    assert np.isfinite(points).all()
    # value-exact layout: the value coordinates are the data's
    assert sorted(points[:, 1]) == pytest.approx(sorted(_DF["value"]))
    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b", "c"]
    plt.close(fig)


def test_without_hue_every_dot_takes_color():
    fig, ax = plt.subplots(figsize=(6, 4))
    beeswarm_panel(ax, _DF, color="purple", **_KW)
    (dots,) = ax.collections
    assert tuple(dots.get_facecolor()[0]) == to_rgba("purple")
    assert ax.get_legend_handles_labels()[1] == []
    plt.close(fig)


def test_limits_are_set_from_the_data_or_given():
    fig, (derived, given) = plt.subplots(1, 2, figsize=(10, 4))
    beeswarm_panel(derived, _DF, value_stretch=0.5, margin=0.4, edge_pad=0.1, **_KW)
    low, high = _DF["value"].min(), _DF["value"].max()
    assert derived.get_ylim() == pytest.approx(
        (low - 0.5 * (high - low), high + 0.5 * (high - low))
    )
    assert derived.get_xlim() == pytest.approx((-0.5, 2.5))
    beeswarm_panel(given, _DF, value_lim=(-9, 9), **_KW)
    assert given.get_ylim() == (-9, 9)
    plt.close(fig)


def test_horizontal_one_sided_puts_the_categories_on_y():
    fig, ax = plt.subplots(figsize=(6, 4))
    beeswarm_panel(ax, _DF, orient="h", one_sided=True, ylabel="group", xlabel="value", **_KW)
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b", "c"]
    assert ax.get_ylim()[0] == pytest.approx(-0.15)  # the unused side stays slim
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("value", "group")
    points = _offsets(ax)
    slots = np.repeat([0.0, 1.0, 2.0], _N // 3)
    assert np.all(points[:, 1] >= slots - 1e-9)  # every dot on or above its category's line
    plt.close(fig)


def test_category_order_sets_the_category_axis_and_rejects_unlisted_categories():
    fig, ax = plt.subplots(figsize=(6, 4))
    beeswarm_panel(ax, _DF, category_order=["c", "a", "b"], **_KW)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["c", "a", "b"]
    with pytest.raises(ValueError, match="not in category_order"):
        beeswarm_panel(ax, _DF, category_order=["a", "b"], **_KW)
    with pytest.raises(TypeError):  # the old name is gone; it does not reach the engine
        beeswarm_panel(ax, _DF, order=["c", "a", "b"], **_KW)
    plt.close(fig)


def test_a_hue_value_without_a_colour_raises():
    fig, ax = plt.subplots(figsize=(6, 4))
    with pytest.raises(ValueError, match="no colour for the hue values"):
        beeswarm_panel(ax, _DF, hue="kind", colors={"u": "red"}, **_KW)
    plt.close(fig)


def test_a_frame_with_any_index_is_drawn_whole():
    # the dots are aligned to the rows by position; joining on the index lost every row here
    shifted = _DF.set_index(np.arange(500, 500 + _N))
    fig, (plain, moved) = plt.subplots(1, 2, figsize=(10, 4))
    beeswarm_panel(plain, _DF, hue="kind", colors=_PALETTE, **_KW)
    beeswarm_panel(moved, shifted, hue="kind", colors=_PALETTE, **_KW)
    assert np.isfinite(_offsets(moved)).all()
    assert np.allclose(_offsets(plain), _offsets(moved))
    plt.close(fig)


def test_draw_margin_adds_the_fitting_lines():
    fig, ax = plt.subplots(figsize=(6, 4))
    beeswarm_panel(ax, _DF, draw_margin=True, **_KW)
    assert len(ax.lines) == 9  # per category: two margins and the centre line
    plt.close(fig)


def test_engine_options_pass_through_and_unknown_ones_raise():
    fig, ax = plt.subplots(figsize=(6, 4))
    beeswarm_panel(ax, _DF, method="hex", **_KW)
    with pytest.raises(TypeError, match="not_an_option"):
        beeswarm_panel(ax, _DF, not_an_option=1, **_KW)
    with pytest.raises(ValueError, match="method"):
        beeswarm_panel(ax, _DF, method="triangle", **_KW)
    plt.close(fig)


def test_painter_fills_a_grid_cell():
    spec = grid(
        (1, 1),
        [
            cell(
                (0, 0), paint(beeswarm_panel, _DF, hue="kind", colors=_PALETTE, **_KW), name="swarm"
            )
        ],
    )
    fig = panel_grid(spec, figsize=(6, 4))
    assert len(_offsets(fig.axes_by_name["swarm"])) == _N
    plt.close(fig)


def test_idd_beeswarm_draws_what_the_painter_draws():
    # two figures of the same size: the engine works in pixels, so the boxes must match
    fig_direct, direct = plt.subplots(figsize=(6, 4))
    fig_wrapped, wrapped = plt.subplots(figsize=(6, 4))
    beeswarm_panel(direct, _DF, hue="kind", colors=_PALETTE, **_KW)
    idd_beeswarm(
        _DF,
        x_var="group",
        y_var="value",
        color_var="kind",
        color_dict=_PALETTE,
        ax=wrapped,
        **_FAST,
    )
    assert np.array_equal(_offsets(direct), _offsets(wrapped))
    assert [c.get_sizes()[0] for c in direct.collections] == [
        c.get_sizes()[0] for c in wrapped.collections
    ]
    assert wrapped.get_xlabel() == ""
    plt.close(fig_direct)
    plt.close(fig_wrapped)
