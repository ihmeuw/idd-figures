"""Unit tests for the standalone composition layout (needs the optional mpltern dependency)."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

pytest.importorskip("mpltern")

from idd_figures.lib.layouts.composition import plot_composition

_DF = pd.DataFrame({"top": [0.2, 0.6], "left": [0.3, -0.2], "right": [0.5, 0.6], "v": [0.0, 1.0]})
_KW = {"components": ["top", "left", "right"], "color_col": "v"}


def test_plot_composition_keeps_the_unit_triangle_by_default():
    fig = plot_composition(_DF, **_KW)
    tax = fig.axes[0]
    assert tax.get_tlim() == pytest.approx((0.0, 1.0))
    assert len(fig.axes) == 2  # the ternary axes and the colour bar's
    plt.close(fig)


def test_ternary_lim_widens_the_view():
    fig = plot_composition(_DF, ternary_lim=(-0.4, 1.4, -0.4, 1.4, -0.4, 1.4), **_KW)
    tax = fig.axes[0]
    assert tax.get_tlim() == pytest.approx((-0.4, 1.4))
    assert tax.get_llim() == pytest.approx((-0.4, 1.4))
    assert tax.get_rlim() == pytest.approx((-0.4, 1.4))
    plt.close(fig)
