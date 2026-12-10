"""Unit tests for the heatmap helpers."""

import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize

from idd_figures.lib.helpers.heatmap import heatmap_cells, text_tones

_DF = pd.DataFrame(
    {
        "spec": ["one", "one", "one", "two", "two"],
        "other": ["p", "q", "r", "p", "r"],
        "agree": [1.0, 0.1, np.nan, 0.5, 0.9],
    }
)


def test_cells_take_their_place_in_the_order_of_first_appearance():
    cells = heatmap_cells(_DF, x="other", y="spec")
    assert cells["spec"].tolist() == ["one"] * 3 + ["two"] * 3  # row by row from the top
    assert cells["other"].tolist() == ["p", "q", "r"] * 2
    assert cells["column"].tolist() == [0, 1, 2, 0, 1, 2]
    assert cells["row"].tolist() == [1, 1, 1, 0, 0, 0]  # the first row is the highest
    added = ["column", "row", "left", "right", "bottom", "top"]
    assert list(cells.columns) == ["spec", "other", "agree", *added]


def test_each_cell_has_its_four_edges_half_a_unit_from_its_centre():
    cells = heatmap_cells(_DF, x="other", y="spec")
    assert cells["left"].tolist() == [-0.5, 0.5, 1.5] * 2
    assert cells["right"].tolist() == [0.5, 1.5, 2.5] * 2
    assert cells["bottom"].tolist() == [0.5] * 3 + [-0.5] * 3
    assert cells["top"].tolist() == [1.5] * 3 + [0.5] * 3
    # two cells side by side share an edge, as do two cells one over the other
    assert cells["right"].tolist()[0] == cells["left"].tolist()[1]
    assert cells["bottom"].tolist()[0] == cells["top"].tolist()[3]


def test_a_cell_without_a_row_is_added_with_its_value_missing():
    cells = heatmap_cells(_DF, x="other", y="spec")
    added = cells[(cells["spec"] == "two") & (cells["other"] == "q")]
    assert len(added) == 1
    assert added["agree"].isna().all()
    assert cells["agree"].tolist()[:2] == [1.0, 0.1]
    assert len(_DF) == 5  # the frame handed in is not changed


def test_orders_arrange_the_cells_and_leave_out_what_is_not_listed():
    cells = heatmap_cells(
        _DF, x="other", y="spec", x_order=["r", "p"], y_order=["two", "one", "three"]
    )
    assert "q" not in set(cells["other"])
    assert len(cells) == 6
    place = {
        (row, column): (at_x, at_y)
        for row, column, at_x, at_y in zip(
            cells["spec"], cells["other"], cells["column"], cells["row"], strict=True
        )
    }
    assert place["two", "r"] == (0, 2)
    assert place["one", "p"] == (1, 1)
    assert place["three", "r"] == (0, 0)  # a listed row without rows keeps its place
    assert cells.loc[cells["spec"] == "three", "agree"].isna().all()


def test_two_rows_for_one_cell_raise():
    with pytest.raises(ValueError, match=r"more than one row for a cell \(other='p', spec='one'\)"):
        heatmap_cells(pd.concat([_DF, _DF.iloc[[0]]]), x="other", y="spec")


def test_by_places_each_group_as_its_own_table():
    both = pd.concat([_DF.assign(panel="a"), _DF[_DF["spec"] == "two"].assign(panel="b")])
    with pytest.raises(ValueError, match="more than one row for a cell"):
        heatmap_cells(both, x="other", y="spec")
    cells = heatmap_cells(both, x="other", y="spec", by="panel")
    second = cells[cells["panel"] == "b"]
    assert second["other"].tolist() == ["p", "r"]  # the group's own columns
    assert second["column"].tolist() == [0, 1]
    assert second["row"].tolist() == [0, 0]
    first = cells[cells["panel"] == "a"]
    assert len(first) == 6  # the added cell carries its group's key
    assert first["row"].tolist() == [1, 1, 1, 0, 0, 0]


def test_no_rows_give_no_cells():
    for by in (None, "spec"):
        cells = heatmap_cells(_DF.iloc[:0], x="other", y="spec", by=by)
        assert len(cells) == 0
        assert {"column", "row"} <= set(cells.columns)


def test_text_tones_are_dark_on_light_and_light_on_dark():
    toned = text_tones(_DF, value="agree", cmap="Greys", norm=Normalize(0, 1))
    assert toned["text_color"].tolist() == [
        "white",  # 1.0: the darkest cell
        "black",
        "black",  # a missing value
        "black",  # 0.5: mid grey, luminance 0.59, still a light cell
        "white",
    ]
    assert "text_color" not in _DF.columns


def test_text_tones_span_the_values_own_range_without_a_norm():
    values = pd.DataFrame({"v": [10.0, 20.0, 30.0]})
    assert text_tones(values, value="v", cmap="Greys")["text_color"].tolist() == [
        "black",
        "black",
        "white",
    ]
    norm = Normalize()
    text_tones(values, value="v", cmap="Greys", norm=norm)
    assert (norm.vmin, norm.vmax) == (10.0, 30.0)  # as matplotlib sets them when it draws


def test_text_tones_take_the_two_tones_and_the_threshold():
    toned = text_tones(
        _DF,
        value="agree",
        cmap="Greys",
        norm=Normalize(0, 1),
        on_light="navy",
        on_dark="ivory",
        dark_below=0.7,
    )
    assert toned["text_color"].tolist() == ["ivory", "navy", "navy", "ivory", "ivory"]


def test_text_tones_of_no_values():
    empty = pd.DataFrame({"v": [np.nan, np.nan]})
    assert text_tones(empty, value="v")["text_color"].tolist() == ["black", "black"]
