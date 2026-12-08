"""Unit tests for beeswarm_panel: the beeswarm engine under the painter contract."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

from idd_figures.idd_beeswarm import idd_beeswarm
from idd_figures.lib.layouts.grids import cell, grid, paint, panel_grid
from idd_figures.lib.painters.beeswarm import beeswarm_limits, beeswarm_panel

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


def _set_limits(ax, df=_DF, **options):
    """The caller's step before the painter: the limits the dots are placed against."""
    ax.set(**beeswarm_limits(df, category="group", value="value", **options))


def _swarm_in_its_limits(ax, df, **options):
    """A grid cell's content: the limits first, then the painter."""
    ax.set(**beeswarm_limits(df, category=options["category"], value=options["value"]))
    return beeswarm_panel(ax, df, **options)


def test_draws_every_row_once_and_returns_the_axes():
    fig, ax = plt.subplots(figsize=(6, 4))
    before = plt.get_fignums()
    _set_limits(ax)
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
    _set_limits(ax)
    beeswarm_panel(ax, _DF, color="purple", **_KW)
    (dots,) = ax.collections
    assert tuple(dots.get_facecolor()[0]) == to_rgba("purple")
    assert ax.get_legend_handles_labels()[1] == []
    plt.close(fig)


def test_beeswarm_limits_come_from_the_data_or_are_the_given_ones():
    low, high = _DF["value"].min(), _DF["value"].max()
    spread = high - low
    usual = beeswarm_limits(_DF, category="group", value="value")
    assert usual["ylim"] == pytest.approx((low - 0.2 * spread, high + 0.2 * spread))
    assert usual["xlim"] == pytest.approx((-1.0, 3.0))  # margin 0.5 and edge_pad 0.5 each side
    chosen = beeswarm_limits(
        _DF, category="group", value="value", value_stretch=0.5, margin=0.4, edge_pad=0.1
    )
    assert chosen["ylim"] == pytest.approx((low - 0.5 * spread, high + 0.5 * spread))
    assert chosen["xlim"] == pytest.approx((-0.5, 2.5))
    given = beeswarm_limits(_DF, category="group", value="value", value_lim=(-9, 9))
    assert given["ylim"] == (-9, 9)


def test_beeswarm_limits_follow_the_orientation_the_side_and_the_order():
    flat = beeswarm_limits(_DF, category="group", value="value", orient="h", one_sided=True)
    upright = beeswarm_limits(_DF, category="group", value="value", one_sided=True)
    assert flat["ylim"] == pytest.approx((-0.15, 3.0))  # the unused side stays slim
    assert (flat["xlim"], flat["ylim"]) == (upright["ylim"], upright["xlim"])
    # two of five listed categories are in the rows: the limits span the slots that are used
    listed = beeswarm_limits(
        _DF, category="group", value="value", category_order=["x", "c", "a", "b", "y"]
    )
    assert listed["xlim"] == pytest.approx((0.0, 4.0))
    with pytest.raises(ValueError, match="not in category_order"):
        beeswarm_limits(_DF, category="group", value="value", category_order=["a", "b"])


def test_painter_reads_the_limits_and_sets_none():
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.set(xlim=(-2, 4), ylim=(-9, 9))
    beeswarm_panel(ax, _DF, **_KW)
    assert ax.get_xlim() == (-2, 4)
    assert ax.get_ylim() == (-9, 9)
    plt.close(fig)


def test_limits_that_are_still_automatic_raise():
    fig, (untouched, half_set) = plt.subplots(1, 2, figsize=(10, 4))
    with pytest.raises(ValueError, match="still automatic"):
        beeswarm_panel(untouched, _DF, **_KW)
    half_set.set_ylim(-9, 9)  # the category axis is still automatic
    with pytest.raises(ValueError, match="still automatic"):
        beeswarm_panel(half_set, _DF, **_KW)
    assert not untouched.collections
    assert not half_set.collections
    plt.close(fig)


@pytest.mark.parametrize(
    "gone", [{"value_lim": (-9, 9)}, {"value_stretch": 0.5}, {"edge_pad": 0.1}], ids=str
)
def test_the_limit_options_are_no_longer_the_painters(gone):
    fig, ax = plt.subplots(figsize=(6, 4))
    _set_limits(ax)
    with pytest.raises(TypeError, match=next(iter(gone))):
        beeswarm_panel(ax, _DF, **gone, **_KW)
    plt.close(fig)


