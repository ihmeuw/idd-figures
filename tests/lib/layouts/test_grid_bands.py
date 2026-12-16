"""Unit tests for the inch-sized layouts, the bands, the facet options and pair_grid."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LogNorm, Normalize
from matplotlib.patches import StepPatch

from idd_figures.lib.helpers.hexbin import hexbin_bins
from idd_figures.lib.layouts.grids import (
    banded_grid,
    cell,
    colorbar,
    facet_grid,
    grid,
    grid_span,
    inch_grid,
    inset,
    label,
    legend,
    paint,
    pair_grid,
    panel_grid,
)
from idd_figures.lib.painters.lines import lines_panel
from idd_figures.lib.painters.polygons import polygons_panel
from idd_figures.lib.style import legend_handles

_DF = pd.DataFrame(
    {
        "x": [0.0, 1.0] * 6,
        "y": [0.0, 1.0, 0.0, 2.0, 0.0, 3.0, 0.0, 10.0, 0.0, 20.0, 0.0, 30.0],
        "country": ["b", "b", "a", "a", "c", "c"] * 2,
        "kind": ["low"] * 6 + ["high"] * 6,
    }
)
_LINES = {"x": "x", "value": "y"}
_HANDLES = legend_handles({"one": "red", "two": "blue"}, kind="line")


def _inches(fig, ax):
    """An Axes' (left, bottom, width, height) in inches."""
    box = ax.get_position()
    width, height = fig.get_size_inches()
    return np.array([box.x0 * width, box.y0 * height, box.width * width, box.height * height])


def _painted(ax, _data=None):
    ax.plot([0, 1], [0, 1])
    return ax


# --- grid_span / inch_grid / inset --------------------------------------------------------


def test_grid_span_adds_the_gaps_between_the_panels():
    assert grid_span(1, 4.0, 0.25) == 4.0
    assert grid_span(3, 4.0, 0.25) == pytest.approx(14.0)  # three panels and two 1-inch gaps
    assert grid_span(2, 3.0, 0.0) == 6.0


def test_inch_grid_sizes_rows_columns_and_margins_in_inches():
    fig = inch_grid(
        [0.5, 3.0],
        [4.0, 1.0],
        [
            cell((0, slice(0, 2)), label("title"), name="top"),
            cell((1, 0), paint(_painted, None), name="body"),
            cell((1, 1), paint(_painted, None), name="side"),
        ],
        margins_in={"left": 1.0, "right": 0.5, "top": 0.25, "bottom": 0.75},
    )
    assert fig.get_size_inches().tolist() == pytest.approx([6.5, 4.5])
    axes = fig.axes_by_name
    assert _inches(fig, axes["body"]) == pytest.approx([1.0, 0.75, 4.0, 3.0])
    assert _inches(fig, axes["side"]) == pytest.approx([5.0, 0.75, 1.0, 3.0])
    assert _inches(fig, axes["top"]) == pytest.approx([1.0, 3.75, 5.0, 0.5])
    plt.close(fig)


def test_inch_grid_default_margins_and_unknown_sides():
    fig = inch_grid([2.0], [3.0], [cell((0, 0), paint(_painted, None), name="only")])
    assert fig.get_size_inches().tolist() == pytest.approx([3.0 + 0.8 + 0.25, 2.0 + 0.35 + 0.6])
    assert _inches(fig, fig.axes_by_name["only"]) == pytest.approx([0.8, 0.6, 3.0, 2.0])
    plt.close(fig)
    with pytest.raises(ValueError, match=r"margins_in takes .* got \['lft'\]"):
        inch_grid([2.0], [3.0], [], margins_in={"lft": 1.0})


def test_margins_with_an_unknown_side_raise():
    spec = grid((1, 1), [cell((0, 0), paint(_painted, None))], margins={"hspace": 0.2})
    with pytest.raises(ValueError, match=r"margins takes .* got \['hspace'\]"):
        panel_grid(spec, figsize=(4, 3))


def test_inset_places_its_content_in_a_sub_box_of_the_cell():
    inner = inset(paint(_painted, None), left=0.25, right=0.75, bottom=0.1, top=0.6, name="in")
    fig = inch_grid(
        [2.0],
        [4.0],
        [cell((0, 0), inner)],
        margins_in=dict.fromkeys(("left", "right", "top", "bottom"), 1.0),
    )
    assert _inches(fig, fig.axes_by_name["in"]) == pytest.approx([1.0 + 1.0, 1.0 + 0.2, 2.0, 1.0])
    plt.close(fig)


