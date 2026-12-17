"""Unit tests for the legend helpers: the bin legend's swatches, and the entries made
from the arguments a painter is called with."""

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from idd_figures.lib.helpers.legend import _MARKS, bin_swatches, join_entries, legend_entries
from idd_figures.lib.painters.annotations import interval_bars, reference_lines, shaded_region
from idd_figures.lib.painters.areas import areas_panel
from idd_figures.lib.painters.bars import bars_panel, range_bars_panel
from idd_figures.lib.painters.histogram import histogram_panel
from idd_figures.lib.painters.lines import lines_panel
from idd_figures.lib.painters.pies import pies_panel
from idd_figures.lib.painters.polygons import polygons_panel
from idd_figures.lib.painters.scatter import scatter_panel
from idd_figures.lib.painters.trajectory import trajectory_panel


def test_the_swatches_are_equal_rectangles_in_one_centred_row():
    rows = bin_swatches(["a", "b", "c", "d"], margin=0.05, spacing=0.01)
    assert list(rows.columns) == [
        "left", "bottom", "width", "height", "color", "label", "label_x", "label_y",
    ]  # fmt: skip
    width = (1 - 2 * 0.05 - 3 * 0.01) / 4
    assert np.allclose(rows["width"], width)
    assert np.allclose(np.diff(rows["left"]), width + 0.01)  # spacing between two swatches
    assert rows["left"].iloc[0] == pytest.approx(0.05)  # the margin at each side
    assert rows["left"].iloc[-1] + width == pytest.approx(0.95)
    centre = (rows["left"] + rows["width"] / 2).mean()
    assert centre == pytest.approx(0.5)
    assert list(rows["color"]) == ["a", "b", "c", "d"]


def test_the_band_and_the_labels_follow_their_fractions():
    rows = bin_swatches(["a", "b"], ["low", "high"], bin_bottom=0.3, bin_top=0.9, label_gap=0.1)
    assert np.allclose(rows["bottom"], 0.3)
    assert np.allclose(rows["height"], 0.6)
    assert list(rows["label"]) == ["low", "high"]
    assert np.allclose(rows["label_x"], rows["left"] + rows["width"] / 2)  # centred under it
    assert np.allclose(rows["label_y"], 0.2)  # label_gap under the swatch


def test_without_labels_the_label_column_is_empty():
    rows = bin_swatches(["a", "b", "c"])
    assert rows["label"].isna().all()


def test_a_color_given_as_a_tuple_or_an_array_is_kept_whole():
    colors = [(1.0, 0.0, 0.0, 1.0), np.array([0.0, 1.0, 0.0, 1.0])]
    rows = bin_swatches(colors)
    assert rows["color"].iloc[0] == (1.0, 0.0, 0.0, 1.0)
    assert np.array_equal(rows["color"].iloc[1], [0.0, 1.0, 0.0, 1.0])


def test_one_label_per_color_or_it_raises():
    with pytest.raises(ValueError, match="3 colors and 2 labels"):
        bin_swatches(["a", "b", "c"], ["x", "y"])


def test_no_colors_is_a_frame_without_rows():
    rows = bin_swatches([])
    assert len(rows) == 0
    assert "left" in rows.columns


# ── legend_entries: a painter's look as legend entries ──────────────────────────────────

NO_EDGE = (0.0, 0.0, 0.0, 0.0)

PAINTERS = {
    painter.__name__: painter
    for painter in (
        scatter_panel,
        lines_panel,
        bars_panel,
        areas_panel,
        histogram_panel,
        polygons_panel,
        pies_panel,
        trajectory_panel,
        range_bars_panel,
        reference_lines,
        shaded_region,
        interval_bars,
    )
}

# for the painters whose colour has no default: a look that gives their marks one
ENOUGH = {
    "scatter_panel": {"color": "k"},
    "lines_panel": {"colors": "k"},
    "bars_panel": {"colors": "k"},
    "areas_panel": {"colors": {"a": "k"}},
    "pies_panel": {"colors": {"a": "k"}},
}


def _only(entries):
    (handle,), (label,) = entries
    return handle, label


def test_every_translation_reads_arguments_its_painter_takes():
    # a painter argument that is renamed or removed makes its translation fail here
    assert set(_MARKS) == set(PAINTERS)
    for name, marks in _MARKS.items():
        for mark in marks:
            handles, labels = legend_entries(
                PAINTERS[name], ENOUGH.get(name), mark=mark, label="entry"
            )
            assert len(handles) == 1, (name, mark)
            assert labels == ["entry"], (name, mark)


