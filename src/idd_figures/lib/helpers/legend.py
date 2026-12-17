"""Legend helpers: the entries of a legend made from the arguments a painter is called
with, and where the swatches of a bin legend go inside their Axes."""

from __future__ import annotations

import inspect
from collections.abc import Callable
from functools import partial

import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba

from idd_figures.lib.style import legend_handles, per_series

__all__ = ["bin_swatches", "join_entries", "legend_entries"]


def legend_entries(painter, look=None, legend_look=None, *, mark=None, label=None):
    """The legend entries of one painter call, from the arguments the call is given.

    Does: turns a mark's look, written once as the painter takes it, into legend
    entries that look the same. A look has a plot version and a legend version;
    the legend version is the plot version wherever it is not given. The
    translation is per painter: a dot's size is an area for the painter and a
    width for a legend marker (its square root), and a dot's edge has other
    names there; a line's and a filled box's arguments carry over.

    Takes: ``painter``, the painter function (``scatter_panel``, ``lines_panel``,
    ``bars_panel``, ``areas_panel``, ``histogram_panel``, ``polygons_panel``,
    ``pies_panel``, ``trajectory_panel``, ``range_bars_panel``,
    ``reference_lines``, ``shaded_region``, ``interval_bars``). ``look``, the
    keyword arguments its call is given: the dict a caller passes as
    ``paint(painter, rows, **look)`` can be passed here whole, since the
    arguments that are not about the look (columns, levels) are not read, and an
    argument the look lacks has the painter's own default. ``legend_look``, the
    arguments that differ in the legend (``{"lw": 2}`` for thicker legend lines):
    an argument it lacks is copied from ``look``. ``mark`` chooses among the
    marks of a painter that draws several: ``lines_panel`` ``"line"`` or
    ``"band"``; ``trajectory_panel`` ``"line"``, ``"marker"``, ``"start"`` or
    ``"end"``; ``range_bars_panel`` ``"bar"``, ``"mean"``, ``"diamond"`` or
    ``"dots"``, and each with ``first_`` in front for the grey bar of a pair
    (the first of each list when None). ``label`` names the entry of a call that
    draws one mark and gives it no name of its own.

    Returns: ``(handles, labels)``, what the grid's ``legend(...)`` cell, the
    ``legend=`` of ``banded_grid`` and ``facet_grid``, and
    :func:`idd_figures.lib.painters.annotations.axes_legend` take. A call that
    draws one mark per group (``colors`` as a dict, or ``hue_order``) gives one
    entry per group, in ``hue_order`` or else in the order of ``colors``, named
    as the painter names them. The entries of several calls are put in one
    legend with :func:`join_entries`.

    Raises when the legend cannot be told from the look: a size or width that
    names a column (one value per mark: give the legend's as a number in
    ``legend_look``), a colour left to matplotlib's colour cycle, or a mark
    coloured by a value (that is a colour bar). An argument the painter does not
    take raises as the painter would.

    Recommended in: the caller.
    """
    name = getattr(painter, "__name__", None)
    if name not in _MARKS:
        msg = (
            f"legend_entries: no translation for {name or repr(painter)}; it knows "
            f"{', '.join(_MARKS)}. Entries written by hand are "
            "idd_figures.lib.style.legend_handles"
        )
        raise ValueError(msg)
    marks = _MARKS[name]
    chosen = next(iter(marks)) if mark is None else mark
    if chosen not in marks:
        msg = f"legend_entries: {name} has no mark {mark!r}; its marks are {', '.join(marks)}"
        raise ValueError(msg)
    drawn = marks[chosen](_arguments(painter, look, legend_look))
    if label is not None:
        if len(drawn) != 1:
            msg = (
                f"legend_entries: label names the entry of a call that draws one mark; "
                f"this look has {len(drawn)} groups, named by the look"
            )
            raise ValueError(msg)
        drawn = [(label, *drawn[0][1:])]
    handles: list = []
    labels: list = []
    for text, color, kind, style in drawn:
        if text is None:
            msg = f"legend_entries: the {chosen} of {name} has no name here; give label="
            raise ValueError(msg)
        given = {key: value for key, value in style.items() if value is not None}
        entry_handles, entry_labels = legend_handles({text: color}, kind=kind, styles={text: given})
        handles += entry_handles
        labels += entry_labels
    return handles, labels