def test_inset_refuses_an_empty_or_outside_box():
    for sides in ({"left": 0.5, "right": 0.5}, {"bottom": 0.7, "top": 0.2}, {"right": 1.2}):
        with pytest.raises(ValueError, match="inset needs"):
            inset(paint(_painted, None), **sides)


# --- banded_grid ---------------------------------------------------------------------------


def test_banded_grid_adds_each_band_as_a_cell_of_its_declared_size():
    mappable = ScalarMappable(norm=Normalize(0, 1), cmap="viridis")
    fig = banded_grid(
        grid((1, 1), [cell((0, 0), paint(_painted, None), name="body")]),
        body_size=(4.0, 3.0),
        title="a title",
        legend=_HANDLES,
        colorbar=mappable,
        margins_in={"left": 1.0, "right": 0.5, "top": 0.25, "bottom": 0.75},
    )
    # wide: margins, body and the bar column; tall: margins, body, legend row and title row
    assert fig.get_size_inches().tolist() == pytest.approx([6.1, 4.95])
    axes = fig.axes_by_name
    assert _inches(fig, axes["body"]) == pytest.approx([1.0, 0.75, 4.0, 3.0])
    assert _inches(fig, axes["legend"]) == pytest.approx([1.0, 3.75, 4.6, 0.45])
    assert _inches(fig, axes["title"]) == pytest.approx([1.0, 4.2, 4.6, 0.5])
    # the bar: 15% to 40% of the 0.6-inch column, over the middle 70% of the body's height
    assert _inches(fig, axes["colorbar"]) == pytest.approx([5.0 + 0.09, 0.75 + 0.45, 0.15, 2.1])
    assert axes["title"].texts[0].get_text() == "a title"
    box = axes["legend"].get_legend()
    assert [t.get_text() for t in box.get_texts()] == ["one", "two"]
    assert box._ncols == 2  # one line
    assert not box.get_frame_on()
    assert len(axes["colorbar"].collections) + len(axes["colorbar"].images) > 0
    plt.close(fig)


def test_banded_grid_takes_nodes_and_band_sizes():
    mappable = ScalarMappable(norm=Normalize(0, 1), cmap="viridis")
    fig = banded_grid(
        paint(_painted, None),
        body_size=(4.0, 3.0),
        title=label("styled", fontsize=20, fontweight="bold"),
        legend=legend(_HANDLES, ncol=1, title="key"),
        colorbar=colorbar(mappable, label="value"),
        title_h=1.0,
        legend_h=0.8,
        colorbar_w=1.0,
        margins_in=dict.fromkeys(("left", "right", "top", "bottom"), 0.5),
    )
    assert fig.get_size_inches().tolist() == pytest.approx([6.0, 5.8])
    axes = fig.axes_by_name
    assert axes["title"].texts[0].get_fontsize() == 20
    assert axes["legend"].get_legend()._ncols == 1
    assert axes["legend"].get_legend().get_title().get_text() == "key"
    assert axes["colorbar"].get_ylabel() == "value"
    assert _inches(fig, axes["title"])[3] == pytest.approx(1.0)
    assert _inches(fig, axes["legend"])[3] == pytest.approx(0.8)
    plt.close(fig)


def test_banded_grid_without_bands_is_the_body_and_the_margins():
    fig = banded_grid(paint(_painted, None), body_size=(4.0, 3.0))
    assert fig.get_size_inches().tolist() == pytest.approx([4.0 + 1.05, 3.0 + 0.95])
    assert len(fig.axes) == 1
    plt.close(fig)


def test_headroom_keeps_an_empty_row_between_the_bands_and_the_body():
    kw = {"body_size": (4.0, 3.0), "legend": _HANDLES}
    plain = banded_grid(
        paint(
            _painted,
            None,
        ),
        **kw,
    )
    roomy = banded_grid(
        grid((1, 1), [cell((0, 0), paint(_painted, None), name="body")]), headroom=0.3, **kw
    )
    assert roomy.get_size_inches()[1] == pytest.approx(plain.get_size_inches()[1] + 0.3)
    body, band = (
        _inches(roomy, roomy.axes_by_name["body"]),
        _inches(roomy, roomy.axes_by_name["legend"]),
    )
    assert band[1] - (body[1] + body[3]) == pytest.approx(0.3)
    assert body[2:] == pytest.approx([4.0, 3.0])
    plt.close("all")