def test_a_dot_keeps_its_look_with_its_size_as_a_width():
    look = {
        "color": "tab:red",
        "s_default": 49,
        "marker": "s",
        "linewidths": 1.2,
        "edgecolors": "navy",
        "alpha": 0.6,
        "label": "Units",
    }
    handle, label = _only(legend_entries(scatter_panel, look))
    assert label == "Units"
    assert isinstance(handle, Line2D)
    assert handle.get_linestyle() == "None"  # a marker alone, no line through it
    assert handle.get_marker() == "s"
    assert handle.get_markersize() == pytest.approx(7.0)  # the square root of 49
    assert handle.get_markeredgewidth() == 1.2
    assert handle.get_markeredgecolor() == "navy"
    assert handle.get_color() == "tab:red"
    assert handle.get_alpha() == 0.6


def test_an_argument_the_look_leaves_out_has_the_painters_default():
    handle, _ = _only(legend_entries(scatter_panel, {"color": "C1", "label": "a"}))
    assert handle.get_markersize() ** 2 == pytest.approx(30)  # s_default
    assert handle.get_markeredgecolor() == "black"  # edgecolors
    assert handle.get_markeredgewidth() == 0.5  # linewidths
    assert handle.get_marker() == "o"


def test_a_dots_entry_matches_the_dots_the_painter_draws():
    look = {
        "color": "#2c7fb8",
        "s_default": 64,
        "linewidths": 0.8,
        "edgecolors": "black",
        "marker": "D",
        "label": "a",
    }
    fig, ax = plt.subplots()
    scatter_panel(ax, pd.DataFrame({"x": [0.0, 1.0], "y": [0.0, 1.0]}), x="x", y="y", **look)
    (drawn,) = ax.collections
    handle, _ = _only(legend_entries(scatter_panel, look))
    assert handle.get_markersize() ** 2 == pytest.approx(drawn.get_sizes()[0])
    assert handle.get_markeredgewidth() == pytest.approx(drawn.get_linewidths()[0])
    np.testing.assert_allclose(to_rgba(handle.get_markerfacecolor()), drawn.get_facecolors()[0])
    np.testing.assert_allclose(to_rgba(handle.get_markeredgecolor()), drawn.get_edgecolors()[0])
    plt.close(fig)


def test_an_unfilled_marker_without_an_edge_colour_is_drawn_in_its_own():
    look = {"marker": "|", "color": "black", "edgecolors": None, "linewidths": 1.5, "label": "t"}
    handle, _ = _only(legend_entries(scatter_panel, {**look, "s_default": 70}))
    assert handle.get_marker() == "|"
    assert handle.get_markeredgecolor() == "black"
    assert handle.get_markeredgewidth() == 1.5
    assert handle.get_markersize() ** 2 == pytest.approx(70)


def test_a_grouped_call_gives_one_entry_per_group_in_the_looks_order():
    colors = {"north": "C0", "south": "C1", "east": "C2"}
    handles, labels = legend_entries(scatter_panel, {"hue": "region", "colors": colors})
    assert labels == ["north", "south", "east"]  # the order of colors
    assert [handle.get_color() for handle in handles] == ["C0", "C1", "C2"]
    look = {"hue": "region", "colors": colors, "hue_order": ["east", "west"]}
    handles, labels = legend_entries(scatter_panel, {**look, "missing_color": "0.5"})
    assert labels == ["east", "west"]  # hue_order: each listed group, as the painter draws
    assert [handle.get_color() for handle in handles] == ["C2", "0.5"]
    with pytest.raises(ValueError, match="no colour for group 'west'"):
        legend_entries(scatter_panel, look)


def test_a_size_or_width_that_names_a_column_needs_the_legends_number():
    look = {"color": "k", "size": "pop_size", "linewidths": "swarm_linewidth", "label": "a"}
    with pytest.raises(ValueError, match="size='pop_size' names a column"):
        legend_entries(scatter_panel, look)
    with pytest.raises(ValueError, match="linewidths='swarm_linewidth' names a column"):
        legend_entries(scatter_panel, look, {"size": 36})
    handle, _ = _only(legend_entries(scatter_panel, look, {"size": 36, "linewidths": 0.4}))
    assert handle.get_markersize() == pytest.approx(6.0)
    assert handle.get_markeredgewidth() == 0.4