def test_horizontal_one_sided_puts_the_categories_on_y():
    fig, ax = plt.subplots(figsize=(6, 4))
    _set_limits(ax, orient="h", one_sided=True)
    beeswarm_panel(ax, _DF, orient="h", one_sided=True, ylabel="group", xlabel="value", **_KW)
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b", "c"]
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("value", "group")
    points = _offsets(ax)
    slots = np.repeat([0.0, 1.0, 2.0], _N // 3)
    assert np.all(points[:, 1] >= slots - 1e-9)  # every dot on or above its category's line
    plt.close(fig)


def test_category_order_sets_the_category_axis_and_rejects_unlisted_categories():
    fig, ax = plt.subplots(figsize=(6, 4))
    _set_limits(ax, category_order=["c", "a", "b"])
    beeswarm_panel(ax, _DF, category_order=["c", "a", "b"], **_KW)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["c", "a", "b"]
    with pytest.raises(ValueError, match="not in category_order"):
        beeswarm_panel(ax, _DF, category_order=["a", "b"], **_KW)
    with pytest.raises(TypeError):  # the old name is gone; it does not reach the engine
        beeswarm_panel(ax, _DF, order=["c", "a", "b"], **_KW)
    plt.close(fig)


def test_a_hue_value_without_a_colour_raises():
    fig, ax = plt.subplots(figsize=(6, 4))
    _set_limits(ax)
    with pytest.raises(ValueError, match="no colour for the hue values"):
        beeswarm_panel(ax, _DF, hue="kind", colors={"u": "red"}, **_KW)
    plt.close(fig)


def test_a_frame_with_any_index_is_drawn_whole():
    # the dots are aligned to the rows by position; joining on the index lost every row here
    shifted = _DF.set_index(np.arange(500, 500 + _N))
    fig, (plain, moved) = plt.subplots(1, 2, figsize=(10, 4))
    _set_limits(plain)
    _set_limits(moved, shifted)
    beeswarm_panel(plain, _DF, hue="kind", colors=_PALETTE, **_KW)
    beeswarm_panel(moved, shifted, hue="kind", colors=_PALETTE, **_KW)
    assert np.isfinite(_offsets(moved)).all()
    assert np.allclose(_offsets(plain), _offsets(moved))
    plt.close(fig)


def test_draw_margin_adds_the_fitting_lines():
    fig, ax = plt.subplots(figsize=(6, 4))
    _set_limits(ax)
    beeswarm_panel(ax, _DF, draw_margin=True, **_KW)
    assert len(ax.lines) == 9  # per category: two margins and the centre line
    plt.close(fig)


def test_engine_options_pass_through_and_unknown_ones_raise():
    fig, ax = plt.subplots(figsize=(6, 4))
    _set_limits(ax)
    beeswarm_panel(ax, _DF, method="hex", **_KW)
    with pytest.raises(TypeError, match="not_an_option"):
        beeswarm_panel(ax, _DF, not_an_option=1, **_KW)
    with pytest.raises(ValueError, match="method"):
        beeswarm_panel(ax, _DF, method="triangle", **_KW)
    plt.close(fig)


def test_a_cell_whose_content_sets_the_limits_first_holds_a_beeswarm():
    content = paint(_swarm_in_its_limits, _DF, hue="kind", colors=_PALETTE, **_KW)
    fig = panel_grid(grid((1, 1), [cell((0, 0), content, name="swarm")]), figsize=(6, 4))
    swarm = fig.axes_by_name["swarm"]
    assert len(_offsets(swarm)) == _N
    assert swarm.get_xlim() == pytest.approx((-1.0, 3.0))
    plt.close(fig)


def test_the_painter_alone_in_a_cell_raises_for_want_of_limits():
    content = paint(beeswarm_panel, _DF, hue="kind", colors=_PALETTE, **_KW)
    with pytest.raises(ValueError, match="still automatic"):
        panel_grid(grid((1, 1), [cell((0, 0), content, name="swarm")]), figsize=(6, 4))
    plt.close("all")


def test_idd_beeswarm_draws_what_the_painter_draws():
    # two figures of the same size: the engine works in pixels, so the boxes must match
    fig_direct, direct = plt.subplots(figsize=(6, 4))
    fig_wrapped, wrapped = plt.subplots(figsize=(6, 4))
    _set_limits(direct)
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
    # idd_beeswarm, the painter's caller, sets the limits a beeswarm is usually given
    assert (wrapped.get_xlim(), wrapped.get_ylim()) == (direct.get_xlim(), direct.get_ylim())
    plt.close(fig_direct)
    plt.close(fig_wrapped)