def test_the_legend_row_goes_under_the_body_with_room_for_the_axis():
    mappable = ScalarMappable(norm=Normalize(0, 1), cmap="viridis")
    fig = banded_grid(
        grid((1, 1), [cell((0, 0), paint(_painted, None), name="body")]),
        body_size=(4.0, 3.0),
        title="a title",
        legend=_HANDLES,
        colorbar=mappable,
        legend_at="below",
        footroom=0.6,
        margins_in={"left": 1.0, "right": 0.5, "top": 0.25, "bottom": 0.2},
    )
    # tall: bottom margin, legend row, room for the axis, body, title row, top margin
    assert fig.get_size_inches().tolist() == pytest.approx(
        [6.1, 0.2 + 0.45 + 0.6 + 3.0 + 0.5 + 0.25]
    )
    axes = fig.axes_by_name
    assert _inches(fig, axes["legend"]) == pytest.approx([1.0, 0.2, 4.6, 0.45])
    assert _inches(fig, axes["body"]) == pytest.approx([1.0, 1.25, 4.0, 3.0])
    assert _inches(fig, axes["title"]) == pytest.approx([1.0, 4.25, 4.6, 0.5])
    # the bar stays beside the body
    assert _inches(fig, axes["colorbar"])[1] == pytest.approx(1.25 + 0.45)
    assert [t.get_text() for t in axes["legend"].get_legend().get_texts()] == ["one", "two"]
    with pytest.raises(ValueError, match="legend_at"):
        banded_grid(paint(_painted, None), body_size=(4.0, 3.0), legend=_HANDLES, legend_at="left")
    plt.close("all")


def test_facet_grid_puts_the_legend_under_the_panels():
    kw = {"col": "kind", "panel": (3.0, 2.0), "legend": _HANDLES, "titles": True}
    over = facet_grid(_DF, lines_panel, panel_kwargs=_LINES, **kw)
    under = facet_grid(_DF, lines_panel, panel_kwargs=_LINES, legend_at="below", footroom=0.5, **kw)
    top = _inches(over, over.axes_by_name["0_0"])
    low = _inches(under, under.axes_by_name["0_0"])
    band = _inches(under, under.axes_by_name["legend"])
    assert band[1] + band[3] + 0.5 == pytest.approx(low[1])  # legend, room, then the panels
    assert _inches(over, over.axes_by_name["legend"])[1] > top[1] + top[3]
    assert low[2:] == pytest.approx([3.0, 2.0])
    # panel titles need no reserved room when no band is over the panels
    assert under.get_size_inches()[1] == pytest.approx(over.get_size_inches()[1] - 0.3 + 0.5)
    with pytest.raises(ValueError, match="footroom"):
        facet_grid(_DF, lines_panel, panel_kwargs=_LINES, col="kind", footroom=0.5)
    plt.close("all")


# --- legends and colour bars are drawn after the painters -----------------------------------


def test_a_colorbar_listed_before_its_panel_gets_the_norm_the_panel_scales():
    rng = np.random.default_rng(0)
    cloud = pd.DataFrame({"x": rng.normal(size=400), "y": rng.normal(size=400)})
    bins = hexbin_bins(cloud, x="x", y="y", gridsize=8)
    norm = LogNorm()  # no limits: the panel's painter gives it the counts' range
    spec = grid(
        (1, 2),
        [
            cell((0, 0), colorbar(ScalarMappable(norm=norm, cmap="viridis")), name="bar"),
            cell(
                (0, 1),
                paint(polygons_panel, bins, x="x", y="y", polygon="bin", value="count", norm=norm),
                name="bins",
            ),
        ],
        width_ratios=[0.05, 0.95],
    )
    fig = panel_grid(spec, figsize=(6, 4))
    counts = fig.axes_by_name["bins"].collections[0].get_array()
    assert (norm.vmin, norm.vmax) == (counts.min(), counts.max())
    assert fig.axes_by_name["bar"].get_ylim() == pytest.approx((counts.min(), counts.max()))
    assert fig.axes[0] is fig.axes_by_name["bar"]  # the Axes are still created in tree order
    plt.close(fig)


