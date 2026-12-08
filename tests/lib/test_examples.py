"""Integration smoke tests: every exemplar builds a Figure with axes."""

import matplotlib.pyplot as plt
import numpy as np
import pytest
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
