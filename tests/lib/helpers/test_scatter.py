"""Unit tests for the scatter helpers."""

import numpy as np
import pandas as pd

from idd_figures.lib.helpers.scatter import jitter

_DF = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0], "y": [2.0, 4.0, 1.0, 3.0], "g": list("abab")})


def test_jitter_is_seeded_bounded_and_leaves_the_frame_alone():
    before = _DF.copy()
    first = jitter(_DF, {"x": 0.2}, seed=3)
    again = jitter(_DF, {"x": 0.2}, seed=3)
    pd.testing.assert_frame_equal(first, again)
    assert np.all(np.abs(first["x"] - _DF["x"]) <= 0.2)
    assert np.any(first["x"] != _DF["x"])
    assert first["y"].tolist() == _DF["y"].tolist()
    assert first["g"].tolist() == _DF["g"].tolist()
    assert list(first.columns) == list(_DF.columns)
    pd.testing.assert_frame_equal(_DF, before)


def test_another_seed_is_another_draw():
    assert (
        jitter(_DF, {"x": 0.2}, seed=1)["x"].tolist()
        != jitter(_DF, {"x": 0.2}, seed=2)["x"].tolist()
    )


def test_two_columns_are_both_moved_and_a_zero_width_moves_nothing():
    both = jitter(_DF, {"x": 0.1, "y": 0.3})
    assert np.any(both["x"] != _DF["x"])
    assert np.any(both["y"] != _DF["y"])
    assert np.all(np.abs(both["y"] - _DF["y"]) <= 0.3)
    only_y = jitter(_DF, {"x": 0.0, "y": 0.3})
    assert only_y["x"].tolist() == _DF["x"].tolist()
    assert np.any(only_y["y"] != _DF["y"])


def test_the_first_column_draws_what_the_painter_used_to_draw():
    # scatter_panel(jitter=0.2, seed=3) drew x from default_rng(3).uniform(-0.2, 0.2, n)
    expected = _DF["x"] + np.random.default_rng(3).uniform(-0.2, 0.2, len(_DF))
    assert jitter(_DF, {"x": 0.2}, seed=3)["x"].tolist() == expected.tolist()