def test_a_legend_cell_takes_its_own_loc():
    spec = grid((1, 1), [cell((0, 0), legend(_HANDLES, loc="upper left"), name="key")])
    fig = panel_grid(spec, figsize=(3, 2))
    assert fig.axes_by_name["key"].get_legend()._loc == 2  # upper left; the default is center
    plt.close(fig)


# --- facet_grid options ---------------------------------------------------------------------


def test_facet_orders_choose_and_arrange_the_panels():
    fig = facet_grid(
        _DF, lines_panel, row="kind", col="country", row_order=["low", "high"],
        col_order=["c", "a"], panel_kwargs=_LINES, titles=True,
    )  # fmt: skip
    axes = fig.axes_by_name
    assert sorted(axes) == ["0_0", "0_1", "1_0", "1_1"]  # "b" is not listed: no panel
    assert [axes[k].get_title() for k in ("0_0", "0_1", "1_0")] == [
        "low | c",
        "low | a",
        "high | c",
    ]
    assert axes["0_0"].lines[0].get_ydata().tolist() == [0.0, 3.0]
    assert axes["1_1"].lines[0].get_ydata().tolist() == [0.0, 20.0]
    plt.close(fig)

    fig = facet_grid(
        _DF, lines_panel, col="country", panel_kwargs={**_LINES, "hue": "kind"}, titles=True
    )
    axes = fig.axes_by_name  # no order given: the facets and the lines as the rows list them
    assert [axes[f"0_{j}"].get_title() for j in range(3)] == ["b", "a", "c"]
    assert axes["0_0"].lines[0].get_ydata().tolist() == [0.0, 1.0]  # "b", its "low" line first
    assert axes["0_0"].lines[1].get_ydata().tolist() == [0.0, 10.0]
    plt.close(fig)


def test_titles_from_a_mapping_by_value_or_by_tuple():
    by_value = {"a": "Alpha", "b": "Beta"}
    fig = facet_grid(_DF, lines_panel, col="country", panel_kwargs=_LINES, titles=by_value)
    assert [fig.axes_by_name[f"0_{j}"].get_title() for j in range(3)] == ["Beta", "Alpha", ""]
    plt.close(fig)
    fig = facet_grid(_DF, lines_panel, col="country", panel_kwargs=_LINES, titles={("c",): "Gamma"})
    assert fig.axes_by_name["0_2"].get_title() == "Gamma"
    plt.close(fig)


def test_sharey_by_row_links_the_rows_and_not_the_columns():
    kw = {"row": "kind", "col": "country", "row_order": ["low", "high"], "panel_kwargs": _LINES}
    fig = facet_grid(_DF, lines_panel, sharey="row", **kw)
    axes = fig.axes_by_name
    assert axes["0_0"].get_ylim() == axes["0_2"].get_ylim()
    assert axes["0_0"].get_ylim() != axes["1_0"].get_ylim()
    assert axes["0_0"].get_ylim()[1] > 3.0  # the row's largest value, on every panel of it
    plt.close(fig)

    fig = facet_grid(_DF, lines_panel, sharey="col", **kw)
    axes = fig.axes_by_name
    assert axes["0_0"].get_ylim() == axes["1_0"].get_ylim()
    assert axes["0_0"].get_ylim() != axes["0_1"].get_ylim()
    plt.close(fig)


def test_outer_tick_labels_and_axis_labels():
    def shown(ax):
        fig.canvas.draw()
        return (
            any(t.get_visible() and t.get_text() for t in ax.get_xticklabels()),
            any(t.get_visible() and t.get_text() for t in ax.get_yticklabels()),
        )

    fig = facet_grid(
        _DF, lines_panel, row="kind", col="country", sharex=True, sharey="row",
        tick_labels="outer", xlabel="time", ylabel="level", panel_kwargs=_LINES,
    )  # fmt: skip
    axes = fig.axes_by_name
    assert shown(axes["0_0"]) == (False, True)
    assert shown(axes["0_1"]) == (False, False)
    assert shown(axes["1_0"]) == (True, True)
    assert shown(axes["1_2"]) == (True, False)
    assert [axes[k].get_xlabel() for k in ("0_0", "1_0", "1_2")] == ["", "time", "time"]
    assert [axes[k].get_ylabel() for k in ("0_0", "0_1", "1_0")] == ["level", "", "level"]
    plt.close(fig)

    # the default leaves every panel's tick labels, and no axis is labelled
    fig = facet_grid(
        _DF, lines_panel, row="kind", col="country", sharex=True, sharey=True,
        panel_kwargs=_LINES,
    )  # fmt: skip
    assert shown(fig.axes_by_name["0_1"]) == (True, True)
    assert fig.axes_by_name["0_1"].get_xlabel() == ""
    plt.close(fig)