def join_entries(*entries):
    """Several sets of legend entries as one.

    Does: puts the entries of several :func:`legend_entries` calls (or of
    :func:`idd_figures.lib.style.legend_handles`) one after the other.

    Takes: ``(handles, labels)`` pairs, in the order the legend lists them.

    Returns: one ``(handles, labels)`` pair.

    Recommended in: the caller.
    """
    handles: list = []
    labels: list = []
    for entry_handles, entry_labels in entries:
        handles += list(entry_handles)
        labels += list(entry_labels)
    return handles, labels


def _arguments(painter, look, legend_look):
    """The painter's arguments as the legend has them: its defaults, the look, the legend's."""
    parameters = inspect.signature(painter).parameters
    arguments = {
        name: parameter.default
        for name, parameter in parameters.items()
        if parameter.default is not inspect.Parameter.empty
    }
    for version, given in (("look", look), ("legend_look", legend_look)):
        unknown = [key for key in given or {} if key not in parameters]
        if unknown:
            msg = (
                f"legend_entries: {painter.__name__} takes no argument "
                f"{', '.join(map(repr, unknown))} (in {version})"
            )
            raise TypeError(msg)
        arguments.update(given or {})
    return arguments


def _number(value, name, what):
    """A size or a width as one number; a column of them has no single legend value."""
    if isinstance(value, str):
        msg = (
            f"legend_entries: {name}={value!r} names a column, one value per mark; give "
            f"the legend's {what} as a number: legend_look={{{name!r}: ...}}"
        )
        # a column name is a valid value for the painter; it is the legend that has no use
        # for it, so this is a ValueError as the other "cannot be told from the look" cases
        raise ValueError(msg)  # noqa: TRY004
    return value


def _colour(value, what):
    """A colour the look states; matplotlib's colour cycle cannot be told beforehand."""
    if value is None:
        msg = (
            f"legend_entries: the look gives no colour for {what}. The painter then takes "
            "matplotlib's colour cycle, which a legend made from the look cannot follow"
        )
        raise ValueError(msg)
    return value


def _no_value_colour(a, key="color_col"):
    if a.get(key) is not None:
        msg = (
            f"legend_entries: the marks are coloured by a value ({key}={a[key]!r}); "
            "that is a colour bar (ScalarMappable(norm, cmap)), not legend entries"
        )
        raise ValueError(msg)


def _groups(order, *keyed):
    """The groups of a call that draws one mark per group, in the legend's order."""
    if order is not None:
        return list(order)
    for mapping in keyed:
        if isinstance(mapping, dict) and mapping:
            return list(mapping)
    msg = (
        "legend_entries: the look does not say which groups are drawn; give hue_order "
        "(group_order for a trajectory), or colors as a dict"
    )
    raise ValueError(msg)


def _series(a, *, always=False):
    """``(key, label)`` per series of a call with ``hue``, ``colors`` and ``labels``."""
    labels = a["labels"]
    by_key = isinstance(labels, dict)
    grouped = always or a.get("hue") is not None or isinstance(a["colors"], dict)
    if not grouped:  # one keyless series: named only by a label that is not a dict
        return [(None, None if by_key else labels)]
    return [
        # as the painters name a series: its label, its key without one, or the one label
        (key, labels.get(key, key) if by_key else (key if labels is None else labels))
        for key in _groups(a["hue_order"], a["colors"], labels)
    ]


