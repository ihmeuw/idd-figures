"""Unit tests for the painters: each draws on a given ax and returns it."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from idd_figures.lib import example_data as ed
from idd_figures.lib.helpers.bars import range_bar_positions, range_dot_positions
from idd_figures.lib.painters.bars import range_bars_panel
from idd_figures.lib.painters.lines import lines_panel, plot_lines
from idd_figures.lib.painters.scatter import plot_scatter
from idd_figures.lib.painters.trajectory import plot_trajectory, trajectory_panel


def test_lines_draws_and_returns_ax():
    df = ed.make_timeseries_df(n_series=3)
    fig, ax = plt.subplots()
    out = lines_panel(ax, df, x="year_id", value="value", lo="lo", hi="hi", hue="series")
    assert out is ax
    assert len(ax.lines) >= 3
    plt.close(fig)


def test_plot_lines_sets_the_title_and_the_x_margin_the_painter_leaves_alone():
    df = ed.make_timeseries_df(n_series=1)
    ax = plot_lines(df, x="year_id", value="value", title="t")
    assert ax.get_title() == "t"
    assert ax.margins()[0] == 0.01
    _, own = plt.subplots()
    own.margins(x=0.2)
    assert plot_lines(df, ax=own, x="year_id", value="value", x_margin=None) is own
    assert own.margins()[0] == 0.2
    plt.close("all")


def test_the_figure_functions_label_the_axes_they_make():
    lines = plot_lines(
        ed.make_timeseries_df(n_series=1), x="year_id", value="value", xlabel="year", ylabel="count"
    )
    assert (lines.get_xlabel(), lines.get_ylabel()) == ("year", "count")
    path = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [2.0, 1.0, 3.0], "t": [0, 1, 2]})
    drawn = plot_trajectory(
        path, x="a", y="b", order="t", xlabel="first", ylabel="second", title="path"
    )
    assert (drawn.get_xlabel(), drawn.get_ylabel(), drawn.get_title()) == (
        "first",
        "second",
        "path",
    )
    _, ax = plt.subplots()
    trajectory_panel(ax, path, x="a", y="b")
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("", "")  # the painter labels no axis
    removed = {"xlabel": "first"}
    with pytest.raises(TypeError, match="xlabel"):
        trajectory_panel(ax, path, x="a", y="b", **removed)
    plt.close("all")


def test_lines_style_overrides():
    df = ed.make_timeseries_df(n_series=2)
    fig, ax = plt.subplots()
    lines_panel(
        ax,
        df,
        x="year_id",
        value="value",
        hue="series",
        lw=3.0,
        linestyle={"series_0": "--"},
        alpha=0.5,
        marker={"series_0": "o"},
    )
    line0 = ax.lines[0]  # series_0 (sorted hue order)
    assert line0.get_linewidth() == 3.0
    assert line0.get_linestyle() == "--"
    assert line0.get_alpha() == 0.5
    assert line0.get_marker() == "o"
    plt.close(fig)


def test_lines_band_color_override():
    from matplotlib.colors import to_rgba

    df = ed.make_timeseries_df(n_series=1)
    fig, ax = plt.subplots()
    lines_panel(
        ax, df, x="year_id", value="value", lo="lo", hi="hi", band_color="red", band_alpha=0.3
    )
    facecolor = tuple(ax.collections[0].get_facecolor()[0])
    assert facecolor == pytest.approx(to_rgba("red", 0.3))
    plt.close(fig)


def test_plot_scatter_ref_lines_and_shade():
    df = ed.make_left_behind_df(n=20)
    ax = plot_scatter(
        df,
        x="x",
        y="y",
        ref_lines={"h": 0, "v": 0},
        shade={"x": (-0.1, 0), "y": (-0.05, 0), "text": "hi"},
    )
    assert len(ax.collections) >= 1
    assert len(ax.patches) >= 1
    assert len(ax.lines) == 2
    plt.close(ax.figure)


def test_trajectory_draws_path_and_markers():
    df = ed.make_trajectory_df()
    fig, ax = plt.subplots()
    path = df[df["location_id"] == 0].sort_values("year_id")
    trajectory_panel(ax, path, x="level_value", y="aid")
    assert len(ax.lines) >= 1
    assert len(ax.collections) >= 1
    plt.close(fig)


def test_range_bars_draws():
    stats, vals = ed.make_dispersion_stats(n_groups=6)
    fig, ax = plt.subplots()
    place = {"group_col": "A0_location_id", "years": (2000, 2023)}
    range_bars_panel(
        ax,
        range_bar_positions(stats, **place),
        group_col="A0_location_id",
        years=(2000, 2023),
        color_by="super_region_name",
        values_df=range_dot_positions(vals, **place),
    )
    assert len(ax.collections) >= 1
    plt.close(fig)


def test_composition_requires_mpltern():
    pytest.importorskip("mpltern")
    from idd_figures.lib.examples import exemplar_composition

    fig = exemplar_composition()
    assert fig is not None
    plt.close(fig)