def test_outer_labels_follow_a_wrapped_last_row():
    fig = facet_grid(
        _DF, lines_panel, col="country", ncol=2, sharex=True, tick_labels="outer", xlabel="time",
        panel_kwargs=_LINES,
    )  # fmt: skip
    axes = fig.axes_by_name  # a b / c: column 1 ends on the first row
    assert [axes[k].get_xlabel() for k in ("0_0", "0_1", "1_0")] == ["", "time", "time"]
    plt.close(fig)


def test_panel_sizes_every_panel_in_inches_and_the_figure_from_them():
    fig = facet_grid(
        _DF, lines_panel, row="kind", col="country", panel=(2.0, 1.5), wspace=0.25, hspace=0.4,
        panel_kwargs=_LINES, margins_in={"left": 1.0, "right": 0.5, "top": 0.25, "bottom": 0.75},
        title="figure title", legend=_HANDLES,
    )  # fmt: skip
    # width: 1 + (3 panels + 2 gaps of 0.5) + 0.5; height: 0.75 + (2 panels + a 0.6 gap) + 0.45 + 0.5 + 0.25
    assert fig.get_size_inches().tolist() == pytest.approx([8.5, 5.55])
    axes = fig.axes_by_name
    assert _inches(fig, axes["0_0"])[2:] == pytest.approx([2.0, 1.5])
    assert _inches(fig, axes["1_2"]) == pytest.approx([1.0 + 5.0, 0.75, 2.0, 1.5])
    assert axes["title"].texts[0].get_text() == "figure title"
    assert [t.get_text() for t in axes["legend"].get_legend().get_texts()] == ["one", "two"]
    plt.close(fig)


def test_panel_titles_under_a_band_get_their_declared_room():
    kw = {"col": "country", "panel": (2.0, 1.5), "panel_kwargs": _LINES}
    untitled = facet_grid(_DF, lines_panel, legend=_HANDLES, **kw)
    titled = facet_grid(_DF, lines_panel, legend=_HANDLES, titles=True, **kw)
    wider = facet_grid(_DF, lines_panel, legend=_HANDLES, titles=True, panel_title_h=0.5, **kw)
    base = untitled.get_size_inches()[1]
    assert titled.get_size_inches()[1] == pytest.approx(base + 0.3)
    assert wider.get_size_inches()[1] == pytest.approx(base + 0.5)
    panel = _inches(titled, titled.axes_by_name["0_0"])
    band = _inches(titled, titled.axes_by_name["legend"])
    assert band[1] - (panel[1] + panel[3]) == pytest.approx(0.3)
    assert panel[2:] == pytest.approx([2.0, 1.5])
    # without a band above, the titles use the top margin and nothing is added
    bare = facet_grid(_DF, lines_panel, titles=True, **kw)
    assert bare.get_size_inches()[1] == pytest.approx(base - 0.45)
    plt.close("all")


def test_bands_inside_a_given_figsize_leave_the_figure_its_size():
    mappable = ScalarMappable(norm=Normalize(0, 1), cmap="viridis")
    fig = facet_grid(
        _DF, lines_panel, col="country", figsize=(9.0, 4.0), wspace=0.0, panel_kwargs=_LINES,
        colorbar=mappable, title="t", margins_in={"left": 1.0, "right": 0.5, "top": 0.25, "bottom": 0.75},
    )  # fmt: skip
    assert fig.get_size_inches().tolist() == pytest.approx([9.0, 4.0])
    # the panels fill what is left: (9 - 1 - 0.5 - 0.6) / 3 wide, 4 - 0.75 - 0.25 - 0.5 tall
    assert _inches(fig, fig.axes_by_name["0_0"])[2:] == pytest.approx([2.3, 2.5])
    assert "colorbar" in fig.axes_by_name
    plt.close(fig)


