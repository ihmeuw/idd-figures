"""Tests for the interactive trajectories (lib.interactive.trajectory): the plotly Figure
and the hover script in an exported page."""

import pandas as pd
import pytest

from idd_figures.lib.interactive import trajectory
from idd_figures.lib.interactive.trajectory import HOVER_SCRIPT, trajectory_explorer

pytest.importorskip("plotly")


def _frame():
    # the years are out of order on purpose: a path runs through its rows in order
    return pd.DataFrame(
        [
            {
                "unit": unit,
                "year": year,
                "level": 0.5 + 0.01 * (year - 2000) + 0.1 * unit,
                "spread": 0.05 * unit + 0.000004,
                "health": 0.71234,
                "region": f"region {unit}",
            }
            for unit in (2, 1)
            for year in (2001, 2000)
        ]
    )


def _explorer(**kwargs):
    return trajectory_explorer(
        _frame(), **{"x": "level", "y": "spread", "order": "year", "group": "unit", **kwargs}
    )


def test_field_takes_a_format_or_none():
    assert trajectory._field("x", ".3f") == "%{x:.3f}"
    assert trajectory._field("customdata[2]", None) == "%{customdata[2]}"


def test_hover_template_lists_the_name_the_order_the_coordinates_and_the_hover_columns():
    names = {"level": "HDI", "spread": "AID", "year": "year", "health": "health index"}
    template = trajectory._hover_template("level", "spread", "year", ["health"], names, ".3f")
    assert template.split("<br>") == [
        "<b>%{fullData.name}</b>",
        "year %{customdata[0]}",
        "HDI %{x:.3f} · AID %{y:.3f}",
        "health index %{customdata[1]:.3f}<extra></extra>",
    ]


def test_hover_template_takes_formats_by_column():
    names = {"level": "level", "spread": "spread", "year": "year", "region": "region"}
    template = trajectory._hover_template(
        "level", "spread", "year", ["region"], names, {"level": ".2f", "year": "d"}
    )
    assert "year %{customdata[0]:d}" in template
    assert "level %{x:.2f} · spread %{y}" in template
    assert "region %{customdata[1]}" in template


def test_hover_template_without_hover_columns_has_three_lines():
    names = {"level": "level", "spread": "spread", "year": "year"}
    template = trajectory._hover_template("level", "spread", "year", [], names, ".3f")
    assert template.count("<br>") == 2
    assert "customdata[1]" not in template


def test_rounded_takes_one_number_or_a_number_by_column():
    frame = pd.DataFrame({"a": [0.123456], "b": [0.123456], "c": ["text"]})
    assert trajectory._rounded(frame, ["a", "b"], 2)[["a", "b"]].iloc[0].tolist() == [0.12, 0.12]
    by_column = trajectory._rounded(frame, ["a", "b"], {"a": 4})
    assert by_column[["a", "b"]].iloc[0].tolist() == [0.1235, 0.123456]
    assert trajectory._rounded(frame, ["a", "b"], None).equals(frame)


def test_one_trace_per_group_and_an_empty_highlight_last():
    fig = _explorer()
    assert len(fig.data) == 3  # two units and the highlight
    assert [trace.name for trace in fig.data[:2]] == ["2", "1"]  # as the rows list them
    assert list(fig.data[1].x) == pytest.approx([0.6, 0.61])  # unit 1, its years in order
    assert list(fig.data[1].customdata[:, 0]) == [2000, 2001]
    assert fig.data[0].customdata.shape == (2, 1)  # the order value only
    assert fig.data[0].mode == "lines+markers"
    assert fig.data[0].line.color == "#bbbbbb"
    assert fig.data[0].showlegend is False
    highlight = fig.data[-1]
    assert len(highlight.x) == 0
    assert len(highlight.y) == 0
    assert highlight.line.color == "#1f6feb"
    assert highlight.hoverinfo == "skip"


def test_nothing_is_labelled_unless_asked():
    fig = _explorer()
    assert fig.layout.title.text is None
    assert fig.layout.xaxis.title.text is None
    assert fig.layout.yaxis.title.text is None
    assert (fig.layout.width, fig.layout.height) == (1150, 750)
    assert fig.layout.hovermode == "closest"


def test_group_order_orders_the_traces_and_leaves_out_an_unlisted_group():
    assert [trace.name for trace in _explorer(group_order=[1, 2]).data[:2]] == ["1", "2"]
    only = _explorer(group_order=[1])
    assert [trace.name for trace in only.data[:-1]] == ["1"]


