"""Integration smoke tests: every exemplar builds a Figure with axes."""

import warnings

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure

from idd_figures.lib import example_data as ed
from idd_figures.lib import examples as ex
from idd_figures.lib.frames import panel_slice
from idd_figures.lib.numbers import shared_scale


@pytest.mark.parametrize(
    "fn",
    [
        ex.exemplar_lines,
        ex.exemplar_forecast_superregion_facet,
        ex.exemplar_forecast_all_plus_each,
        ex.exemplar_scatter,
        ex.exemplar_left_behind,
        ex.exemplar_trajectory,
        ex.exemplar_range_bars_two_panel,
        ex.exemplar_ranked_strip,
        ex.exemplar_nested_grid,
    ],
)
def test_exemplar_returns_figure(fn):
    fig = fn()
    assert isinstance(fig, Figure)
    assert len(fig.axes) >= 1
    plt.close(fig)


def test_in_units_multiplies_the_forecast_columns_and_nothing_else():
    data = ed.make_forecast_panel_df().head(6)
    assert ex._in_units(data, None) is data
    scaled = ex._in_units(data, (0.5, " (halved)"))
    for name in ("mid", "lo", "hi"):
        np.testing.assert_array_equal(scaled[name], data[name] * 0.5)  # NaN where NaN
    assert scaled["year_id"].equals(data["year_id"])
    assert data["mid"].equals(ed.make_forecast_panel_df().head(6)["mid"])  # not changed in place


def test_the_forecast_exemplar_scales_anchors_and_sets_the_margin_as_a_caller():
    # lines_panel draws the values given and sets no margin: the exemplar does the rest
    fig = ex.exemplar_forecast_all_plus_each()
    panels = [ax for ax in fig.axes if ax.lines]
    assert len(panels) == 4
    for ax in panels:
        assert ax.margins()[0] == ex.FORECAST_X_MARGIN
        anchor = ax.lines[-1]  # the second layer, over the series
        assert tuple(anchor.get_xdata()) == (2023, 2023)
        assert anchor.get_linestyle() == ":"
    raw = panel_slice(
        ed.make_forecast_panel_df(), {"group": "Global", "measure": "mort", "metric": "count"}
    )
    multiplier, _ = shared_scale(raw[["mid", "hi"]])
    drawn = max(float(np.nanmax(line.get_ydata())) for line in panels[0].lines[:-1])
    assert drawn == pytest.approx(float(raw["mid"].max()) * multiplier)
    plt.close(fig)


def test_the_range_bars_exemplar_does_the_relative_panel_as_a_caller():
    # the painter divides nothing and sets no scale, limit or tick style: the exemplar does
    fig = ex.exemplar_range_bars_two_panel()
    absolute, below = fig.axes_by_name["abs"], fig.axes_by_name["rel"]
    assert absolute.get_yscale() == "linear"
    assert absolute.get_ylim()[0] == 0
    assert below.get_yscale() == "log"
    assert below.yaxis.get_transform().base == 2
    assert below.get_ylim() == (0.25, 4)
    assert below.get_ylabel() == "relative to group mean"
    assert absolute.get_xlim() == below.get_xlim() == (-0.7, 11.7)  # 12 groups
    # every mean tick of the lower panel is at 1, where the reference line is
    means = [seg[0][1] for c in below.collections for seg in getattr(c, "get_segments", list)()]
    assert len(means) == 24
    assert means == pytest.approx([1.0] * 24)
    reference = below.lines[-1]
    assert tuple(reference.get_ydata()) == (1, 1)
    assert reference.get_linestyle() == "--"
    label = below.get_xticklabels()[0]
    assert (label.get_rotation(), label.get_fontsize()) == (90, 8)
    plt.close(fig)


def test_exemplar_composition_optional():
    pytest.importorskip("mpltern")
    fig = ex.exemplar_composition()
    assert fig is not None
    plt.close(fig)