def _dot(size, *, marker=None, edge=None, edge_width=None, alpha=None, face=None):
    """A scatter dot's look in a legend marker's terms; ``size`` is in points squared."""
    style = {
        "marker": marker,
        "markersize": float(np.sqrt(size)),
        "markeredgewidth": edge_width,
        "alpha": alpha,
        "markerfacecolor": face,
    }
    if edge is not None and not (isinstance(edge, str) and edge == "face"):
        style["markeredgecolor"] = edge
    return style


def _scatter_width():
    """The edge width ``Axes.scatter`` draws with when it is given none."""
    return mpl.rcParams["lines.linewidth"]


def _scatter_dots(a):
    _no_value_colour(a)
    size = a["s_default"] if a["size"] is None else _number(a["size"], "size", "size")
    style = _dot(
        size,
        marker=a["marker"],
        edge=a["edgecolors"],
        edge_width=_number(a["linewidths"], "linewidths", "edge width"),
        alpha=a["alpha"],
    )
    if not a["colors"]:
        return [(a["label"], _colour(a["color"], "the dots"), "marker", style)]
    return [
        (
            str(key),
            _colour(a["colors"].get(key, a["missing_color"]), f"group {key!r}"),
            "marker",
            style,
        )
        for key in _groups(a["hue_order"], a["colors"])
    ]


def _lines_line(a):
    _no_value_colour(a)
    return [
        (
            text,
            _colour(per_series(a["colors"], key), "a line"),
            "line",
            {
                "linewidth": per_series(a["lw"], key),
                "linestyle": per_series(a["linestyle"], key) or "-",
                "alpha": per_series(a["alpha"], key),
                "marker": per_series(a["marker"], key),
                "markersize": per_series(a["markersize"], key),
            },
        )
        for key, text in _series(a)
    ]


def _lines_band(a):
    _no_value_colour(a)
    return [
        (
            text,
            _colour(per_series(a["band_color"], key) or per_series(a["colors"], key), "a band"),
            "patch",
            {"alpha": per_series(a["band_alpha"], key), "linewidth": 0},
        )
        for key, text in _series(a)
    ]


def _bars_bar(a):
    style = {"edgecolor": a["edgecolor"], "linewidth": a["linewidth"], "alpha": a["alpha"]}
    return [
        (text, _colour(per_series(a["colors"], key), "a bar"), "patch", style)
        for key, text in _series(a)
    ]


def _areas_area(a):
    _no_value_colour(a)
    entries = []
    for key, text in _series(a, always=True):
        color = _colour(per_series(a["colors"], key), "a band")
        style = {"alpha": per_series(a["alpha"], key)}
        if a["linewidth"]:  # the edge is drawn in the band's own colour
            style.update(edgecolor=color, linewidth=a["linewidth"])
        entries.append((text, color, "patch", style))
    return entries


def _histogram_bins(a):
    color, outline, alpha = a["color"], a["outline"], a["alpha"]
    if not a["fill"]:
        edge = color if outline is None else outline
        style = {"facecolor": "none", "edgecolor": edge, "linewidth": a["outline_lw"]}
        return [(a["label"], color, "patch", {**style, "alpha": alpha})]
    if outline is None:
        return [(a["label"], color, "patch", {"alpha": alpha})]
    # the outline is drawn opaque over the fill: the fill's opacity goes into its colour
    face = color if alpha is None else to_rgba(color, alpha)
    style = {"facecolor": face, "edgecolor": outline, "linewidth": a["outline_lw"]}
    return [(a["label"], color, "patch", style)]


def _polygons_polygon(a):
    _no_value_colour(a, "value")
    color, edge = a["color"], a["edgecolor"]
    if isinstance(edge, str) and edge == "face":
        edge = color
    style = {"edgecolor": edge, "linewidth": a["linewidths"], "alpha": a["alpha"]}
    return [(a["label"], color, "patch", style)]