def test_facet_grid_refuses_conflicting_sizes_and_unknown_modes():
    kw = {"col": "country", "panel_kwargs": _LINES}
    with pytest.raises(ValueError, match="not both"):
        facet_grid(_DF, lines_panel, panel=(2, 2), figsize=(8, 4), **kw)
    with pytest.raises(ValueError, match="margins is in figure fractions"):
        facet_grid(_DF, lines_panel, panel=(2, 2), margins={"left": 0.1}, **kw)
    with pytest.raises(ValueError, match="sharey must be"):
        facet_grid(_DF, lines_panel, sharey="rows", **kw)
    with pytest.raises(ValueError, match="tick_labels must be"):
        facet_grid(_DF, lines_panel, tick_labels="inner", **kw)
    plt.close("all")


# --- pair_grid ------------------------------------------------------------------------------


def _wide():
    rng = np.random.default_rng(1)
    return pd.DataFrame(rng.normal(size=(60, 3)), columns=["a", "b", "c"]).assign(g=["u", "v"] * 30)


def test_pair_grid_draws_scatters_off_the_diagonal_and_histograms_on_it():
    fig = pair_grid(_wide(), columns=["a", "b", "c"], panel=(1.5, 1.2), title="pairs")
    axes = fig.axes_by_name
    for i in range(3):
        for j in range(3):
            ax = axes[f"{i}_{j}"]
            is_histogram = any(isinstance(p, StepPatch) for p in ax.patches)
            assert is_histogram == (i == j)
            assert bool(ax.collections) == (i != j)
            assert _inches(fig, ax)[2:] == pytest.approx([1.5, 1.2])
    # 3 panels and 2 gaps of 8%, plus the margins and the title band
    assert fig.get_size_inches().tolist() == pytest.approx(
        [1.5 * 3.16 + 1.05, 1.2 * 3.16 + 0.95 + 0.5]
    )
    assert axes["title"].texts[0].get_text() == "pairs"
    plt.close(fig)


def test_pair_grid_shares_x_down_a_column_and_y_along_a_rows_scatters():
    fig = pair_grid(_wide(), columns=["a", "b", "c"])
    axes = fig.axes_by_name
    assert axes["0_1"].get_xlim() == axes["1_1"].get_xlim() == axes["2_1"].get_xlim()
    assert axes["1_0"].get_ylim() == axes["1_2"].get_ylim()
    assert axes["0_1"].get_ylim() == axes["0_2"].get_ylim()
    assert axes["1_1"].get_ylim() != axes["1_0"].get_ylim()  # the histogram's counts are its own
    plt.close(fig)


def test_pair_grid_labels_the_outer_panels_only():
    fig = pair_grid(_wide(), columns=["a", "b", "c"], labels={"b": "Bee"})
    axes = fig.axes_by_name
    assert [axes[f"2_{j}"].get_xlabel() for j in range(3)] == ["a", "Bee", "c"]
    assert [axes[f"{i}_0"].get_ylabel() for i in range(3)] == ["a", "Bee", "c"]
    assert axes["1_1"].get_xlabel() == axes["1_1"].get_ylabel() == ""
    assert axes["0_1"].get_xlabel() == ""
    fig.canvas.draw()
    assert not any(t.get_visible() and t.get_text() for t in axes["0_1"].get_xticklabels())
    assert any(t.get_visible() and t.get_text() for t in axes["2_1"].get_xticklabels())
    assert any(t.get_visible() and t.get_text() for t in axes["1_0"].get_yticklabels())
    assert not any(t.get_visible() and t.get_text() for t in axes["1_2"].get_yticklabels())
    assert list(axes["1_1"].get_yticks()) == []  # a histogram has no y ticks
    plt.close(fig)


def test_pair_grid_passes_its_painter_options():
    fig = pair_grid(
        _wide(),
        columns=["a", "b"],
        scatter_kwargs={"hue": "g", "colors": {"u": "red", "v": "blue"}, "s_default": 9},
        bins_kwargs={"bins": 5},
        histogram_kwargs={"color": "0.5"},
    )
    axes = fig.axes_by_name
    assert len(axes["1_0"].collections) == 2  # one per group
    assert axes["1_0"].collections[0].get_sizes().tolist() == [9]
    (shape,) = [p for p in axes["0_0"].patches if isinstance(p, StepPatch)]
    assert len(shape.get_data()[0]) == 5
    plt.close(fig)


