"""Integration smoke tests: every exemplar builds a Figure with axes."""

import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

from idd_figures.lib import examples as ex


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
