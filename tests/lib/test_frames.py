"""Unit tests for idd_figures.lib.frames."""

import pandas as pd

from idd_figures.lib.frames import panel_slice

_DF = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "y", "x"], "v": [10, 20, 30]})


def test_scalar_match():
    assert len(panel_slice(_DF, {"a": 1})) == 2


def test_list_membership():
    assert len(panel_slice(_DF, {"b": ["x"]})) == 2


def test_multi_key_and():
    assert panel_slice(_DF, {"a": 1, "b": "x"})["v"].tolist() == [10]


def test_empty_selection_returns_all():
    assert len(panel_slice(_DF, {})) == 3


def test_flagged_keeps_true_rows_and_reads_missing_as_false():
    import numpy as np

    from idd_figures.lib.frames import flagged

    df = pd.DataFrame({"flag": [True, False, np.nan, None, True], "v": [1, 2, 3, 4, 5]})
    assert flagged(df, "flag")["v"].tolist() == [1, 5]


def test_flagged_reads_plain_and_integer_flags():
    from idd_figures.lib.frames import flagged

    df = pd.DataFrame({"b": [True, False, True], "i": [0, 1, 1], "v": [1, 2, 3]})
    assert flagged(df, "b")["v"].tolist() == [1, 3]
    assert flagged(df, "i")["v"].tolist() == [2, 3]