def test_labels_name_the_paths_and_a_group_without_one_prints_its_value():
    fig = _explorer(labels={1: "Aland"}, group_order=[1, 2])
    assert [trace.name for trace in fig.data[:2]] == ["Aland", "2"]


def test_hover_columns_come_as_a_list_or_with_printed_names():
    listed = _explorer(hover=["health"])
    assert listed.data[0].customdata.shape == (2, 2)
    assert "health %{customdata[1]:.3f}" in listed.data[0].hovertemplate
    named = _explorer(hover={"health": "health index"}, x_name="HDI", y_name="AID", order_name="yr")
    assert "health index %{customdata[1]:.3f}" in named.data[0].hovertemplate
    assert "HDI %{x:.3f} · AID %{y:.3f}" in named.data[0].hovertemplate
    assert "yr %{customdata[0]}" in named.data[0].hovertemplate


def test_a_text_column_is_carried_beside_numbers():
    fig = _explorer(hover=["health", "region"], fmt={"level": ".3f", "health": ".2f"})
    assert fig.data[0].customdata[0].tolist() == [2000, 0.71234, "region 2"]
    assert "region %{customdata[2]}" in fig.data[0].hovertemplate


def test_decimals_round_what_is_written():
    assert list(_explorer().data[1].y) == pytest.approx([0.050004, 0.050004], abs=1e-12)
    rounded = _explorer(hover=["health"], decimals=3)
    assert list(rounded.data[1].y) == [0.05, 0.05]
    assert rounded.data[1].customdata[0].tolist() == [2000, 0.712]
    by_column = _explorer(hover=["health"], decimals={"health": 1})
    assert list(by_column.data[1].y) == pytest.approx([0.050004, 0.050004], abs=1e-12)
    assert by_column.data[1].customdata[0].tolist() == [2000, 0.7]


def test_the_frame_passed_in_is_left_as_it_was():
    frame = _frame()
    before = frame.copy()
    trajectory_explorer(frame, x="level", y="spread", order="year", group="unit", decimals=1)
    pd.testing.assert_frame_equal(frame, before)


def test_styles_sizes_labels_and_the_template_are_arguments():
    fig = _explorer(
        color="#000000",
        highlight="#ff0000",
        lw=2,
        marker_size=7,
        alpha=0.3,
        highlight_lw=5,
        highlight_marker_size=11,
        xlabel="the level",
        ylabel="the spread",
        title="the title",
        size=(800, 600),
        template="plotly_white",
    )
    path, highlight = fig.data[0], fig.data[-1]
    assert (path.line.color, path.line.width, path.marker.size, path.opacity) == (
        "#000000",
        2,
        7,
        0.3,
    )
    assert (highlight.line.color, highlight.line.width, highlight.marker.size) == ("#ff0000", 5, 11)
    assert (fig.layout.width, fig.layout.height) == (800, 600)
    assert fig.layout.title.text == "the title"
    assert fig.layout.xaxis.title.text == "the level"
    assert fig.layout.yaxis.title.text == "the spread"
    assert _explorer(template="plotly_white").layout.template != _explorer().layout.template


def test_no_marker_size_draws_lines_only_and_no_size_leaves_it_to_the_page():
    fig = _explorer(marker_size=None, size=None)
    assert [trace.mode for trace in fig.data] == ["lines", "lines", "lines"]
    assert fig.layout.width is None
    assert fig.layout.height is None


def test_an_order_column_of_text_is_carried_as_it_is():
    frame = _frame().assign(year=lambda d: d["year"].astype(str))
    fig = trajectory_explorer(frame, x="level", y="spread", order="year", group="unit")
    assert fig.data[0].customdata[:, 0].tolist() == ["2000", "2001"]


def test_an_empty_frame_gives_the_highlight_trace_only():
    fig = trajectory_explorer(_frame().iloc[:0], x="level", y="spread", order="year", group="unit")
    assert len(fig.data) == 1
    assert fig.data[0].hoverinfo == "skip"


def test_the_hover_script_is_installed_on_the_figure_of_an_exported_page():
    html = _explorer(labels={1: "Aland"}).to_html(
        post_script=HOVER_SCRIPT, include_plotlyjs=False, div_id="explorer"
    )
    assert "document.getElementById('explorer')" in html
    assert "{plot_id}" not in html
    assert "plotly_hover" in html
    assert "plotly_unhover" in html
    assert "Aland" in html