# --- axis scales: declared on the cell, set before the painter runs -----------------


def _scale_recorder(seen):
    def painter(ax, _data, key=None):
        seen[key] = (ax.get_xscale(), ax.get_yscale())
        return ax

    return painter


def test_a_cell_sets_its_scales_before_its_painter_runs():
    seen: dict = {}
    spec = grid(
        (1, 2),
        [
            cell((0, 0), paint(_scale_recorder(seen), None, key="a"), name="a", xscale="log"),
            cell((0, 1), paint(_scale_recorder(seen), None, key="b"), name="b"),
        ],
    )
    fig = panel_grid(spec, figsize=(6, 3))
    assert seen == {"a": ("log", "linear"), "b": ("linear", "linear")}
    assert fig.axes_by_name["a"].get_xscale() == "log"
    plt.close(fig)


def test_a_scale_takes_the_arguments_of_set_xscale_as_a_dict():
    spec = grid(
        (1, 1),
        [
            cell(
                (0, 0),
                paint(_scale_recorder({}), None),
                name="a",
                yscale={"value": "log", "base": 2},
            )
        ],
    )
    fig = panel_grid(spec, figsize=(3, 3))
    assert fig.axes_by_name["a"].get_yscale() == "log"
    assert fig.axes_by_name["a"].yaxis.get_transform().base == 2
    plt.close(fig)


def test_cells_that_share_an_axis_take_the_scale_of_the_first():
    seen: dict = {}
    record = _scale_recorder(seen)
    spec = grid(
        (1, 3),
        [
            cell((0, 0), paint(record, None, key="a"), name="a", xscale="log"),
            cell((0, 1), paint(record, None, key="b"), name="b", sharex="a"),
            cell((0, 2), paint(record, None, key="c"), name="c", sharex="a", xscale="log"),
        ],
    )
    fig = panel_grid(spec, figsize=(9, 3))
    assert {key: scales[0] for key, scales in seen.items()} == {"a": "log", "b": "log", "c": "log"}
    plt.close(fig)


@pytest.mark.parametrize("first", [None, "log"])
def test_a_shared_axis_cannot_get_another_scale_from_a_later_cell(first):
    # with first=None the earlier cell is already painted on a linear axis
    record = _scale_recorder({})
    spec = grid(
        (1, 2),
        [
            cell((0, 0), paint(record, None, key="a"), name="a", yscale=first),
            cell((0, 1), paint(record, None, key="b"), name="b", sharey="a", yscale="symlog"),
        ],
    )
    fig = plt.figure(figsize=(6, 3))
    with pytest.raises(ValueError, match="declare the scale on the first cell"):
        panel_grid(spec, figsize=(6, 3), fig=fig)
    plt.close(fig)


@pytest.mark.parametrize("share", [False, True])
def test_facet_grid_sets_every_panels_scale_before_painting(share):
    seen: list = []

    def painter(ax, df):
        seen.append((ax.get_xscale(), ax.get_yscale()))
        return ax

    fig = facet_grid(_DF, painter, col="country", sharex=share, sharey=share, yscale="log")
    assert seen == [("linear", "log")] * 3
    plt.close(fig)
    fig = facet_grid(_DF, painter, col="country")
    assert seen[3:] == [("linear", "linear")] * 3
    plt.close(fig)


def test_facet_grid_takes_each_panels_scale_from_a_function_of_the_panel():
    seen: dict = {}

    def painter(ax, df):
        seen[df["country"].iloc[0]] = (ax.get_xscale(), ax.get_yscale())
        return ax

    fig = facet_grid(
        _DF,
        painter,
        col="country",
        xscale=lambda info: "log" if info["country"] == "a" else None,
        yscale=lambda info: {"value": "log", "base": 2} if info["country"] == "c" else None,
    )
    assert seen == {"b": ("linear", "linear"), "a": ("log", "linear"), "c": ("linear", "log")}
    plt.close(fig)


def test_facet_grid_refuses_another_scale_on_a_panel_that_shares_the_axis():
    def painter(ax, df):
        return ax

    with pytest.raises(ValueError, match="declare the scale on the first cell"):
        facet_grid(
            _DF,
            painter,
            col="country",
            sharex=True,
            xscale=lambda info: "log" if info["country"] == "a" else None,
        )
    plt.close("all")