def test_the_legend_version_is_the_plot_version_where_it_is_not_given():
    look = {"color": "C3", "s_default": 9, "marker": "^", "label": "a"}
    same, _ = _only(legend_entries(scatter_panel, look))
    larger, _ = _only(legend_entries(scatter_panel, look, {"s_default": 81}))
    assert same.get_markersize() == pytest.approx(3.0)
    assert larger.get_markersize() == pytest.approx(9.0)  # the legend's own size
    assert larger.get_marker() == "^"  # the rest is copied from the plot version
    assert larger.get_color() == "C3"
    assert look == {"color": "C3", "s_default": 9, "marker": "^", "label": "a"}  # not changed


def test_what_the_painter_does_not_take_raises_as_the_painter_would():
    with pytest.raises(TypeError, match="scatter_panel takes no argument 'edgecolor'"):
        legend_entries(scatter_panel, {"color": "k", "edgecolor": "w", "label": "a"})
    with pytest.raises(TypeError, match=r"'lw' \(in legend_look\)"):
        legend_entries(scatter_panel, {"color": "k", "label": "a"}, {"lw": 2})


def test_an_unknown_painter_or_mark_raises_with_what_is_known():
    def my_painter(ax, df, *, color="k"):
        return ax

    with pytest.raises(ValueError, match="no translation for my_painter"):
        legend_entries(my_painter, {"color": "k"})
    with pytest.raises(ValueError, match="no mark 'ribbon'; its marks are line, band"):
        legend_entries(lines_panel, {"colors": "k"}, mark="ribbon")


def test_an_entry_needs_a_name_and_a_colour():
    with pytest.raises(ValueError, match="has no name here; give label="):
        legend_entries(reference_lines, {"h": 0})
    with pytest.raises(ValueError, match="no colour for the dots"):
        legend_entries(scatter_panel, {"label": "a"})
    with pytest.raises(ValueError, match="this look has 2 groups"):
        legend_entries(scatter_panel, {"colors": {"a": "C0", "b": "C1"}}, label="both")


def test_a_mark_coloured_by_a_value_is_not_a_legend_entry():
    with pytest.raises(ValueError, match="colour bar"):
        legend_entries(scatter_panel, {"color_col": "value", "label": "a"})
    with pytest.raises(ValueError, match="colour bar"):
        legend_entries(lines_panel, {"color_col": "value"})
    with pytest.raises(ValueError, match="colour bar"):
        legend_entries(areas_panel, {"color_col": "value"})
    with pytest.raises(ValueError, match="colour bar"):
        legend_entries(polygons_panel, {"value": "rate", "label": "a"})


def test_lines_keep_their_width_style_and_marker_per_series():
    look = {
        "hue": "series",
        "hue_order": ["b", "a"],
        "colors": {"a": "C0", "b": "C1"},
        "lw": {"a": 1.0, "b": 3.0},
        "linestyle": {"b": "--"},
        "marker": "o",
        "markersize": 4,
        "labels": {"a": "Alpha"},
    }
    handles, labels = legend_entries(lines_panel, look)
    assert labels == ["b", "Alpha"]  # hue_order; a label where one is given, else the key
    first, second = handles
    assert (first.get_color(), first.get_linewidth(), first.get_linestyle()) == ("C1", 3.0, "--")
    assert (second.get_color(), second.get_linewidth(), second.get_linestyle()) == ("C0", 1.0, "-")
    assert (first.get_marker(), first.get_markersize()) == ("o", 4)


def test_a_lines_entry_matches_the_line_the_painter_draws():
    look = {"hue": "series", "colors": {"a": "#d95f0e"}, "lw": 2.5, "linestyle": ":", "alpha": 0.7}
    rows = pd.DataFrame({"x": [0, 1], "value": [1.0, 2.0], "series": ["a", "a"]})
    fig, ax = plt.subplots()
    lines_panel(ax, rows, **look)
    (drawn,) = ax.lines
    handle, label = _only(legend_entries(lines_panel, look))
    assert label == drawn.get_label() == "a"
    for read in ("get_color", "get_linewidth", "get_linestyle", "get_alpha"):
        assert getattr(handle, read)() == getattr(drawn, read)(), read
    plt.close(fig)


