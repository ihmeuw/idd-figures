"""Unit tests for lines_panel's options (the base behaviour is covered in test_painters)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize

from idd_figures.lib.painters.lines import lines_panel

_DF = pd.DataFrame(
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


def test_defaults_are_unchanged_by_the_new_options():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, lo="lo", hi="hi", hue="series")
    line = ax.lines[0]
    assert line.get_xdata().tolist() == [1.0, 2.0, 3.0]  # sorted by x
    assert line.get_drawstyle() == "default"
    assert line.get_zorder() == 2
    assert ax.collections[0].get_zorder() == 1  # the band, under the line
    assert ax.margins() == (0.01, 0.05)
    plt.close(fig)


def test_sort_false_keeps_the_rows_order():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF[_DF["series"] == "a"], sort=False)
    assert ax.lines[0].get_xdata().tolist() == [3.0, 1.0, 2.0]
    plt.close(fig)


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


def test_zorder_per_series_puts_each_band_one_level_under_its_line():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, lo="lo", hi="hi", hue="series", zorder={"a": 5, "b": 3})
    assert [line.get_zorder() for line in ax.lines] == [5, 3]
    assert [band.get_zorder() for band in ax.collections] == [4, 2]
    plt.close(fig)


def test_x_margin_none_leaves_the_axes_margin_alone():
    fig, ax = plt.subplots()
    ax.margins(x=0.2)
    lines_panel(ax, _DF, hue="series", x_margin=None)
    assert ax.margins()[0] == 0.2
    lines_panel(ax, _DF, hue="series", x_margin=0.0)
    assert ax.margins()[0] == 0.0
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


def test_color_col_applies_the_value_scale():
    fig, ax = plt.subplots()
    lines_panel(ax, _DF, hue="series", color_col="level", value_scale=(0.1, ""))
    assert ax.dataLim.y1 == pytest.approx(3.0)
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
