"""Unit tests for the beeswarm helpers: limits, the dots' positions on an Axes, margins."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

from idd_figures.idd_beeswarm import SCATTER_LW, idd_beeswarm
from idd_figures.lib.frames import level_order
from idd_figures.lib.helpers.beeswarm import (
    BEESWARM_DOTS,
    beeswarm_limits,
    beeswarm_margins,
    beeswarm_positions,
)
from idd_figures.lib.helpers.ticks import category_ticks
from idd_figures.lib.layouts.grids import cell, grid, on_axes, paint, panel_grid
from idd_figures.lib.painters.scatter import scatter_panel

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


def _axes_with_limits(df=_DF, **options):
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.set(**beeswarm_limits(df, category="group", value="value", **options))
    return fig, ax


# --- beeswarm_limits ------------------------------------------------------------------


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


# --- beeswarm_positions ---------------------------------------------------------------


def test_positions_keep_the_rows_and_add_the_dot_columns():
    fig, ax = _axes_with_limits()
    before = plt.get_fignums()
    placed = beeswarm_positions(ax, _DF, **_KW)
    assert plt.get_fignums() == before  # the helper makes no figure
    assert not ax.collections  # and draws nothing
    added = ["swarm_x", "swarm_y", "swarm_size", "swarm_move", "swarm_linewidth"]
    assert list(placed.columns) == [*_DF.columns, *added]
    assert placed[list(_DF.columns)].equals(_DF)
    assert np.isfinite(placed[added].to_numpy()).all()
    # value-exact layout: the value coordinates are the data's, and no dot has moved
    assert placed["swarm_y"].tolist() == pytest.approx(_DF["value"].tolist())
    assert (placed["swarm_move"] == 0).all()
    assert (placed["swarm_size"] == placed["swarm_size"].iloc[0]).all()
    assert placed["swarm_size"].dtype == "float64"
    assert (placed["swarm_linewidth"] == SCATTER_LW).all()
    plt.close(fig)


@pytest.mark.filterwarnings("ignore:no valid layout")  # the size is forced; the move is the point
def test_the_move_is_the_distance_from_the_value_along_the_value_axis():
    """With a ``phi`` the engine may move a dot along the value axis: ``swarm_move`` is
    how far, whichever axis the values are on."""
    crowded = pd.DataFrame({"value": np.repeat([0.0, 0.01, 0.02], 12), "group": "a"})
    for orient, along in (("v", "swarm_y"), ("h", "swarm_x")):
        fig, ax = plt.subplots(figsize=(4, 4))
        ax.set(
            **beeswarm_limits(
                crowded, category="group", value="value", orient=orient, value_lim=(-1, 1)
            )
        )
        placed = beeswarm_positions(
            ax,
            crowded,
            category="group",
            value="value",
            orient=orient,
            margin=0.1,
            phi=0.01,
            s_min=150,
            max_iterations=2,
        )
        moved = (placed[along] - crowded["value"]).abs()
        assert placed["swarm_move"].tolist() == pytest.approx(moved.tolist())
        assert (placed["swarm_move"] >= 0).all()
        assert placed["swarm_move"].max() > 0  # some dot left its value
        plt.close(fig)


def test_the_placement_allows_for_the_stroke_the_dots_are_drawn_with():
    """A thinner stroke is a smaller dot: at one fill size the dots sit closer together,
    and the rows carry the width for the painter."""
    spread = {}
    for linewidth in (SCATTER_LW, 0.5, 0.0):
        fig, ax = _axes_with_limits()
        placed = beeswarm_positions(
            ax, _DF, category="group", value="value", linewidth=linewidth, s_min=60, s_max=60
        )
        assert placed["swarm_size"].iloc[0] == pytest.approx(60.0)
        assert (placed["swarm_linewidth"] == linewidth).all()
        slots = placed["group"].map({"a": 0, "b": 1, "c": 2})
        spread[linewidth] = (placed["swarm_x"] - slots).abs().max()
        plt.close(fig)
    assert spread[0.0] < spread[0.5] < spread[SCATTER_LW]
    fig, ax = _axes_with_limits()
    with pytest.raises(ValueError, match="linewidth"):
        beeswarm_positions(ax, _DF, linewidth=-1, **_KW)
    plt.close(fig)


def test_without_a_category_the_rows_are_one_swarm():
    one = _DF.assign(same="all")
    limits = beeswarm_limits(_DF, value="value")
    assert limits == beeswarm_limits(one, category="same", value="value")
    assert limits["xlim"] == pytest.approx((-1.0, 1.0))  # one line at 0
    assert beeswarm_margins(_DF)["centres"] == [0.0]
    fig, (plain, named) = plt.subplots(1, 2, figsize=(10, 4))
    for ax in (plain, named):
        ax.set(**limits)
    alone = beeswarm_positions(plain, _DF, value="value", **_FAST)
    with_column = beeswarm_positions(named, one, category="same", value="value", **_FAST)
    assert np.allclose(alone["swarm_x"], with_column["swarm_x"])
    assert alone["swarm_size"].iloc[0] == pytest.approx(with_column["swarm_size"].iloc[0])
    assert list(alone.columns)[: len(_DF.columns)] == list(_DF.columns)  # no column added for it
    with pytest.raises(ValueError, match="category_order"):
        beeswarm_positions(plain, _DF, value="value", category_order=["a"], **_FAST)
    plt.close(fig)


def test_positions_read_the_limits_and_set_none():
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.set(xlim=(-2, 4), ylim=(-9, 9))
    beeswarm_positions(ax, _DF, **_KW)
    assert ax.get_xlim() == (-2, 4)
    assert ax.get_ylim() == (-9, 9)
    plt.close(fig)


def test_limits_that_are_still_automatic_raise():
    fig, (untouched, half_set) = plt.subplots(1, 2, figsize=(10, 4))
    with pytest.raises(ValueError, match="still automatic"):
        beeswarm_positions(untouched, _DF, **_KW)
    half_set.set_ylim(-9, 9)  # the category axis is still automatic
    with pytest.raises(ValueError, match="still automatic"):
        beeswarm_positions(half_set, _DF, **_KW)
    plt.close(fig)


def test_horizontal_one_sided_puts_the_categories_on_y():
    fig, ax = _axes_with_limits(orient="h", one_sided=True)
    placed = beeswarm_positions(ax, _DF, orient="h", one_sided=True, **_KW)
    slots = np.repeat([0.0, 1.0, 2.0], _N // 3)
    assert np.all(placed["swarm_y"] >= slots - 1e-9)  # every dot on or above its category's line
    assert placed["swarm_x"].tolist() == pytest.approx(_DF["value"].tolist())
    plt.close(fig)


def test_category_order_sets_the_slots_and_rejects_unlisted_categories():
    fig, ax = _axes_with_limits(category_order=["c", "a", "b"])
    placed = beeswarm_positions(ax, _DF, category_order=["c", "a", "b"], **_KW)
    centre = placed.groupby("group")["swarm_x"].median()
    assert centre["c"] < centre["a"] < centre["b"]
    with pytest.raises(ValueError, match="not in category_order"):
        beeswarm_positions(ax, _DF, category_order=["a", "b"], **_KW)
    with pytest.raises(TypeError):  # an unknown name goes to the engine, which rejects it
        beeswarm_positions(ax, _DF, order=["c", "a", "b"], **_KW)
    plt.close(fig)


def test_a_frame_with_any_index_is_placed_whole():
    # the dots are aligned to the rows by position; joining on the index lost every row here
    shifted = _DF.set_index(np.arange(500, 500 + _N))
    fig, (plain, moved) = plt.subplots(1, 2, figsize=(10, 4))
    for ax in (plain, moved):
        ax.set(**beeswarm_limits(_DF, category="group", value="value"))
    first = beeswarm_positions(plain, _DF, **_KW)
    second = beeswarm_positions(moved, shifted, **_KW)
    assert second.index.tolist() == shifted.index.tolist()
    assert np.isfinite(second["swarm_x"]).all()
    assert np.allclose(first["swarm_x"], second["swarm_x"])
    plt.close(fig)


def test_engine_options_pass_through_and_unknown_ones_raise():
    fig, ax = _axes_with_limits()
    beeswarm_positions(ax, _DF, method="hex", **_KW)
    with pytest.raises(TypeError, match="not_an_option"):
        beeswarm_positions(ax, _DF, not_an_option=1, **_KW)
    with pytest.raises(ValueError, match="method"):
        beeswarm_positions(ax, _DF, method="triangle", **_KW)
    plt.close(fig)


# --- beeswarm_margins -----------------------------------------------------------------


def test_margins_list_each_categorys_line_and_its_margin_lines():
    both = beeswarm_margins(_DF, category="group", margin=0.4)
    assert both["centres"] == [0.0, 1.0, 2.0]
    assert both["margins"] == pytest.approx([-0.4, 0.4, 0.6, 1.4, 1.6, 2.4])
    one = beeswarm_margins(_DF, category="group", one_sided=True)
    assert one["margins"] == [0.5, 1.5, 2.5]
    listed = beeswarm_margins(_DF, category="group", category_order=["x", "c", "a", "b"])
    assert listed["centres"] == [1.0, 2.0, 3.0]


# --- a beeswarm: the positions drawn by scatter_panel ---------------------------------


def test_the_dot_options_name_the_columns_the_placement_adds():
    assert BEESWARM_DOTS["linewidths"] == "swarm_linewidth"
    assert (BEESWARM_DOTS["x"], BEESWARM_DOTS["y"], BEESWARM_DOTS["size"]) == (
        "swarm_x",
        "swarm_y",
        "swarm_size",
    )


def _beeswarm_cell(**values):
    content = paint(
        scatter_panel,
        on_axes(beeswarm_positions, _DF, **_KW),
        hue="kind",
        colors=_PALETTE,
        **BEESWARM_DOTS,
    )
    return cell((0, 0), content, name="swarm", **values)


def test_a_cell_with_the_limits_holds_a_beeswarm():
    spec = grid(
        (1, 1),
        [
            _beeswarm_cell(
                xticks=category_ticks(level_order(_DF["group"])),
                **beeswarm_limits(_DF, category="group", value="value"),
            )
        ],
    )
    fig = panel_grid(spec, figsize=(6, 4))
    swarm = fig.axes_by_name["swarm"]
    assert [c.get_label() for c in swarm.collections] == ["u", "v"]
    points = _offsets(swarm)
    assert len(points) == _N
    assert sorted(points[:, 1]) == pytest.approx(sorted(_DF["value"]))
    assert swarm.get_xlim() == pytest.approx((-1.0, 3.0))
    assert [t.get_text() for t in swarm.get_xticklabels()] == ["a", "b", "c"]
    assert tuple(swarm.collections[0].get_facecolor()[0]) == to_rgba(_PALETTE["u"])
    assert swarm.collections[0].get_linewidths().tolist() == [SCATTER_LW]
    assert len(swarm.collections[0].get_sizes()) == 1  # one size, drawn as one marker
    # the figure keeps the dots as they were placed, by the cell's name
    (placed,) = fig.rows_by_name["swarm"]
    assert sorted(placed["swarm_x"]) == pytest.approx(sorted(points[:, 0]))
    assert (placed["swarm_move"] == 0).all()
    plt.close(fig)


def test_a_thin_outline_is_placed_for_and_drawn():
    content = paint(
        scatter_panel,
        on_axes(beeswarm_positions, _DF, linewidth=0.5, **_KW),
        color="C0",
        **{**BEESWARM_DOTS, "edgecolors": "black"},
    )
    spec = grid(
        (1, 1),
        [
            cell(
                (0, 0),
                content,
                name="swarm",
                **beeswarm_limits(_DF, category="group", value="value"),
            )
        ],
    )
    fig = panel_grid(spec, figsize=(6, 4))
    dots = fig.axes_by_name["swarm"].collections[0]
    assert dots.get_linewidths().tolist() == [0.5]
    assert tuple(dots.get_edgecolor()[0]) == to_rgba("black")
    plt.close(fig)


def test_a_cell_without_limits_raises():
    with pytest.raises(ValueError, match="still automatic"):
        panel_grid(grid((1, 1), [_beeswarm_cell()]), figsize=(6, 4))
    plt.close("all")


def test_idd_beeswarm_draws_what_the_pieces_draw():
    # two figures of the same size: the engine works in pixels, so the boxes must match
    fig_direct, direct = plt.subplots(figsize=(6, 4))
    fig_wrapped, wrapped = plt.subplots(figsize=(6, 4))
    direct.set(**beeswarm_limits(_DF, category="group", value="value"))
    placed = beeswarm_positions(direct, _DF, **_KW)
    scatter_panel(direct, placed, hue="kind", colors=_PALETTE, **BEESWARM_DOTS)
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
    assert [t.get_text() for t in wrapped.get_xticklabels()] == ["a", "b", "c"]
    # idd_beeswarm, the pieces' caller, sets the limits a beeswarm is usually given
    assert (wrapped.get_xlim(), wrapped.get_ylim()) == (direct.get_xlim(), direct.get_ylim())
    plt.close(fig_direct)
    plt.close(fig_wrapped)


def test_idd_beeswarm_draws_the_margin_lines_and_rejects_a_hue_value_without_a_colour():
    fig, ax = plt.subplots(figsize=(6, 4))
    idd_beeswarm(
        _DF,
        x_var="group",
        y_var="value",
        color_var=None,
        color_dict=None,
        ax=ax,
        draw_margin=True,
        **_FAST,
    )
    assert len(ax.lines) == 9  # per category: two margins and the centre line
    (dots,) = ax.collections
    assert tuple(dots.get_facecolor()[0]) == to_rgba("C0")
    with pytest.raises(ValueError, match="no colour for the hue values"):
        idd_beeswarm(
            _DF, x_var="group", y_var="value", color_var="kind", color_dict={"u": "red"}, ax=ax
        )
    plt.close(fig)
