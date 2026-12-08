"""Unit tests for areas_panel."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize, to_rgba

from idd_figures.lib.painters.areas import areas_panel

_DF = pd.DataFrame(
    {
        "year": [2000, 2001, 2002] * 3,
        "part": ["a"] * 3 + ["b"] * 3 + ["c"] * 3,
        "share": [1.0, 2.0, 3.0, 2.0, 2.0, 2.0, 0.5, 0.0, 1.5],
        "level": [0.1, 0.1, 0.1, 0.5, 0.5, 0.5, 0.9, 0.9, 0.9],
        "moving": [0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
    }
)
_KW = {"x": "year", "value": "share", "hue": "part"}


def _band(collection):
    """A band's (x, bottom, top) rows, read from its polygon."""
    points = collection.get_paths()[0].vertices
    xs = sorted(set(points[:, 0]))
    return [(x, points[points[:, 0] == x, 1].min(), points[points[:, 0] == x, 1].max()) for x in xs]


def test_bands_stack_from_zero_in_the_rows_order_and_return_the_axes():
    fig, ax = plt.subplots()
    assert areas_panel(ax, _DF, **_KW) is ax
    a, b, c = ax.collections
    assert _band(a) == [(2000.0, 0.0, 1.0), (2001.0, 0.0, 2.0), (2002.0, 0.0, 3.0)]
    assert _band(b) == [(2000.0, 1.0, 3.0), (2001.0, 2.0, 4.0), (2002.0, 3.0, 5.0)]
    assert _band(c)[0] == (2000.0, 3.0, 3.5)
    assert _band(c)[2] == (2002.0, 5.0, 6.5)
    assert ax.get_legend_handles_labels()[1] == ["a", "b", "c"]
    assert ax.get_xlim() != (2000.0, 2002.0)  # the x margin is not the painter's
    ax.margins(x=0)
    assert ax.get_xlim() == (2000.0, 2002.0)  # the caller makes the bands reach the sides
    assert ax.get_ylim()[0] == 0.0  # the stack stands on zero
    plt.close(fig)


def test_hue_order_sets_the_stack_and_leaves_out_what_is_not_listed():
    fig, ax = plt.subplots()
    areas_panel(ax, _DF, hue_order=["b", "a"], **_KW)
    b, a = ax.collections
    assert _band(b)[0] == (2000.0, 0.0, 2.0)
    assert _band(a)[0] == (2000.0, 2.0, 3.0)
    plt.close(fig)


def test_colors_labels_and_alpha_are_per_series():
    fig, ax = plt.subplots()
    areas_panel(
        ax,
        _DF,
        colors={"a": "red", "b": "blue", "c": "green"},
        labels={"a": "first", "c": "_nolegend_"},
        alpha={"a": 0.5},
        zorder=3,
        xlabel="year",
        ylabel="share",
        **_KW,
    )
    a, b, _ = ax.collections
    assert tuple(a.get_facecolor()[0]) == to_rgba("red", 0.5)
    assert tuple(b.get_facecolor()[0]) == to_rgba("blue")
    assert a.get_zorder() == 3
    assert ax.get_legend_handles_labels()[1] == ["first", "b"]
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("year", "share")
    plt.close(fig)


def test_color_col_by_series_draws_one_polygon_per_band_on_the_given_norm():
    norm = Normalize(0, 1)
    fig, ax = plt.subplots()
    areas_panel(ax, _DF, color_col="level", cmap="viridis", norm=norm, **_KW)
    (bands,) = ax.collections
    assert isinstance(bands, PolyCollection)
    assert len(bands.get_paths()) == 3
    assert bands.get_array().tolist() == [0.1, 0.5, 0.9]
    assert bands.norm is norm
    assert not ax.get_legend_handles_labels()[1]
    assert ax.get_ylim()[0] == 0.0
    assert ax.get_ylim()[1] >= 6.5
    plt.close(fig)


def test_color_col_by_segment_colours_each_stretch_by_the_value_at_its_start():
    fig, ax = plt.subplots()
    areas_panel(ax, _DF, color_col="moving", color_by="segment", norm=Normalize(0, 1), **_KW)
    (bands,) = ax.collections
    assert len(bands.get_paths()) == 6  # two stretches for each of three bands
    assert bands.get_array().tolist() == pytest.approx([0.0, 0.2, 0.5, 0.6, 0.8, 0.9])
    first = bands.get_paths()[0].vertices[:4]
    assert first.tolist() == [[2000.0, 0.0], [2001.0, 0.0], [2001.0, 2.0], [2000.0, 1.0]]
    assert bands.get_linewidths().tolist() == [0.3]  # the seam-closing hairline
    plt.close(fig)

    fig, ax = plt.subplots()
    areas_panel(ax, _DF, color_col="moving", color_by="segment", linewidth=0, **_KW)
    assert ax.collections[0].get_linewidths().tolist() == [0.0]
    plt.close(fig)


def test_color_col_by_series_needs_one_value_per_series():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="takes 3 values within the series 'a'"):
        areas_panel(ax, _DF, color_col="moving", **_KW)
    plt.close(fig)


def test_color_col_refuses_what_it_cannot_honour():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="colors and labels cannot be combined"):
        areas_panel(ax, _DF, color_col="level", colors={"a": "red"}, **_KW)
    with pytest.raises(TypeError, match="alpha is one value"):
        areas_panel(ax, _DF, color_col="level", alpha={"a": 0.5}, **_KW)
    with pytest.raises(ValueError, match="color_by must be one of"):
        areas_panel(ax, _DF, color_col="level", color_by="unit", **_KW)
    dated = _DF.assign(year=pd.to_datetime(_DF["year"].astype(str)))
    with pytest.raises(TypeError, match="x must be numeric"):
        areas_panel(ax, dated, color_col="level", **_KW)
    plt.close(fig)


def test_dates_on_x_stack_without_color_col():
    dated = _DF.assign(year=pd.to_datetime(_DF["year"].astype(str)))
    fig, ax = plt.subplots()
    areas_panel(ax, dated, **_KW)
    assert len(ax.collections) == 3
    plt.close(fig)


def test_a_hole_or_a_repeat_in_the_stack_raises():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match=r"series 'a' has 0 rows at year=.*2001"):
        areas_panel(ax, _DF.drop(index=1), **_KW)
    with pytest.raises(ValueError, match="series 'b' has 2 rows"):
        areas_panel(ax, pd.concat([_DF, _DF.iloc[[4]]]), **_KW)
    plt.close(fig)


def test_a_negative_or_missing_height_raises():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="missing or negative"):
        areas_panel(ax, _DF.assign(share=_DF["share"] - 1.0), **_KW)
    with pytest.raises(ValueError, match="missing or negative"):
        areas_panel(ax, _DF.assign(share=_DF["share"].where(_DF.index != 3)), **_KW)
    assert not np.isnan(_DF["share"]).any()
    plt.close(fig)


def test_without_hue_order_the_stack_follows_the_first_appearance_in_the_rows():
    fig, ax = plt.subplots()
    areas_panel(ax, _DF.iloc[::-1], **_KW)  # c first, then b, then a
    bottom, _, top = ax.collections
    assert ax.get_legend_handles_labels()[1] == ["c", "b", "a"]
    assert _band(bottom)[0] == (2000.0, 0.0, 0.5)  # c stands on zero
    assert _band(top)[0] == (2000.0, 2.5, 3.5)  # a is on top
    plt.close(fig)