def test_one_line_without_hue_is_named_by_its_label():
    handle, label = _only(legend_entries(lines_panel, {"colors": "black", "labels": "Observed"}))
    assert label == "Observed"
    assert handle.get_linewidth() == 1.7  # the painter's default
    _, label = _only(legend_entries(lines_panel, {"colors": "black"}, label="Seen"))
    assert label == "Seen"
    with pytest.raises(ValueError, match="no colour for a line"):
        legend_entries(lines_panel, {"hue": "series", "hue_order": ["a"]})
    with pytest.raises(ValueError, match="does not say which groups are drawn"):
        legend_entries(lines_panel, {"hue": "series", "colors": "black"})


def test_one_label_for_every_series_is_kept_as_the_painter_keeps_it():
    look = {"hue": "series", "hue_order": ["a", "b"], "colors": "black", "labels": "runs"}
    _, labels = legend_entries(lines_panel, look)
    assert labels == ["runs", "runs"]
    _, labels = legend_entries(lines_panel, {**look, "labels": {}})
    assert labels == ["a", "b"]  # a dict without the key: the key


def test_a_lines_band_is_a_box_in_the_bands_colour_and_opacity():
    look = {"hue": "s", "colors": {"a": "C0", "b": "C1"}, "band_color": {"b": "0.5"}}
    handles, labels = legend_entries(lines_panel, {**look, "band_alpha": 0.3}, mark="band")
    assert labels == ["a", "b"]
    assert all(isinstance(handle, Patch) for handle in handles)
    assert handles[0].get_facecolor() == pytest.approx(to_rgba("C0", 0.3))  # the line's colour
    assert handles[1].get_facecolor() == pytest.approx(to_rgba("0.5", 0.3))
    assert handles[0].get_linewidth() == 0


def test_a_bar_is_a_box_with_the_bars_edge():
    look = {
        "hue": "series",
        "colors": {"a": "C0", "b": "C1"},
        "edgecolor": "black",
        "linewidth": 0.6,
        "alpha": 0.8,
        "labels": {"b": "Beta"},
    }
    handles, labels = legend_entries(bars_panel, look)
    assert labels == ["a", "Beta"]
    assert handles[0].get_facecolor() == pytest.approx(to_rgba("C0", 0.8))
    assert handles[0].get_edgecolor() == pytest.approx(to_rgba("black", 0.8))
    assert handles[0].get_linewidth() == 0.6
    plain, label = _only(legend_entries(bars_panel, {"colors": "C2"}, label="all"))
    assert label == "all"
    assert plain.get_edgecolor() == NO_EDGE  # the bars have no edge


def test_a_bars_entry_matches_the_bar_the_painter_draws():
    look = {"hue": "s", "colors": {"a": "C3"}, "edgecolor": "k", "linewidth": 0.5, "alpha": 0.9}
    rows = pd.DataFrame({"position": [0.0], "start": [0.0], "width": [0.8], "n": [2.0], "s": "a"})
    fig, ax = plt.subplots()
    bars_panel(ax, rows, value="n", **look)
    (drawn,) = ax.patches
    handle, _ = _only(legend_entries(bars_panel, look))
    assert handle.get_facecolor() == pytest.approx(drawn.get_facecolor())
    assert handle.get_edgecolor() == pytest.approx(drawn.get_edgecolor())
    assert handle.get_linewidth() == drawn.get_linewidth()
    plt.close(fig)


def test_an_area_is_a_box_edged_in_its_own_colour_when_it_has_a_width():
    look = {"hue": "s", "colors": {"a": "C0", "b": "C1"}, "alpha": {"a": 0.5}}
    handles, labels = legend_entries(areas_panel, look)
    assert labels == ["a", "b"]
    assert handles[0].get_facecolor() == pytest.approx(to_rgba("C0", 0.5))
    assert handles[1].get_facecolor() == pytest.approx(to_rgba("C1"))
    assert handles[1].get_edgecolor() == NO_EDGE
    edged, _ = legend_entries(areas_panel, {**look, "linewidth": 0.8})
    assert edged[1].get_edgecolor() == pytest.approx(to_rgba("C1"))
    assert edged[1].get_linewidth() == 0.8


