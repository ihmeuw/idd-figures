"""Unit tests for what a cell does on its Axes: the caller's values, painters in
order, rows computed on the Axes (``on_axes``) and other Axes calls (``axes_call``)."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from idd_figures.lib.helpers.ticks import category_ticks
from idd_figures.lib.layouts.grids import (
    AxesCall,
    OnAxes,
    axes_call,
    blank,
    cell,
    facet_grid,
    grid,
    label,
    on_axes,
    paint,
    pair_grid,
    panel_grid,
)


def _rows():
    return pd.DataFrame(
        {"g": ["a", "a", "b", "b"], "x": [1.0, 2.0, 3.0, 4.0], "y": [1.0, 4.0, 9.0, 16.0]}
    )


def _dots(ax, df, *, color="k"):
    ax.plot(df["x"], df["y"], "o", color=color)


def _one(content, **values):
    fig = panel_grid(grid((1, 1), [cell((0, 0), content, name="p", **values)]), figsize=(3, 3))
    return fig, fig.axes_by_name["p"]


def test_constructors_make_the_nodes():
    call = axes_call("tick_params", "x", labelsize=7)
    assert isinstance(call, AxesCall)
    assert (call.method, call.args, call.kwargs) == ("tick_params", ("x",), {"labelsize": 7})
    rows = _rows()
    computed = on_axes(len, rows, extra=1)
    assert isinstance(computed, OnAxes)
    assert computed.helper is len
    assert computed.data is rows
    assert computed.kwargs == {"extra": 1}


def test_cell_puts_the_callers_values_on_the_axes():
    fig, ax = _one(
        paint(_dots, _rows()),
        xlim=(0, 10),
        ylim={"bottom": -1, "top": 20},
        xticks=[0, 5, 10],
        yticks={"ticks": [0, 10, 20], "labels": ["none", "some", "many"]},
        xlabel="Dose",
        ylabel={"ylabel": "Response", "fontsize": 7},
        grid={"visible": True, "axis": "y"},
    )
    assert ax.get_xlim() == (0, 10)
    assert ax.get_ylim() == (-1, 20)
    assert ax.get_xticks().tolist() == [0, 5, 10]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["none", "some", "many"]
    assert ax.get_xlabel() == "Dose"
    assert ax.get_ylabel() == "Response"
    assert ax.yaxis.label.get_fontsize() == 7
    assert any(line.get_visible() for line in ax.yaxis.get_gridlines())
    plt.close(fig)


def test_cell_values_are_set_before_the_painter_runs():
    seen = {}

    def painter(ax, df):
        seen["xlim"] = ax.get_xlim()
        seen["xlabel"] = ax.get_xlabel()
        seen["inverted"] = ax.yaxis_inverted()

    fig, _ax = _one(
        paint(painter, _rows()), xlim=(2, 3), xlabel="x", axes=[axes_call("invert_yaxis")]
    )
    assert seen == {"xlim": (2, 3), "xlabel": "x", "inverted": True}
    plt.close(fig)


def test_cell_takes_category_ticks():
    fig, ax = _one(paint(_dots, _rows()), xticks=category_ticks(["a", "b", "c"], rotation=45))
    assert ax.get_xticks().tolist() == [0, 1, 2]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b", "c"]
    assert ax.get_xticklabels()[0].get_rotation() == 45
    plt.close(fig)


def test_axes_call_reaches_a_part_of_the_axes():
    from matplotlib.ticker import PercentFormatter

    fig, ax = _one(
        paint(_dots, _rows()),
        axes=[
            axes_call("xaxis.set_major_formatter", PercentFormatter(1.0)),
            axes_call("margins", x=0),
        ],
    )
    assert isinstance(ax.xaxis.get_major_formatter(), PercentFormatter)
    assert ax.margins()[0] == 0
    plt.close(fig)


def test_axes_list_takes_only_axes_calls():
    with pytest.raises(TypeError, match="axes_call"):
        _one(paint(_dots, _rows()), axes=["invert_yaxis"])
    plt.close("all")


def test_a_list_of_paints_is_painted_in_order_on_one_axes():
    order = []

    def first(ax, df):
        order.append("first")
        _dots(ax, df, color="red")

    def second(ax, df):
        order.append("second")
        _dots(ax, df, color="blue")

    fig, ax = _one([paint(first, _rows()), paint(second, _rows())])
    assert order == ["first", "second"]
    assert len(fig.axes) == 1
    assert [line.get_color() for line in ax.lines] == ["red", "blue"]
    plt.close(fig)


def test_a_content_list_holds_only_paints():
    with pytest.raises(TypeError, match="paint"):
        _one([paint(_dots, _rows()), label("x")])
    with pytest.raises(TypeError, match="paint"):
        _one([])
    plt.close("all")


def test_on_axes_rows_are_computed_on_the_finished_axes():
    seen = {}

    def helper(ax, df, *, scale):
        seen["xlim"] = ax.get_xlim()
        return df.assign(y=df["y"] * scale)

    fig, ax = _one(paint(_dots, on_axes(helper, _rows(), scale=10)), xlim=(0, 5))
    assert seen["xlim"] == (0, 5)
    assert ax.lines[0].get_ydata().tolist() == [10.0, 40.0, 90.0, 160.0]
    plt.close(fig)


def test_the_figure_keeps_what_a_named_cells_helpers_computed():
    handed = []

    def helper(ax, df, *, scale):
        return df.assign(y=df["y"] * scale)

    def remember(ax, df, *, color="k"):
        handed.append(df)
        _dots(ax, df, color=color)

    spec = grid(
        (1, 3),
        [
            cell(
                (0, 0),
                [
                    paint(remember, on_axes(helper, _rows(), scale=10)),
                    paint(_dots, _rows()),  # rows given as they are: nothing computed
                    paint(remember, on_axes(helper, _rows(), scale=2)),
                ],
                name="two",
            ),
            cell((0, 1), paint(_dots, _rows()), name="none"),
            cell((0, 2), paint(_dots, on_axes(helper, _rows(), scale=3))),  # no name
        ],
    )
    fig = panel_grid(spec, figsize=(9, 3))
    assert set(fig.rows_by_name) == {"two"}
    first, second = fig.rows_by_name["two"]
    assert first is handed[0] and second is handed[1]  # the rows the painters were handed
    assert first["y"].tolist() == [10.0, 40.0, 90.0, 160.0]
    assert second["y"].tolist() == [2.0, 8.0, 18.0, 32.0]
    plt.close(fig)


def test_what_a_paint_asks_of_its_cell_comes_before_the_callers_values():
    content = paint(_dots, _rows())
    content.axes = [axes_call("set_xlim", 0, 1), axes_call("set_facecolor", "0.9")]
    fig, ax = _one(content, xlim=(0, 8))
    assert ax.get_xlim() == (0, 8)  # the caller's value is set after the content's
    assert ax.get_facecolor()[:3] == pytest.approx((0.9, 0.9, 0.9))
    plt.close(fig)


def test_facet_grid_paints_layers_in_order():
    def bump(rows):
        return rows.assign(y=rows["y"] + 100)

    def helper(ax, rows):
        return rows.assign(y=rows["y"] * 0)

    fig = facet_grid(
        _rows(),
        [
            (_dots, {"color": "red"}),
            (_dots, {"color": "blue"}, bump),
            (_dots, {"color": "green"}, on_axes(helper)),
            (_dots, {"color": "black"}, _rows()),
        ],
        col="g",
        figsize=(6, 3),
    )
    ax = fig.axes_by_name["0_1"]  # g == "b"
    assert [line.get_color() for line in ax.lines] == ["red", "blue", "green", "black"]
    assert ax.lines[0].get_ydata().tolist() == [9.0, 16.0]
    assert ax.lines[1].get_ydata().tolist() == [109.0, 116.0]
    assert ax.lines[2].get_ydata().tolist() == [0.0, 0.0]
    assert len(ax.lines[3].get_ydata()) == 4  # the layer's own frame, not the panel's rows
    plt.close(fig)


def test_facet_grid_layers_reject_panel_kwargs_and_odd_layers():
    with pytest.raises(ValueError, match="panel_kwargs"):
        facet_grid(_rows(), [(_dots, {})], col="g", panel_kwargs={"color": "red"})
    with pytest.raises(ValueError, match="a layer is"):
        facet_grid(_rows(), [(_dots,)], col="g")
    plt.close("all")


def test_facet_grid_gives_each_panel_its_values():
    fig = facet_grid(
        _rows(),
        _dots,
        col="g",
        figsize=(6, 3),
        xlim=(0, 5),
        ylim=lambda info: (0, 5) if info["g"] == "a" else (0, 20),
        xticks=[0, 5],
        grid=True,
        axes=[axes_call("margins", x=0)],
    )
    a, b = fig.axes_by_name["0_0"], fig.axes_by_name["0_1"]
    assert a.get_xlim() == b.get_xlim() == (0, 5)
    assert a.get_ylim() == (0, 5)
    assert b.get_ylim() == (0, 20)
    assert a.get_xticks().tolist() == [0, 5]
    assert any(line.get_visible() for line in b.xaxis.get_gridlines())
    plt.close(fig)


def test_a_limit_with_an_open_end_is_set_after_the_painters_and_keeps_the_datas_other_end():
    seen = {}

    def painter(ax, df):
        seen["auto"] = ax.get_autoscaley_on()
        _dots(ax, df)

    for given in ((0, None), {"bottom": 0}):
        fig, ax = _one(paint(painter, _rows()), ylim=given, xlim=(None, 10))
        assert seen["auto"]  # not yet set when the painter runs
        low, high = ax.get_ylim()
        assert low == 0
        assert high > 16  # the data's own top, not matplotlib's default of 1
        assert ax.get_xlim()[1] == 10
        assert ax.get_xlim()[0] < 1
        plt.close(fig)


def test_an_open_limit_on_a_shared_axis_follows_every_panel():
    rows = _rows()
    spec = grid(
        (1, 2),
        [
            cell((0, 0), paint(_dots, rows[rows["g"] == "a"]), name="a", ylim=(0, None)),
            cell((0, 1), paint(_dots, rows[rows["g"] == "b"]), name="b", sharey="a"),
        ],
    )
    fig = panel_grid(spec, figsize=(6, 3))
    low, high = fig.axes_by_name["a"].get_ylim()
    assert low == 0
    assert high > 16  # the second panel's rows, painted after the first cell
    plt.close(fig)


def test_a_cell_draws_its_letter_once_its_painters_have_run():
    seen = {}

    def watching(ax, df):
        seen["texts"] = len(ax.texts)
        _dots(ax, df)

    fig, ax = _one(paint(watching, _rows()), letter="a")
    assert seen["texts"] == 0  # the painter runs first
    (letter,) = ax.texts
    assert (letter.get_text(), letter.get_position()) == ("a", (0.02, 0.98))
    assert letter.get_transform() == ax.transAxes
    assert (letter.get_fontsize(), letter.get_fontweight()) == (24, "bold")
    plt.close(fig)
    style = {"x": -0.08, "y": 1.04, "fontsize": 12, "va": "bottom"}
    fig, ax = _one(paint(_dots, _rows()), letter="b", letter_style=style, title="a title")
    (letter,) = ax.texts
    assert letter.get_position() == (-0.08, 1.04)  # outside the Axes' upper left corner
    assert (letter.get_fontsize(), letter.get_va()) == (12, "bottom")
    assert ax.get_title() == "a title"
    plt.close(fig)
    fig, ax = _one(paint(_dots, _rows()))
    assert not ax.texts  # no letter unless one is given
    plt.close(fig)


def test_a_letter_goes_on_any_cell_with_an_axes_and_on_no_other():
    spec = grid((1, 1), [cell((0, 0), label("a heading"), name="p", letter="c")])
    fig = panel_grid(spec, figsize=(3, 1))
    assert [t.get_text() for t in fig.axes_by_name["p"].texts] == ["a heading", "c"]
    plt.close(fig)
    inner = grid((1, 1), [cell((0, 0), paint(_dots, _rows()))])
    for content in (inner, blank()):
        with pytest.raises(ValueError, match="letter= is drawn on the cell's Axes"):
            cell((0, 0), content, letter="a")


def test_facet_grid_letters_its_panels_in_order():
    def letters_of(fig):
        return {name: [t.get_text() for t in ax.texts] for name, ax in fig.axes_by_name.items()}

    fig = facet_grid(_rows(), _dots, col="g", letters="ab", letter_style={"fontsize": 10})
    assert letters_of(fig) == {"0_0": ["a"], "0_1": ["b"]}
    assert fig.axes_by_name["0_1"].texts[0].get_fontsize() == 10
    plt.close(fig)
    fig = facet_grid(_rows(), _dots, col="g", letters=["A", "B", "C"])  # the rest is unused
    assert letters_of(fig) == {"0_0": ["A"], "0_1": ["B"]}
    plt.close(fig)
    fig = facet_grid(_rows(), _dots, col="g", letters=lambda info: info["g"].upper())
    assert letters_of(fig) == {"0_0": ["A"], "0_1": ["B"]}
    plt.close(fig)
    fig = facet_grid(_rows(), _dots, col="g")
    assert letters_of(fig) == {"0_0": [], "0_1": []}
    plt.close(fig)
    with pytest.raises(ValueError, match="letters has 1 items for 2 panels"):
        facet_grid(_rows(), _dots, col="g", letters="a")
    plt.close("all")


def test_pair_grid_letters_its_panels_row_by_row():
    fig = pair_grid(_rows(), columns=["x", "y"], letters="abcd", letter_style={"fontsize": 9})
    found = {name: [t.get_text() for t in ax.texts] for name, ax in fig.axes_by_name.items()}
    assert found == {"0_0": ["a"], "0_1": ["b"], "1_0": ["c"], "1_1": ["d"]}
    assert fig.axes_by_name["1_1"].texts[0].get_fontsize() == 9
    plt.close(fig)
    with pytest.raises(TypeError, match="letters is a sequence here"):
        pair_grid(_rows(), columns=["x", "y"], letters=lambda info: "a")
    with pytest.raises(ValueError, match="letters has 3 items for 4 panels"):
        pair_grid(_rows(), columns=["x", "y"], letters="abc")
    plt.close("all")
