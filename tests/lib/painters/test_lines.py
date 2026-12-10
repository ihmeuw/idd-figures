"""Unit tests for lines_panel's options (the base behaviour is covered in test_painters)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize

from idd_figures.lib.helpers.order import sort_within
from idd_figures.lib.painters.lines import lines_panel, plot_lines

_ROWS = pd.DataFrame(
    {
        "x": [3.0, 1.0, 2.0, 1.0, 2.0, 3.0],
        "value": [30.0, 10.0, 20.0, 5.0, 6.0, 7.0],
        "lo": [29.0, 9.0, 19.0, 4.0, 5.0, 6.0],
        "hi": [31.0, 11.0, 21.0, 6.0, 7.0, 8.0],
        "series": ["a", "a", "a", "b", "b", "b"],
        "level": [0.2, 0.2, 0.2, 0.9, 0.9, 0.9],
        "moving": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    }
)
# the painter joins the rows as they run: the caller puts each series in the order of x
_DF = sort_within(_ROWS, "x", within="series")


def test_defaults_are_unchanged_by_the_new_options():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, lo="lo", hi="hi", hue="series")
    line = ax.lines[0]
    assert line.get_xdata().tolist() == [1.0, 2.0, 3.0]  # the rows' order (sorted above)
    assert line.get_drawstyle() == "default"
    assert line.get_zorder() == 2
    assert ax.collections[0].get_zorder() == 1  # the band, under the line
    assert ax.margins() == (0.05, 0.05)  # matplotlib's: the painter sets none
    plt.close(fig)


def test_the_painter_joins_the_rows_in_the_order_given_and_does_not_sort():
    fig, ax = plt.subplots()
    lines_panel(ax, _ROWS[_ROWS["series"] == "a"])
    assert ax.lines[0].get_xdata().tolist() == [3.0, 1.0, 2.0]
    removed = {"sort": True}  # ordering rows is the caller's (sort_within)
    with pytest.raises(TypeError, match="sort"):
        lines_panel(ax, _ROWS, **removed)
    plt.close(fig)


def test_plot_lines_sorts_each_series_by_x_and_keeps_the_series_order():
    ax = plot_lines(_ROWS.iloc[::-1], hue="series")  # reversed: b appears first
    assert [line.get_label() for line in ax.lines] == ["b", "a"]
    assert all(line.get_xdata().tolist() == [1.0, 2.0, 3.0] for line in ax.lines)
    plt.close(ax.figure)
    ax = plot_lines(_ROWS[_ROWS["series"] == "a"], sort=False)
    assert ax.lines[0].get_xdata().tolist() == [3.0, 1.0, 2.0]
    plt.close(ax.figure)


def test_drawstyle_steps_the_line_and_its_band():
    fig, (stepped, plain) = plt.subplots(1, 2)
    one = _DF[_DF["series"] == "a"]
    lines_panel(stepped, one, lo="lo", hi="hi", drawstyle="steps-post")
    lines_panel(plain, one, lo="lo", hi="hi")
    assert stepped.lines[0].get_drawstyle() == "steps-post"
    # a stepped band has more vertices than a straight one over the same points
    count = [len(ax.collections[0].get_paths()[0].vertices) for ax in (stepped, plain)]
    assert count[0] > count[1]
    plt.close(fig)


def test_a_band_takes_its_lines_level_and_every_band_is_drawn_before_the_first_line():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, lo="lo", hi="hi", hue="series", zorder={"a": 5, "b": 3})
    assert [line.get_zorder() for line in ax.lines] == [5, 3]
    assert [band.get_zorder() for band in ax.collections] == [5, 3]  # no level is computed
    drawn = ax.get_children()
    last_band = max(drawn.index(band) for band in ax.collections)
    assert last_band < min(drawn.index(line) for line in ax.lines)  # so a band is under its line
    plt.close(fig)


def test_band_zorder_gives_a_band_a_level_of_its_own():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, lo="lo", hi="hi", hue="series", zorder=5, band_zorder={"a": 0.5})
    assert [line.get_zorder() for line in ax.lines] == [5, 5]
    assert [band.get_zorder() for band in ax.collections] == [0.5, 5]  # b keeps its line's
    plt.close(fig)
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, lo="lo", hi="hi", hue="series", band_zorder=4)
    assert [line.get_zorder() for line in ax.lines] == [2, 2]  # matplotlib's level for a line
    assert [band.get_zorder() for band in ax.collections] == [4, 4]
    plt.close(fig)


def test_without_a_zorder_the_bands_and_lines_sit_at_matplotlibs_levels():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, lo="lo", hi="hi", hue="series")
    assert [band.get_zorder() for band in ax.collections] == [1, 1]
    assert [line.get_zorder() for line in ax.lines] == [2, 2]
    plt.close(fig)


def test_the_painter_leaves_the_x_margin_alone():
    fig, ax = plt.subplots()
    ax.margins(x=0.2)
    lines_panel(ax, _DF, hue="series")
    assert ax.margins()[0] == 0.2
    plt.close(fig)


@pytest.mark.parametrize("gone", [{"x_margin": 0.0}, {"value_scale": (0.1, "")}, {"anchor": 2.0}])
def test_the_margin_the_unit_multiplier_and_the_anchor_line_are_not_options(gone):
    # the caller's: ax.margins, the columns times numbers.shared_scale, reference_lines
    fig, ax = plt.subplots()
    with pytest.raises(TypeError, match=next(iter(gone))):
        lines_panel(ax, _DF, hue="series", **gone)
    plt.close(fig)


def test_color_col_by_series_is_one_collection_coloured_by_value():
    norm = Normalize(0, 1)
    fig, ax = plt.subplots()
    out = lines_panel(ax, _DF, hue="series", color_col="level", cmap="viridis", norm=norm, lw=2.0)
    assert out is ax
    assert not ax.lines
    (collection,) = ax.collections
    assert isinstance(collection, LineCollection)
    assert collection.get_array().tolist() == [0.2, 0.9]
    assert collection.norm is norm
    segments = collection.get_segments()
    assert len(segments) == 2
    assert np.asarray(segments[0])[:, 0].tolist() == [1.0, 2.0, 3.0]
    assert collection.get_linewidth().tolist() == [2.0, 2.0]
    assert collection.get_zorder() == 2  # where a plotted line sits
    # the data limits follow the collection
    assert ax.dataLim.x0 == 1.0
    assert ax.dataLim.y1 == 30.0
    plt.close(fig)


def test_color_col_by_segment_colours_each_stretch_by_its_start():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, hue="series", color_col="moving", color_by="segment")
    (collection,) = ax.collections
    assert len(collection.get_segments()) == 4  # two stretches per three-point series
    # series a sorted by x has moving = 0.2, 0.3, 0.1; b has 0.4, 0.5, 0.6
    assert collection.get_array().tolist() == [0.2, 0.3, 0.4, 0.5]
    plt.close(fig)


def test_color_col_by_series_refuses_a_column_that_varies_within_a_series():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="one value per series"):
        lines_panel(ax, _DF, hue="series", color_col="moving")
    plt.close(fig)


def test_the_values_are_drawn_as_given_with_and_without_color_col():
    fig, (plain, coloured) = plt.subplots(1, 2)
    lines_panel(plain, _DF, hue="series")
    lines_panel(coloured, _DF, hue="series", color_col="level")
    assert plain.lines[0].get_ydata().tolist() == [10.0, 20.0, 30.0]
    assert len(plain.lines) == 2  # the two series, and no line of the painter's own
    assert (plain.get_xlabel(), plain.get_ylabel()) == ("", "")  # the painter labels no axis
    removed = {"ylabel": "count"}
    with pytest.raises(TypeError, match="ylabel"):
        lines_panel(plain, _DF, hue="series", **removed)
    assert coloured.dataLim.y1 == pytest.approx(30.0)
    plt.close(fig)


@pytest.mark.parametrize(
    "conflict",
    [
        {"lo": "lo", "hi": "hi"},
        {"colors": {"a": "red"}},
        {"labels": {"a": "A"}},
        {"marker": "o"},
        {"drawstyle": "steps-post"},
    ],
)
def test_color_col_refuses_options_that_need_a_line_of_their_own(conflict):
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="cannot be combined"):
        lines_panel(ax, _DF, hue="series", color_col="level", **conflict)
    plt.close(fig)


def test_color_col_refuses_per_series_alpha_and_an_unknown_color_by():
    fig, ax = plt.subplots()
    with pytest.raises(TypeError, match="alpha is one value"):
        lines_panel(ax, _DF, hue="series", color_col="level", alpha={"a": 0.5})
    with pytest.raises(ValueError, match="color_by must be"):
        lines_panel(ax, _DF, hue="series", color_col="level", color_by="point")
    plt.close(fig)


def test_without_hue_order_the_lines_follow_the_first_appearance_in_the_rows():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF.iloc[::-1], x="x", value="value", hue="series")  # b first
    assert [line.get_label() for line in ax.lines] == ["b", "a"]
    plt.close(fig)
    fig, ax = plt.subplots()
    lines_panel(ax, _DF.iloc[::-1], x="x", value="value", hue="series", hue_order=["a", "b"])
    assert [line.get_label() for line in ax.lines] == ["a", "b"]
    plt.close(fig)