def test_a_histogram_is_a_box_filled_outlined_or_both():
    look = {"color": "C0", "alpha": 0.4, "label": "sample"}
    filled, label = _only(legend_entries(histogram_panel, look))
    assert label == "sample"
    assert filled.get_facecolor() == pytest.approx(to_rgba("C0", 0.4))
    both, _ = _only(legend_entries(histogram_panel, {**look, "outline": "black"}))
    assert both.get_facecolor() == pytest.approx(to_rgba("C0", 0.4))
    assert both.get_edgecolor() == pytest.approx(to_rgba("black"))  # the outline is opaque
    assert both.get_linewidth() == 1.2  # outline_lw
    hollow, _ = _only(legend_entries(histogram_panel, {"color": "C1", "fill": False, "label": "s"}))
    assert hollow.get_facecolor() == NO_EDGE  # no fill
    assert hollow.get_edgecolor() == pytest.approx(to_rgba("C1"))


def test_a_polygon_edged_in_its_face_takes_its_own_colour():
    handle, label = _only(legend_entries(polygons_panel, {"color": "C4", "label": "zone"}))
    assert label == "zone"
    assert handle.get_facecolor() == pytest.approx(to_rgba("C4"))
    assert handle.get_edgecolor() == pytest.approx(to_rgba("C4"))  # edgecolor="face"
    assert handle.get_linewidth() == 0.0
    look = {"color": "C4", "edgecolor": "k", "linewidths": 1.0, "label": "zone"}
    edged, _ = _only(legend_entries(polygons_panel, look))
    assert edged.get_edgecolor() == pytest.approx(to_rgba("k"))
    assert edged.get_linewidth() == 1.0


def test_pie_wedges_are_boxes_with_the_wedges_edge_and_need_colours():
    handles, labels = legend_entries(pies_panel, {"hue": "part", "colors": {"a": "C0", "b": "C1"}})
    assert labels == ["a", "b"]
    assert handles[1].get_facecolor() == pytest.approx(to_rgba("C1"))
    assert handles[0].get_edgecolor() == pytest.approx(to_rgba("white"))
    assert handles[0].get_linewidth() == 0.5
    with pytest.raises(ValueError, match="pies_panel without colors"):
        legend_entries(pies_panel, {"hue": "part"})


def test_a_trajectory_gives_an_entry_to_each_labelled_path():
    look = {
        "group": "unit",
        "colors": {"a": "C0", "b": "C1", "c": "C2"},
        "labels": {"a": "Alpha", "c": "Gamma"},
        "lw": 2.0,
        "alpha": 0.9,
    }
    handles, labels = legend_entries(trajectory_panel, look)
    assert labels == ["Alpha", "Gamma"]  # a group without a label has no entry
    drawn = [(handle.get_color(), handle.get_linewidth(), handle.get_alpha()) for handle in handles]
    assert drawn == [("C0", 2.0, 0.9), ("C2", 2.0, 0.9)]
    _, labels = legend_entries(trajectory_panel, {**look, "group_order": ["c", "b", "a"]})
    assert labels == ["Gamma", "Alpha"]
    with pytest.raises(ValueError, match="no path has a label"):
        legend_entries(trajectory_panel, {"group": "unit", "colors": {"a": "C0"}})
    one, label = _only(legend_entries(trajectory_panel, {"color": "C5"}, label="path"))
    assert (one.get_color(), label) == ("C5", "path")


def test_a_trajectorys_markers_are_dots_at_their_sizes():
    look = {"color": "C0", "marker_s": 36, "end_s": 100, "end_hollow": (True, False)}
    along, _ = _only(legend_entries(trajectory_panel, look, mark="marker", label="year"))
    assert along.get_markersize() == pytest.approx(6.0)
    assert along.get_markeredgecolor() == "k"  # edgecolors
    assert along.get_markeredgewidth() == mpl.rcParams["lines.linewidth"]  # scatter's own
    start, _ = _only(legend_entries(trajectory_panel, look, mark="start", label="2000"))
    assert (start.get_marker(), start.get_markersize()) == ("v", pytest.approx(10.0))
    assert start.get_markerfacecolor() == "white"  # hollow: white, edged in the path's colour
    assert start.get_markeredgecolor() == "C0"
    end, _ = _only(legend_entries(trajectory_panel, look, mark="end", label="2023"))
    assert end.get_marker() == "^"
    assert end.get_markerfacecolor() == "C0"
    assert end.get_markeredgecolor() == "k"
    with pytest.raises(ValueError, match="marker_s=None draws no marker"):
        legend_entries(trajectory_panel, {"marker_s": None}, mark="marker", label="x")
    with pytest.raises(ValueError, match="draw no end marker"):
        legend_entries(trajectory_panel, {"end_markers": None}, mark="end", label="x")