def _pies_wedge(a):
    if not a["colors"]:
        msg = (
            "legend_entries: pies_panel without colors takes the colour cycle in the order "
            "the rows' values first appear, which a legend made from the look cannot "
            "follow; give colors"
        )
        raise ValueError(msg)
    style = {"edgecolor": a["edgecolor"], "linewidth": a["linewidth"], "alpha": a["alpha"]}
    return [(str(key), color, "patch", style) for key, color in a["colors"].items()]


def _paths(a):
    """``(label, colour)`` per path of a trajectory call that gets a legend entry."""
    colors, labels = a["colors"] or {}, a["labels"] or {}
    if a.get("group") is None and not colors and not labels:
        return [(None, a["color"])]
    named = [
        (labels[key], colors.get(key, a["color"]))
        for key in _groups(a["group_order"], labels, colors)
        if key in labels
    ]
    if not named:
        msg = (
            "legend_entries: no path has a label; trajectory_panel gives a legend entry to "
            "the groups in labels={group: text}"
        )
        raise ValueError(msg)
    return named


def _trajectory_line(a):
    style = {"linewidth": a["lw"], "linestyle": "-", "alpha": a["alpha"]}
    return [(text, color, "line", style) for text, color in _paths(a)]


def _trajectory_marker(a):
    if a["marker_s"] is None:
        msg = "legend_entries: marker_s=None draws no marker along the path"
        raise ValueError(msg)
    style = _dot(a["marker_s"], edge=a["edgecolors"], edge_width=_scatter_width(), alpha=a["alpha"])
    return [(text, color, "marker", style) for text, color in _paths(a)]


def _trajectory_end(a, *, which):
    if not a["end_markers"]:
        msg = "legend_entries: the look's end_markers draw no end marker"
        raise ValueError(msg)
    hollow = a["end_hollow"][which]
    style = _dot(
        a["end_s"],
        marker=a["end_markers"][which],
        edge=None if hollow else a["edgecolors"],  # a hollow end's edge is the path's colour
        edge_width=_scatter_width(),
        face="white" if hollow else None,
    )
    return [(text, color, "marker", style) for text, color in _paths(a)]


def _reference_line(a):
    style = {"linestyle": a["linestyle"], "linewidth": a["linewidth"], "alpha": a["alpha"]}
    return [(None, a["color"], "line", style)]


def _shaded_region(a):
    return [(None, a["color"], "patch", {"alpha": a["alpha"]})]


def _interval(a):
    style = {"linewidth": a["linewidth"], "linestyle": a["linestyle"], "alpha": a["alpha"]}
    if isinstance(a["color"], dict):
        return [(str(key), color, "line", style) for key, color in a["color"].items()]
    return [(None, a["color"], "line", style)]


def _bar_tones(a, *, first):
    """``(label, colour)`` per colour the bars of a range-bar call are drawn in."""
    if first:
        return [(None, a["grey"])]
    if a["colors"]:
        return [(str(key), color) for key, color in a["colors"].items()]
    return [(None, a["grey"] if a["color_by"] else "C0")]


def _range_bar(a, *, first):
    style = {"linewidth": a["bar_lw"], "solid_capstyle": "round"}
    return [(text, color, "line", style) for text, color in _bar_tones(a, first=first)]


def _range_mean(a, *, first):
    style = {"linewidth": a["mean_lw"]}
    return [(text, color, "line", style) for text, color in _bar_tones(a, first=first)]


def _range_diamond(a, *, first):
    if a["diamond_col"] is None:
        msg = "legend_entries: diamond_col=None draws no diamond"
        raise ValueError(msg)
    style = _dot(a["med_s"], marker="D", edge_width=_scatter_width())
    return [(None, a["med_light"] if first else a["med_dark"], "marker", style)]


def _range_dots(a, *, first):
    style = _dot(a["dot_s"], edge="none", alpha=a["dot_alpha"])
    if a["dot_color"] is not None:
        return [(None, a["dot_color"], "marker", style)]
    return [(text, color, "marker", style) for text, color in _bar_tones(a, first=first)]