def test_make_strip_df_gives_units_with_three_parts_a_score_and_one_row_over_them():
    units, overall = ed.make_strip_df(n_units=9)
    parts = ["part_a", "part_b", "part_c"]
    assert list(units.columns) == ["unit", *parts, "score"]
    assert len(units) == 9
    assert units["unit"].is_unique
    np.testing.assert_allclose(units["score"], units[parts].mean(axis=1))
    assert units[parts].to_numpy().min() > 0
    assert units[parts].to_numpy().max() < 1
    assert list(overall.columns) == list(units.columns)
    assert len(overall) == 1
    np.testing.assert_allclose(overall[[*parts, "score"]].iloc[0], units[[*parts, "score"]].mean())
    assert units.equals(ed.make_strip_df(n_units=9)[0])  # seeded


def test_the_ranked_strip_exemplar_ranks_the_units_and_sets_one_row_apart():
    units, overall = ed.make_strip_df()
    parts = ["part_a", "part_b", "part_c"]
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an unfilled marker given an edge colour warns
        fig = ex.exemplar_ranked_strip()
        fig.canvas.draw()
    ax = fig.axes_by_name["strip"]
    ranked = units.sort_values("score", kind="stable")
    # the names: the units from the lowest score up, then the row set apart
    assert [t.get_text() for t in ax.get_yticklabels()] == [*ranked["unit"], "all units"]
    assert list(ax.get_yticks()) == [*range(len(units)), len(units) + 0.5]
    # one segment per row, over the span of its parts, at its position
    spans, *dots, ticks = ax.collections
    segments = np.array(spans.get_segments())
    np.testing.assert_allclose(segments[:-1, 0, 0], ranked[parts].min(axis=1))
    np.testing.assert_allclose(segments[:-1, 1, 0], ranked[parts].max(axis=1))
    np.testing.assert_array_equal(segments[:-1, 0, 1], np.arange(len(units)))
    np.testing.assert_allclose(
        segments[-1], [[overall[parts].min(axis=1)[0], 30.5], [overall[parts].max(axis=1)[0], 30.5]]
    )
    # a set of dots per part, then the score's ticks over them
    assert len(dots) == len(parts)
    for part, drawn in zip(parts, dots, strict=True):
        np.testing.assert_allclose(drawn.get_offsets()[:-1, 0], ranked[part])
    np.testing.assert_allclose(ticks.get_offsets()[:-1, 0], ranked["score"])
    assert ticks.get_zorder() > max(drawn.get_zorder() for drawn in dots)
    legend = fig.axes_by_name["legend"].get_legend()
    assert [t.get_text() for t in legend.get_texts()] == ["Part A", "Part B", "Part C", "Score"]
    # each entry is made from the look its painter call was given: the mark as it is drawn
    for entry, drawn in zip(legend.legend_handles, [*dots, ticks], strict=True):
        assert entry.get_markersize() ** 2 == pytest.approx(drawn.get_sizes()[0])
        assert entry.get_markeredgewidth() == pytest.approx(drawn.get_linewidths()[0])
        np.testing.assert_allclose(
            to_rgba(entry.get_markerfacecolor()), to_rgba(drawn.get_facecolors()[0])
        )
    plt.close(fig)


def test_the_forecast_legend_is_the_lines_look_with_wider_lines():
    handles, labels = ex._forecast_legend()
    assert labels == ex.SSP_ORDER  # the order the lines are drawn in
    assert [handle.get_color() for handle in handles] == [ex.SSP_COLORS[s] for s in ex.SSP_ORDER]
    assert {handle.get_linewidth() for handle in handles} == {2}  # the legend's version
    assert {handle.get_linestyle() for handle in handles} == {"-"}


def test_the_ranked_strip_exemplar_is_as_tall_as_its_rows():
    units, _ = ed.make_strip_df(n_units=8)
    short = ex.exemplar_ranked_strip(units, None)  # no row set apart
    tall = ex.exemplar_ranked_strip(*ed.make_strip_df(n_units=28), row_in=0.18)
    ax = short.axes_by_name["strip"]
    assert len(ax.get_yticklabels()) == 8
    assert ax.get_ylim() == (-0.8, 7.8)
    # the last position is 7 with 8 units, and 28.5 with 28 units and the row set apart
    grown = tall.get_size_inches()[1] - short.get_size_inches()[1]
    assert grown == pytest.approx(0.18 * 21.5)
    plt.close(short)
    plt.close(tall)