def test_reference_lines_a_shaded_region_and_intervals_are_named_by_the_caller():
    look = {"v": 2023, "color": "grey", "linestyle": ":", "zorder": 2}
    line, label = _only(legend_entries(reference_lines, look, label="last observed"))
    assert label == "last observed"
    assert (line.get_color(), line.get_linestyle(), line.get_linewidth()) == ("grey", ":", 0.8)
    look = {"x": (0, 1), "y": (None, None), "color": "C1"}
    box, _ = _only(legend_entries(shaded_region, look, label="band"))
    assert box.get_facecolor() == pytest.approx(to_rgba("C1", 0.15))  # the region's alpha
    assert box.get_edgecolor() == NO_EDGE
    look = {"color": "0.2", "linewidth": 1.5}
    span, _ = _only(legend_entries(interval_bars, look, label="95% UI"))
    assert (span.get_color(), span.get_linewidth(), span.get_linestyle()) == ("0.2", 1.5, "-")
    spans, labels = legend_entries(interval_bars, {"hue": "s", "color": {"a": "C0", "b": "C1"}})
    assert labels == ["a", "b"]
    assert [span.get_color() for span in spans] == ["C0", "C1"]


def test_range_bars_have_an_entry_per_colour_and_one_per_mark():
    look = {"years": (2000, 2023), "color_by": "region", "colors": {"north": "C0", "south": "C1"}}
    bars, labels = legend_entries(range_bars_panel, {**look, "bar_lw": 5})
    assert labels == ["north", "south"]
    drawn = [(bar.get_color(), bar.get_linewidth(), bar.get_solid_capstyle()) for bar in bars]
    assert drawn == [("C0", 5, "round"), ("C1", 5, "round")]
    first, _ = _only(legend_entries(range_bars_panel, look, mark="first_bar", label="2000"))
    assert first.get_color() == "#BDBDBD"  # grey: the first bar of a pair
    plain, _ = _only(legend_entries(range_bars_panel, {"years": 2023}, label="2023"))
    assert plain.get_color() == "C0"  # no color_by: the painter's one colour
    uncoloured, _ = _only(legend_entries(range_bars_panel, {"color_by": "region"}, label="x"))
    assert uncoloured.get_color() == "#BDBDBD"  # color_by without colors: the painter's grey
    mean, _ = _only(legend_entries(range_bars_panel, {"years": 2023}, mark="mean", label="mean"))
    assert mean.get_linewidth() == 2.0  # mean_lw
    diamond, _ = _only(legend_entries(range_bars_panel, look, mark="diamond", label="median"))
    assert (diamond.get_marker(), diamond.get_color()) == ("D", "#222222")
    assert diamond.get_markersize() ** 2 == pytest.approx(28)  # med_s
    light, _ = _only(legend_entries(range_bars_panel, look, mark="first_diamond", label="m"))
    assert light.get_color() == "#C8C8C8"
    dots, labels = legend_entries(range_bars_panel, look, mark="dots")
    assert labels == ["north", "south"]  # a dot takes the colour of its bar
    assert dots[0].get_markersize() ** 2 == pytest.approx(3)  # dot_s
    assert dots[0].get_alpha() == 0.15
    assert dots[0].get_markeredgecolor() == "none"
    look = {**look, "dot_color": "0.3"}
    one, _ = _only(legend_entries(range_bars_panel, look, mark="dots", label="units"))
    assert one.get_color() == "0.3"
    with pytest.raises(ValueError, match="diamond_col=None draws no diamond"):
        legend_entries(range_bars_panel, {"diamond_col": None}, mark="diamond", label="m")


def test_join_entries_lists_the_entries_of_several_calls_in_order():
    dots = legend_entries(scatter_panel, {"colors": {"a": "C0", "b": "C1"}})
    line = legend_entries(reference_lines, {"h": 1}, label="target")
    handles, labels = join_entries(dots, line)
    assert labels == ["a", "b", "target"]
    assert handles == [*dots[0], *line[0]]
    assert join_entries() == ([], [])