# painter name -> mark name -> the entries of that mark: (label, colour, kind, style),
# kind and style as idd_figures.lib.style.legend_handles takes them. Keyed by name, so
# that this module imports no painter (and none of their optional dependencies). The
# first mark of a painter is the one legend_entries takes when none is named.
_MARKS: dict[str, dict[str, Callable[[dict], list]]] = {
    "scatter_panel": {"dots": _scatter_dots},
    "lines_panel": {"line": _lines_line, "band": _lines_band},
    "bars_panel": {"bar": _bars_bar},
    "areas_panel": {"area": _areas_area},
    "histogram_panel": {"bins": _histogram_bins},
    "polygons_panel": {"polygon": _polygons_polygon},
    "pies_panel": {"wedge": _pies_wedge},
    "trajectory_panel": {
        "line": _trajectory_line,
        "marker": _trajectory_marker,
        "start": partial(_trajectory_end, which=0),
        "end": partial(_trajectory_end, which=1),
    },
    "range_bars_panel": {
        "bar": partial(_range_bar, first=False),
        "mean": partial(_range_mean, first=False),
        "diamond": partial(_range_diamond, first=False),
        "dots": partial(_range_dots, first=False),
        "first_bar": partial(_range_bar, first=True),
        "first_mean": partial(_range_mean, first=True),
        "first_diamond": partial(_range_diamond, first=True),
        "first_dots": partial(_range_dots, first=True),
    },
    "reference_lines": {"line": _reference_line},
    "shaded_region": {"region": _shaded_region},
    "interval_bars": {"interval": _interval},
}


def bin_swatches(
    colors,
    labels=None,
    *,
    spacing=0.01,
    margin=0.05,
    bin_bottom=0.45,
    bin_top=0.85,
    label_gap=0.08,
):
    """The swatches of a bin legend: one row per bin with its rectangle and its label.

    Does: lays the bins' swatches out as one centred row of equal rectangles
    across the legend's Axes, and puts each label under its swatch.

    Takes: ``colors``, one color per bin in order, and ``labels``, one text per
    bin (None: no labels). The rest are fractions of the Axes: ``margin`` is
    left free at each side, ``spacing`` between two swatches; the swatches
    reach from ``bin_bottom`` to ``bin_top``; a label's top is ``label_gap``
    under its swatch.

    Returns: a frame with one row per bin: ``left``, ``bottom``, ``width`` and
    ``height`` (the rectangle), ``color``, ``label``, and ``label_x``,
    ``label_y`` (where the label is centred and where its top is). This is what
    :func:`idd_figures.lib.painters.legend.bin_legend_panel` draws.

    Recommended in: the caller.
    """
    count = len(colors)
    if labels is not None and len(labels) != count:
        msg = f"bin_swatches: {count} colors and {len(labels)} labels; a bin has one of each"
        raise ValueError(msg)
    width = (1 - 2 * margin - (count - 1) * spacing) / count if count else 0.0
    lefts = margin + np.arange(count) * (width + spacing)
    if count:
        lefts = lefts + (0.5 - (lefts + width / 2).mean())  # centre the row of swatches
    tones = np.empty(count, dtype="object")
    texts = np.full(count, None, dtype="object")
    for k in range(count):
        tones[k] = colors[k]  # a color may be a tuple or an array: kept whole
        if labels is not None:
            texts[k] = labels[k]
    return pd.DataFrame(
        {
            "left": lefts,
            "bottom": np.full(count, float(bin_bottom)),
            "width": np.full(count, float(width)),
            "height": np.full(count, float(bin_top - bin_bottom)),
            "color": tones,
            "label": texts,
            "label_x": lefts + width / 2,
            "label_y": np.full(count, float(bin_bottom - label_gap)),
        }
    )
