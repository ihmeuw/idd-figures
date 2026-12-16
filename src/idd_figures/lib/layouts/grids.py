"""GridSpec-based figure layouts: a recursive ``panel_grid`` + ``facet_grid``.

A figure is a tree of GridSpecs. Every position is explicit: we NEVER call
``tight_layout`` / ``constrained_layout``, and saving uses ``bbox_inches=None``
(see :mod:`idd_figures.lib.io`). A cell holds a painter call, an ordered list of
painter calls, a nested grid, or a reserved slot (label / legend / colorbar /
blank). Nesting uses ``GridSpecFromSubplotSpec``. A map is a painter call like any
other, built with ``layouts.maps.map_cell`` (that module imports the geo stack;
this one does not).

The layout has two levels. The grid places the Axes. The cell sets up its Axes
and paints it, in this order: the scale, what the content asks for
(``Paint.axes``; a map's extent), the values the caller passed to ``cell``
(``xlim``, ``ylim``, ``xticks``, ``yticks``, ``xlabel``, ``ylabel``, ``grid``,
``axes``), then each painter in turn, a painter's data being computed on the
Axes first when it is given as ``on_axes(helper, ...)``. The caller chooses the
values and names the painters; it does not hold the Axes.

Build a tree with the small constructors (``grid``, ``cell``, ``paint``,
``on_axes``, ``axes_call``, ``label``, ``legend``, ``colorbar``, ``blank``,
``inset``) and realise it with ``panel_grid(spec, figsize=...)``. ``facet_grid`` is sugar that generates the
common faceting trees (small-multiples / row x col) and calls ``panel_grid``;
``pair_grid`` does the same for a scatter matrix.

Sizes in inches: ``inch_grid`` realises a tree whose top-level rows and columns
are given in inches, the figure being their sum plus the margins;
``banded_grid`` puts a body under a title row and a legend row and beside a
colour-bar column, each a cell of declared size. Nothing is measured after
drawing and no figure grows to fit its content: a band or margin that is too
small for what is drawn in it is made larger by the caller.

Legend and colour-bar cells are drawn after every painter of the tree has run,
so a ``norm`` that a painter scales (the counts of a hexbin) is scaled by the
time the bar is built from it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec

from idd_figures.lib.frames import level_order
from idd_figures.lib.painters.annotations import panel_letter

__all__ = [
    "axes_call",
    "banded_grid",
    "bin_legend_cell",
    "blank",
    "cell",
    "colorbar",
    "facet_grid",
    "grid",
    "grid_span",
    "inch_grid",
    "inset",
    "label",
    "legend",
    "on_axes",
    "paint",
    "pair_grid",
    "panel_grid",
]

# explicit default outer margins — never tight_layout
_DEFAULT_MARGINS = {"left": 0.08, "right": 0.97, "top": 0.93, "bottom": 0.08}  # figure fractions
_DEFAULT_MARGINS_IN = {"left": 0.8, "right": 0.25, "top": 0.35, "bottom": 0.6}  # inches
# Where a colour bar sits in its column, in fractions of the column: a narrow bar at
# the left over the middle of the height; the rest of the width holds its ticks and label.
_COLORBAR_INSET = {"left": 0.15, "right": 0.40, "bottom": 0.15, "top": 0.85}


def _sides(margins, what):
    """``margins`` as a dict, refusing a key that is not a side of the figure."""
    margins = dict(margins or {})
    unknown = sorted(set(margins) - set(_DEFAULT_MARGINS))
    if unknown:
        msg = f"{what} takes {sorted(_DEFAULT_MARGINS)}; got {unknown}"
        raise ValueError(msg)
    return margins


# --- content nodes -----------------------------------------------------------
@dataclass
class AxesCall:
    """One call of a method of the cell's Axes, made by the cell before it is painted."""

    method: str  # "invert_yaxis", "tick_params", "xaxis.set_major_formatter", ...
    args: tuple = ()
    kwargs: dict = field(default_factory=dict)


@dataclass
class OnAxes:
    """Data that ``helper(ax, data, **kwargs)`` computes on the cell's Axes for a painter."""

    helper: Callable
    data: Any = None
    kwargs: dict = field(default_factory=dict)


@dataclass
class Paint:
    painter: Callable
    data: Any  # rows, or ``on_axes(...)``: rows a helper computes on the Axes first
    kwargs: dict = field(default_factory=dict)
    # What the content asks of its cell, for content that is not drawn on a plain Axes
    # (a map: ``layouts.maps.map_cell``). The grid applies all of it, so the caller of a
    # grid says nothing more for such a cell.
    projection: Any = None  # the Axes' projection, when the cell itself names none
    preview: bool = False  # marks the Figure: ``io.save_figure`` names the file ``*_preview``
    axes: list | None = None  # ``axes_call`` items the cell makes before painting (a map's extent)


@dataclass
class Label:
    text: str
    kwargs: dict = field(default_factory=dict)


@dataclass
class Legend:
    handles: Any = None  # (handles, labels) tuple
    kwargs: dict = field(default_factory=dict)


@dataclass
class Colorbar:
    mappable: Any
    kwargs: dict = field(default_factory=dict)
    # (left, bottom, width, height) in fractions of the cell: the bar is drawn in an Axes
    # the layout makes there, inside the cell's own (frame off). None: the bar fills the cell.
    inset: Any = None
    bar_calls: list | None = None  # ``axes_call`` items made on the matplotlib Colorbar


@dataclass
class Blank:
    pass


@dataclass
class _OpenLimits:
    """A cell's limits that leave one end to the data, set once the tree is painted."""

    xlim: Any = None
    ylim: Any = None


@dataclass
class Cell:
    at: tuple
    content: Any
    name: str | None = None
    projection: Any = None  # stock name (e.g. "polar") or a projection object (e.g. a cartopy CRS)
    sharex: str | None = None
    sharey: str | None = None
    title: str | None = None
    title_kwargs: dict | None = None  # passed to ax.set_title (fontsize, fontweight, pad, ...)
    # The panel's letter (the "a" of Figure 1a), drawn once the cell is painted, and the
    # arguments of ``painters.annotations.panel_letter`` that place and style it.
    letter: str | None = None
    letter_style: dict | None = None
    # A scale name ("log") or a dict of Axes.set_xscale arguments. The layout sets it when
    # the Axes is created, before the cell is painted: a painter never sets a scale.
    xscale: Any = None
    yscale: Any = None
    # The values the caller chooses for the Axes; the cell puts them on before it paints
    # (see ``cell``). None leaves matplotlib's own.
    xlim: Any = None
    ylim: Any = None
    xticks: Any = None
    yticks: Any = None
    xlabel: Any = None
    ylabel: Any = None
    grid: Any = None
    axes: list | None = None


@dataclass
class Grid:
    shape: tuple
    cells: list
    height_ratios: list | None = None
    width_ratios: list | None = None
    margins: dict | None = (
        None  # top level only; nested grids raise (the parent's cell IS the margin control)
    )
    wspace: float | None = None
    hspace: float | None = None


# --- constructors (thin, readable call sites) --------------------------------
def grid(shape, cells, **kw):
    return Grid(shape=shape, cells=cells, **kw)


def cell(at, content, **kw):
    """A cell of a grid at ``at`` (row, column; either may be a slice) holding ``content``.

    ``content`` is ``paint(...)``, a list of them (painted in that order on the
    cell's one Axes), a nested ``grid``, or ``label`` / ``legend`` / ``colorbar`` /
    ``blank``. ``name`` names the Axes in ``fig.axes_by_name``; ``projection``,
    ``sharex`` / ``sharey`` (the name of the cell to share with), ``title`` and
    ``title_kwargs`` are the Axes' own.

    ``letter`` is the panel's letter (the "a" of Figure 1a), which any cell with
    an Axes can have. The cell draws it once its painters have run, with
    :func:`idd_figures.lib.painters.annotations.panel_letter`: bold, 24 points,
    its upper left corner at (0.02, 0.98) of the Axes. ``letter_style`` gives
    that painter other arguments: ``{"x": -0.08, "y": 1.04}`` puts the letter
    outside the Axes' upper left corner (``x`` and ``y`` are fractions of the
    Axes), ``{"fontsize": 12}`` makes it smaller. A nested grid or a blank cell
    has no Axes and takes no letter.

    The values the caller chooses for the Axes are given here, and the cell puts
    them on before it paints, so that a painter finds them set and sets none:

    - ``xscale`` / ``yscale``: a scale name, or a dict of ``Axes.set_xscale`` arguments.
    - ``xlim`` / ``ylim``: ``(low, high)``, or a dict of ``Axes.set_xlim`` arguments.
      A limit that gives one end (``(0, None)``, ``{"bottom": 0}``) leaves the
      other to the data, which is known only once the painters have run: the
      cell sets such a limit after every painter of the figure, so a painter and
      rows computed on the Axes (``on_axes``) do not find it set.
    - ``xticks`` / ``yticks``: the tick positions, or a dict of ``Axes.set_xticks``
      arguments (``{"ticks": [0, 1], "labels": ["a", "b"], "rotation": 45}``;
      :func:`idd_figures.lib.helpers.ticks.category_ticks` makes the one that names
      categories).
    - ``xlabel`` / ``ylabel``: the text, or a dict of ``Axes.set_xlabel`` arguments.
    - ``grid``: True or False, or a dict of ``Axes.grid`` arguments.
    - ``axes``: a list of ``axes_call(...)`` for anything else the Axes can be told
      (``axes_call("invert_yaxis")``, ``axes_call("margins", x=0)``), made in order
      after the values above.
    """
    if kw.get("letter") and isinstance(content, (Grid, Blank)):
        msg = (
            "letter= is drawn on the cell's Axes; a nested grid or a blank cell has none "
            "(give the letter to a cell inside the grid)"
        )
        raise ValueError(msg)
    return Cell(at=at, content=content, **kw)


def paint(painter, data, **kwargs):
    """One painter call as (part of) a cell's content: ``painter(ax, data, **kwargs)``.

    ``data`` is the painter's rows, or ``on_axes(helper, rows, ...)`` when they are
    computed on the cell's Axes first.
    """
    return Paint(painter, data, kwargs)


def on_axes(helper, data=None, **kwargs):
    """Rows for a painter that ``helper(ax, data, **kwargs)`` computes on the cell's Axes.

    For math that needs the Axes as the layout made it (its limits, its size in
    pixels): the cell runs the helper after it has set the caller's values and
    just before the painter, and hands the painter the result.
    ``paint(scatter_panel, on_axes(beeswarm_positions, rows, category="group",
    value="value"), **BEESWARM_DOTS)`` is a beeswarm. In a ``facet_grid`` layer,
    ``data=None`` stands for the panel's rows.
    """
    return OnAxes(helper, data, kwargs)


def axes_call(method, *args, **kwargs):
    """A call the cell makes on its Axes before painting: ``ax.<method>(*args, **kwargs)``.

    ``method`` is the method's name, dotted for a method of one of the Axes'
    parts (``"xaxis.set_major_formatter"``). The items of a cell's ``axes`` list.
    """
    return AxesCall(method, args, kwargs)


def label(text, **kw):
    return Label(text, kw)


def legend(handles=None, **kw):
    return Legend(handles, kw)


def colorbar(mappable, *, inset=None, bar_calls=None, **kw):
    """A colour bar as the content of a cell: ``fig.colorbar(mappable, cax=<Axes>, **kw)``.

    The bar fills the cell's Axes. With ``inset=(left, bottom, width, height)``
    (fractions of the cell) the layout makes an Axes there, inside the cell's
    own, and draws the bar in it, so that the bar's ticks and label have the
    rest of the cell; the cell's own Axes then has its frame off and holds the
    bar's as ``child_axes[0]``. ``bar_calls`` is a list of ``axes_call(...)``
    made, in order, on the ``Colorbar`` matplotlib returns, for what
    ``fig.colorbar`` takes no argument for (``axes_call("set_ticklabels",
    labels, fontsize=8)``, ``axes_call("outline.set_linewidth", 0.5)``,
    ``axes_call("ax.tick_params", labelsize=8)``).
    """
    return Colorbar(mappable, kw, inset=inset, bar_calls=bar_calls)


def blank():
    return Blank()


def bin_legend_cell(
    *,
    colors=None,
    labels=None,
    mappable=None,
    use_colorbar=False,
    orientation="horizontal",
    edgecolor="black",
    edge_lw=0.5,
    fontsize=10,
    spacing=0.01,
    margin=0.05,
    bin_bottom=0.45,
    bin_top=0.85,
    label_gap=0.08,
    cbar_label=None,
    cbar_label_fontsize=None,
    ticks=None,
):
    """A bin legend, or a colour bar in the same rectangle, as the content of a cell.

    Discrete (the default): the swatches of ``colors`` with ``labels`` beneath.
    It is the two calls a caller can also write out, with what the painter asks
    of its cell (an Axes with the frame and the ticks off) attached::

        paint(bin_legend_panel, bin_swatches(colors, labels, margin=..., ...),
              edgecolor=..., edge_lw=..., fontsize=...)       # + axes_call("axis", "off")

    ``margin``, ``spacing``, ``bin_bottom``, ``bin_top`` and ``label_gap`` are
    fractions of the cell (:func:`idd_figures.lib.helpers.legend.bin_swatches`).

    ``use_colorbar=True``: a colour bar of ``mappable`` that fills exactly the
    rectangle the swatches would (``margin`` to ``1 - margin`` wide,
    ``bin_bottom`` to ``bin_top`` tall), so a continuous ramp matches the binned
    legend and the same knobs move both. It is a ``colorbar(mappable,
    inset=...)`` cell: the layout makes the bar's Axes. ``ticks`` pins the tick
    POSITIONS (data units, e.g. natural-unit ticks on a log norm) and ``labels``
    then relabels exactly those positions; ``cbar_label`` is the bar's label
    (``cbar_label_fontsize``, else ``fontsize``); ``edge_lw`` is its outline's
    width.
    """
    if use_colorbar:
        if mappable is None:
            msg = "use_colorbar=True requires mappable="
            raise ValueError(msg)
        calls = [axes_call("outline.set_linewidth", edge_lw)]
        if ticks is not None:
            calls.append(axes_call("set_ticks", list(ticks)))
        if labels is not None:
            calls.append(axes_call("set_ticklabels", labels, fontsize=fontsize))
        else:  # keep the automatic numeric ticks, at this size
            calls.append(axes_call("ax.tick_params", labelsize=fontsize))
        if cbar_label:
            calls.append(
                axes_call("set_label", cbar_label, fontsize=cbar_label_fontsize or fontsize)
            )
        return Colorbar(
            mappable,
            {"orientation": orientation},
            inset=(margin, bin_bottom, 1 - 2 * margin, bin_top - bin_bottom),
            bar_calls=calls,
        )
    if ticks is not None:
        msg = "ticks= applies to the colorbar mode; discrete legends label bins via labels="
        raise ValueError(msg)
    if colors is None:
        msg = "discrete legend requires colors="
        raise ValueError(msg)
    from idd_figures.lib.helpers.legend import bin_swatches
    from idd_figures.lib.painters.legend import bin_legend_panel

    swatches = bin_swatches(
        colors,
        labels,
        spacing=spacing,
        margin=margin,
        bin_bottom=bin_bottom,
        bin_top=bin_top,
        label_gap=label_gap,
    )
    return Paint(
        bin_legend_panel,
        swatches,
        {"edgecolor": edgecolor, "edge_lw": edge_lw, "fontsize": fontsize},
        axes=[axes_call("axis", "off")],
    )


def inset(content, *, left=0.0, right=1.0, bottom=0.0, top=1.0, name=None):
    """``content`` in a sub-box of its cell: a nested grid to put in a ``cell``.

    The four sides are fractions of the cell (0, 0 is its lower left). The use is
    a cell that needs room around its Axes inside the cell: a colour bar that is
    narrower and shorter than its column, with its ticks and label in the rest.
    ``name`` names the inner cell.
    """
    if not (0 <= left < right <= 1 and 0 <= bottom < top <= 1):
        msg = (
            "inset needs 0 <= left < right <= 1 and 0 <= bottom < top <= 1; got "
            f"left={left}, right={right}, bottom={bottom}, top={top}"
        )
        raise ValueError(msg)
    return grid(
        (3, 3),
        [cell((1, 1), content, name=name)],
        width_ratios=[left, right - left, 1 - right],
        height_ratios=[1 - top, top - bottom, bottom],
        wspace=0.0,
        hspace=0.0,
    )


# --- realisation -------------------------------------------------------------
def _as_slice(v):
    return v if isinstance(v, slice) else slice(v, v + 1)


def _make_gs(node, fig, parent_spec):
    nrows, ncols = node.shape
    if parent_spec is None:
        margins = {**_DEFAULT_MARGINS, **_sides(node.margins, "margins")}
        return GridSpec(
            nrows,
            ncols,
            figure=fig,
            height_ratios=node.height_ratios,
            width_ratios=node.width_ratios,
            wspace=node.wspace,
            hspace=node.hspace,
            left=margins["left"],
            right=margins["right"],
            top=margins["top"],
            bottom=margins["bottom"],
        )
    if node.margins:
        msg = (
            "nested grids cannot take margins= (matplotlib's nested gridspec has no such "
            "parameter); the parent's cell IS the margin control — shape it, or add spacer "
            "rows/cols"
        )
        raise ValueError(msg)
    return GridSpecFromSubplotSpec(
        nrows,
        ncols,
        subplot_spec=parent_spec,
        height_ratios=node.height_ratios,
        width_ratios=node.width_ratios,
        wspace=node.wspace,
        hspace=node.hspace,
    )


def _declare_scale(ax, axis, scale, declared):
    """Set the x or y scale a cell declares on its new ``ax``, before it is painted.

    ``scale`` is a scale name or a dict of ``Axes.set_xscale`` arguments
    (``{"value": "log", "base": 2}``); None declares nothing. Axes that share an
    axis share its scale, and the ones realised earlier are already painted, so a
    cell that shares one may only repeat the scale an earlier cell declared.
    ``declared`` maps ``(Axes, axis)`` to what was declared.
    """
    if scale is None:
        return
    shared = ax.get_shared_x_axes() if axis == "x" else ax.get_shared_y_axes()
    earlier = [other for other in shared.get_siblings(ax) if other is not ax]
    stated = [declared[other, axis] for other in earlier if (other, axis) in declared]
    if earlier and (not stated or any(other != scale for other in stated)):
        msg = (
            f"{axis}scale={scale!r} on a cell that shares its {axis} axis: declare the scale "
            "on the first cell that has the axis (the others may repeat it, identically); "
            f"declared so far: {stated or 'none'}"
        )
        raise ValueError(msg)
    setter = ax.set_xscale if axis == "x" else ax.set_yscale
    if isinstance(scale, dict):
        setter(**scale)
    else:
        setter(scale)
    declared[ax, axis] = scale


def _paints(content):
    """The painter calls of a cell's content, in order; None when it holds no painter call."""
    if isinstance(content, Paint):
        return [content]
    if isinstance(content, (list, tuple)):
        strangers = [item for item in content if not isinstance(item, Paint)]
        if strangers or not content:
            msg = (
                "a cell's content given as a list is one or more paint(...) calls; got "
                f"{[type(item).__name__ for item in content]}"
            )
            raise TypeError(msg)
        return list(content)
    return None


def _cell_projection(c):
    """The projection of a cell's Axes: the cell's own, else the one its content asks for."""
    if c.projection is None:
        for item in _paints(c.content) or ():
            if item.projection is not None:
                return item.projection
    return c.projection


def _make_calls(ax, calls):
    """Make the ``axes_call`` items of ``calls`` on ``ax`` (an Axes, or a Colorbar), in order."""
    for call in calls or ():
        if not isinstance(call, AxesCall):
            msg = f"axes= and bar_calls= take a list of axes_call(...); got {type(call).__name__}"
            raise TypeError(msg)
        target = ax
        *parts, name = call.method.split(".")
        for part in parts:
            target = getattr(target, part)
        getattr(target, name)(*call.args, **call.kwargs)


def _set_value(setter, value, *, spread=False):
    """Call an Axes setter with a cell's value: a dict is its keyword arguments, and with
    ``spread`` a pair is its two positional arguments; None calls nothing."""
    if value is None:
        return
    if isinstance(value, dict):
        setter(**value)
    elif spread:
        setter(*value)
    else:
        setter(value)


_ENDS = ("left", "right", "bottom", "top", "xmin", "xmax", "ymin", "ymax")


def _open(limit):
    """Whether a limit leaves one end to the data: a pair with a None, or a dict with one end."""
    if limit is None:
        return False
    if isinstance(limit, dict):
        return sum(limit.get(end) is not None for end in _ENDS) == 1
    return any(end is None for end in limit)


def _set_cell_values(ax, c, paints):
    """Put on ``ax`` what the content asks of its cell, then the caller's values.

    A limit with an open end waits until the tree is painted (:class:`_OpenLimits`):
    set now, it would switch the axis' autoscaling off and leave the open end at
    matplotlib's default instead of at the data's.
    """
    for item in paints or ():
        _make_calls(ax, item.axes)
    if not _open(c.xlim):
        _set_value(ax.set_xlim, c.xlim, spread=True)
    if not _open(c.ylim):
        _set_value(ax.set_ylim, c.ylim, spread=True)
    _set_value(ax.set_xticks, c.xticks)
    _set_value(ax.set_yticks, c.yticks)
    _set_value(ax.set_xlabel, c.xlabel)
    _set_value(ax.set_ylabel, c.ylabel)
    _set_value(ax.grid, c.grid)
    _make_calls(ax, c.axes)


def _paint_cell(fig, ax, paints, computed, name):
    """Run a cell's painters in order, then mark the Figure when the content is a
    preview. Rows given as ``on_axes(...)`` are computed on the Axes here, the limits
    and the size of the Axes being final by now; a cell with a ``name`` leaves them in
    ``computed[name]``, in the painters' order."""
    rows = []
    for content in paints:
        data = content.data
        if isinstance(data, OnAxes):
            data = data.helper(ax, data.data, **data.kwargs)
            rows.append(data)
        content.painter(ax, data, **content.kwargs)
    if name and rows:
        computed[name] = rows
    for content in paints:
        if content.preview:
            fig._idd_preview = True  # noqa: SLF001 -- own convention, read by io.save_figure


def _letter_cell(ax, c):
    """The cell's title and its letter, put on once the cell is painted."""
    if c.title:
        ax.set_title(c.title, **(c.title_kwargs or {}))
    if c.letter:
        panel_letter(ax, None, letter=c.letter, **(c.letter_style or {}))


def _realize(node, fig, parent_spec, registry, deferred, declared, computed):
    """Create the tree's Axes and run its painters; queue legends and colour bars.

    ``deferred`` collects the ``(ax, content)`` of every legend and colour-bar
    cell, which :func:`_draw_deferred` draws once the whole tree is painted.
    ``declared`` collects the axis scales the cells declare (:func:`_declare_scale`).
    ``computed`` collects, by cell name, the rows the cell's ``on_axes`` helpers returned.
    """
    gs = _make_gs(node, fig, parent_spec)
    for c in node.cells:
        r, col = c.at
        sub = gs[_as_slice(r), _as_slice(col)]
        content = c.content

        if isinstance(content, Grid):
            _realize(content, fig, sub, registry, deferred, declared, computed)
            continue
        if isinstance(content, Blank):
            continue

        share = {}
        if c.sharex:
            share["sharex"] = registry[c.sharex]
        if c.sharey:
            share["sharey"] = registry[c.sharey]
        ax = fig.add_subplot(sub, projection=_cell_projection(c), **share)
        if c.name:
            registry[c.name] = ax
        _declare_scale(ax, "x", c.xscale, declared)
        _declare_scale(ax, "y", c.yscale, declared)
        paints = _paints(content)
        _set_cell_values(ax, c, paints)

        if _open(c.xlim) or _open(c.ylim):
            late = _OpenLimits(c.xlim if _open(c.xlim) else None, c.ylim if _open(c.ylim) else None)
            deferred.append((ax, late))
        if paints is not None:
            _paint_cell(fig, ax, paints, computed, c.name)
        elif isinstance(content, Label):
            kw = dict(content.kwargs)
            ax.axis("off")
            ax.text(
                0.5,
                0.5,
                content.text,
                ha=kw.pop("ha", "center"),
                va=kw.pop("va", "center"),
                transform=ax.transAxes,
                **kw,
            )
        elif isinstance(content, (Legend, Colorbar)):
            # a colour bar with an inset is drawn in an Axes made inside this one
            # (_draw_deferred), which then shows no frame of its own
            if isinstance(content, Legend) or content.inset is not None:
                ax.axis("off")
            deferred.append((ax, content))

        _letter_cell(ax, c)


def _draw_deferred(fig, deferred):
    """After all painters: set the limits with an open end, then draw the legend and
    colour-bar cells, in tree order."""
    for ax, content in deferred:
        if isinstance(content, _OpenLimits):
            _set_value(ax.set_xlim, content.xlim, spread=True)
            _set_value(ax.set_ylim, content.ylim, spread=True)
    for ax, content in deferred:
        if isinstance(content, _OpenLimits):
            continue
        if isinstance(content, Colorbar):
            cax = ax if content.inset is None else ax.inset_axes(content.inset)
            bar = fig.colorbar(content.mappable, cax=cax, **content.kwargs)
            _make_calls(bar, content.bar_calls)
        elif isinstance(content.handles, tuple):
            handles, labels = content.handles
            ax.legend(handles, labels, **{"loc": "center", **content.kwargs})


def panel_grid(spec, *, figsize, fig=None):
    """Realise a grid tree ``spec`` into a Figure of the exact ``figsize``.

    No auto-layout is applied. Returns the Figure; the caller owns IO. Named
    cells are retrievable afterwards via ``fig.axes_by_name`` (name -> Axes).

    What a named cell's ``on_axes(...)`` helpers computed is kept too, in
    ``fig.rows_by_name``: name -> a list with the rows each helper returned, in the
    order of the cell's painter calls (the rows the painter was handed, not a copy).
    A cell without an ``on_axes`` has no entry. A beeswarm's dots as they were
    placed are ``fig.rows_by_name[name][0]``.

    A cell's ``xscale`` / ``yscale`` (a scale name such as ``"log"``, or a dict of
    ``Axes.set_xscale`` arguments) is set on its Axes before its painters run, and
    so are its limits, ticks, axis labels and grid (see :func:`cell`). They belong
    to the cell, as the projection does: painters draw on the Axes they are given
    and set none of it. Cells that share an axis share its scale; it is declared
    on the first of them.

    A cell whose content is a map (:func:`idd_figures.lib.layouts.maps.map_cell`)
    gets the map projection, the map's extent and aspect and, for a preview, the
    Figure's mark, without the caller naming any of it.
    """
    if fig is None:
        fig = plt.figure(figsize=figsize)
    registry: dict = {}
    deferred: list = []
    computed: dict = {}
    _realize(spec, fig, None, registry, deferred, {}, computed)
    _draw_deferred(fig, deferred)
    fig.axes_by_name = registry  # post-layout annotation needs the named cells back
    fig.rows_by_name = computed  # and what their on_axes helpers computed
    return fig


def grid_span(n, size, space):
    """Inches taken by ``n`` panels of ``size`` inches with ``space`` between them.

    ``space`` is a grid's ``wspace`` / ``hspace``: the gap as a fraction of one
    panel. The size to give a nested grid's cell so that its panels come out
    ``size`` inches each.
    """
    return size * (n + space * (n - 1))


def inch_grid(heights, widths, cells, *, margins_in=None):
    """Realise a figure whose top-level rows and columns are sized in inches.

    ``heights`` (top to bottom) and ``widths`` (left to right) are the sizes of
    the rows and columns that ``cells`` are placed in; a cell holds what any cell
    holds, a nested ``grid`` included. The figure is exactly their sums plus
    ``margins_in`` (``left`` / ``right`` / ``top`` / ``bottom`` inches; the
    defaults are 0.8, 0.25, 0.35 and 0.6). The top-level rows and columns touch:
    a gap is a row or a column of its own, or the spacing inside a nested grid.

    Nothing is measured: content that needs more room than its band or margin
    has (tick labels turned on their side, a second axis above a panel) gets it
    from a larger number here.
    """
    inches = {**_DEFAULT_MARGINS_IN, **_sides(margins_in, "margins_in")}
    fig_w = sum(widths) + inches["left"] + inches["right"]
    fig_h = sum(heights) + inches["top"] + inches["bottom"]
    spec = grid(
        (len(heights), len(widths)),
        cells,
        height_ratios=list(heights),
        width_ratios=list(widths),
        wspace=0.0,
        hspace=0.0,
        margins={
            "left": inches["left"] / fig_w,
            "right": 1 - inches["right"] / fig_w,
            "top": 1 - inches["top"] / fig_h,
            "bottom": inches["bottom"] / fig_h,
        },
    )
    return panel_grid(spec, figsize=(fig_w, fig_h))


def banded_grid(
    body,
    *,
    body_size,
    title=None,
    legend=None,
    colorbar=None,
    title_h=0.5,
    legend_h=0.45,
    colorbar_w=0.6,
    headroom=0.0,
    margins_in=None,
    legend_at="above",
    footroom=0.0,
):
    """``body`` under a title row, with a legend row over or under it, beside a
    colour-bar column.

    ``body`` is a ``grid`` (or one cell's content, such as ``paint(...)``) drawn
    ``body_size = (width, height)`` inches large; a single panel that needs a cell
    property (``xscale``, a name) is ``grid((1, 1), [cell((0, 0), paint(...), ...)])``.
    Each band is optional and is a cell of its own:

    - ``title``: a text, or a ``label(...)`` node; a row ``title_h`` inches tall
      across the figure, named ``"title"``.
    - ``legend``: a ``(handles, labels)`` pair, or a ``legend(...)`` node; a row
      ``legend_h`` inches tall across the figure, named ``"legend"``. A pair is
      drawn on one line without a frame; for several lines pass
      ``legend(pair, ncol=...)`` and a taller ``legend_h``. ``legend_at`` is where
      the row is: ``"above"`` (under the title, over the body) or ``"below"``
      (under the body).
    - ``colorbar``: a mappable, or a ``colorbar(...)`` node; a column
      ``colorbar_w`` inches wide at the right, the bar named ``"colorbar"``. The
      bar is narrow and at the left of the column, over the middle of its height;
      the rest of the column holds its ticks and label.

    ``headroom`` is an empty row of that many inches over the body, for what the
    body draws above its Axes (panel titles, a second x axis): without it that
    content lies in the band above, or in the top margin. ``footroom`` is the same
    under the body, for its tick labels and its x axis label: with a legend below,
    they lie in the legend's row without it (the bottom margin is then under the
    legend).

    The figure is the body plus the bands plus ``margins_in`` (see
    :func:`inch_grid`). Returns the Figure.
    """
    if legend_at not in ("above", "below"):
        msg = f'legend_at is "above" or "below", got {legend_at!r}'
        raise ValueError(msg)
    width, height = body_size
    # Rows over and under the body: (inches, content node or None for an empty row, name)
    above: list = []
    below: list = []
    if title is not None:
        node = title if isinstance(title, Label) else label(title, fontsize="large")
        above.append((title_h, node, "title"))
    if legend is not None:
        node = legend
        if not isinstance(legend, Legend):
            node = Legend(tuple(legend), {"ncol": max(len(legend[1]), 1), "frameon": False})
        (above if legend_at == "above" else below).append((legend_h, node, "legend"))
    if headroom > 0:
        above.append((headroom, None, None))
    if footroom > 0:
        below.insert(0, (footroom, None, None))
    body_row = len(above)
    rows = [*above, (height, None, None), *below]
    widths = [width] if colorbar is None else [width, colorbar_w]
    cells = [
        cell((k, slice(0, len(widths))), node, name=name)
        for k, (_, node, name) in enumerate(rows)
        if node is not None
    ]
    cells.append(cell((body_row, 0), body))
    if colorbar is not None:
        node = colorbar if isinstance(colorbar, Colorbar) else Colorbar(colorbar)
        cells.append(cell((body_row, 1), inset(node, name="colorbar", **_COLORBAR_INSET)))
    return inch_grid([row[0] for row in rows], widths, cells, margins_in=margins_in)


def _share_with(mode, i, j):
    """The name of the panel that panel (i, j) shares an axis with under ``mode``.

    Every panel shares with the first (``True`` / ``"all"``), with the first of
    its row (``"row"``) or with the first of its column (``"col"``); the panel
    that is itself that first one shares with none.
    """
    target = {True: (0, 0), "all": (0, 0), "row": (i, 0), "col": (0, j)}.get(mode)
    if target is None or target == (i, j):
        return None
    return f"{target[0]}_{target[1]}"


def _facet_places(data, *, row, col, row_order, col_order, ncol):
    """The facet grid's shape and each panel's ``(i, j, info)``."""

    def keys(column, order):
        return level_order(data[column], order)

    if row and col:
        rvals, cvals = keys(row, row_order), keys(col, col_order)
        places = [
            (i, j, {row: rv, col: cv}) for i, rv in enumerate(rvals) for j, cv in enumerate(cvals)
        ]
        return (len(rvals), len(cvals)), places
    facet = row or col
    if facet is None:
        msg = "facet_grid needs at least one of row=/col="
        raise ValueError(msg)
    vals = keys(facet, row_order if row else col_order)
    nc = ncol or min(len(vals), 3)
    nr = -(-len(vals) // nc)
    return (nr, nc), [(*divmod(k, nc), {facet: v}) for k, v in enumerate(vals)]


def _facet_title(titles, info):
    """A panel's title: None, the joined values, a function's result, or a mapping's entry."""
    if titles is None or titles is False:
        return None
    key = tuple(info.values())
    if titles is True:
        return " | ".join(str(value) for value in key)
    if callable(titles):
        return titles(info)
    found = titles.get(key)
    return titles.get(key[0]) if found is None and len(key) == 1 else found


def _panel_letters(letters, n, infos=None):
    """One letter for each of ``n`` panels, in the panels' order, from ``letters``.

    None gives no panel a letter. A sequence gives its items in order (a string
    its characters); one with fewer items than there are panels raises, and one
    with more leaves the rest unused. A callable is called with each panel's
    ``info`` (``infos``; a faceted figure has them).
    """
    if letters is None:
        return [None] * n
    if callable(letters):
        if infos is None:
            msg = "letters is a sequence here: these panels have no info to call it with"
            raise TypeError(msg)
        return [letters(info) for info in infos]
    listed = list(letters)
    if len(listed) < n:
        msg = f"letters has {len(listed)} items for {n} panels"
        raise ValueError(msg)
    return listed[:n]


def _outer_labels(axes, places, *, sharex, sharey, tick_labels, xlabel, ylabel):
    """Keep tick labels and axis labels to the outer panels, as the options ask."""
    last_in_column: dict = {}
    for i, j, _ in places:
        last_in_column[j] = max(i, last_in_column.get(j, i))
    for i, j, _ in places:
        ax = axes[f"{i}_{j}"]
        bottom, first = i == last_in_column[j], j == 0
        if tick_labels == "outer":
            if sharex in (True, "all", "col") and not bottom:
                ax.tick_params(labelbottom=False)
            if sharey in (True, "all", "row") and not first:
                ax.tick_params(labelleft=False)
        if xlabel is not None:
            ax.set_xlabel(xlabel if bottom else "")
        if ylabel is not None:
            ax.set_ylabel(ylabel if first else "")


def _facet_content(painter, rows, kwargs):
    """A facet panel's content: one painter call, or the calls of a list of layers.

    A layer is ``(painter, kwargs)`` or ``(painter, kwargs, data)``, as in
    :func:`idd_figures.lib.painters.layers.layers_panel`: without ``data`` it is
    painted with the panel's rows; ``data`` is a frame, a function of the panel's
    rows, or ``on_axes(helper, ...)`` (whose rows are the panel's when it names none).
    """
    if callable(painter):
        return paint(painter, rows, **kwargs)
    if kwargs:
        msg = "panel_kwargs goes with one painter; with a list of layers each layer has its own"
        raise ValueError(msg)
    paints = []
    for layer in painter:
        if len(layer) == 2:
            (drawer, options), data = layer, rows
        elif len(layer) == 3:
            drawer, options, data = layer
            if isinstance(data, OnAxes):
                data = OnAxes(data.helper, rows if data.data is None else data.data, data.kwargs)
            elif callable(data):
                data = data(rows)
        else:
            msg = f"a layer is (painter, kwargs) or (painter, kwargs, data); got {len(layer)} items"
            raise ValueError(msg)
        paints.append(paint(drawer, data, **options))
    return paints


def facet_grid(
    data,
    painter,
    *,
    row=None,
    col=None,
    sharex=False,
    sharey=False,
    ncol=None,
    panel_kwargs=None,
    titles=None,
    title_style=None,
    figsize=None,
    margins=None,
    wspace=0.25,
    hspace=0.35,
    suptitle=None,
    projection=None,
    row_order=None,
    col_order=None,
    tick_labels="all",
    xlabel=None,
    ylabel=None,
    panel=None,
    margins_in=None,
    title=None,
    legend=None,
    colorbar=None,
    title_h=0.5,
    legend_h=0.45,
    colorbar_w=0.6,
    panel_title_h=0.3,
    xscale=None,
    yscale=None,
    xlim=None,
    ylim=None,
    xticks=None,
    yticks=None,
    grid=None,
    axes=None,
    legend_at="above",
    footroom=0.0,
    letters=None,
    letter_style=None,
):
    """Facet ``painter`` over the unique values of ``row`` and/or ``col``.

    ``painter`` is one painter, called with each panel's rows and ``panel_kwargs``,
    or a list of layers painted in order on each panel: ``(painter, kwargs)`` with
    the panel's rows, or ``(painter, kwargs, data)`` with a frame, a function of the
    panel's rows, or ``on_axes(helper, ...)`` for rows computed on the panel's Axes.

    With both ``row`` and ``col`` set, builds a ``len(row) x len(col)`` grid; with
    one set, wraps small-multiples into ``ncol`` columns. The facets are the
    column's values where they first appear in the rows, or ``row_order`` /
    ``col_order`` as listed (a listed value gets its panel, an unlisted one none). ``panel_kwargs`` is a dict or a
    callable ``info -> dict`` (where ``info`` is the ``{dim: value}`` for that
    cell). ``titles`` is None (no panel titles), ``True`` (the panel's values
    joined by `` | ``), a callable ``info -> str``, or a mapping from the value
    (or the tuple of values) to a title; ``title_style`` (fontsize, fontweight,
    pad, ...) styles every panel title. The panels are named ``"{i}_{j}"`` in
    ``fig.axes_by_name``.

    ``letters`` gives the panels their letters (see :func:`cell`): a sequence
    taken in the panels' order, row by row (``"abcd"`` or ``["A", "B", "C"]``;
    fewer letters than panels raises), or a callable ``info -> str``.
    ``letter_style`` places and styles every one of them.

    ``sharex`` / ``sharey`` are ``False``, ``True`` (every panel shares with the
    first), ``"row"`` (the panels of a row share) or ``"col"`` (the panels of a
    column). With ``tick_labels="outer"`` an axis shared along a row or a column
    shows its tick labels on the outer panel only (the default ``"all"`` leaves
    every panel's). ``xlabel`` is put under the bottom panel of each column and
    ``ylabel`` beside the first panel of each row; the other panels then have no
    label on that axis. ``projection`` (stock name or a
    projection object, e.g. a cartopy CRS) is applied to EVERY cell: required
    for facets of maps/ternaries, incompatible with axis sharing. ``xscale`` /
    ``yscale`` (a scale name such as ``"log"``, or a dict of ``Axes.set_xscale``
    arguments) is every panel's axis scale, set before its painter runs; a
    callable ``info -> scale`` gives each panel its own (None leaves that
    panel's scale as it is, linear). Panels that share an axis share its scale.
    ``xlim`` / ``ylim``, ``xticks`` / ``yticks``, ``grid`` and ``axes`` are every
    panel's values as :func:`cell` takes them, or a callable ``info -> value``.

    Size. By default the figure is ``figsize`` ((12, 8) when None) with
    ``margins`` in figure fractions. With ``panel=(width, height)`` every panel
    is that many inches and the figure is what the panels, their spacing, the
    bands and ``margins_in`` (inches) add up to. ``title`` (a figure title row),
    ``legend`` (a legend row) and ``colorbar`` (a colour-bar column) are bands of
    ``title_h`` / ``legend_h`` / ``colorbar_w`` inches, each a cell of its own;
    see :func:`banded_grid` for what they take, ``legend_at`` (the legend row
    over or under the panels) and ``footroom`` (room under the panels for their
    tick labels and axis label, over a legend below) included. Under a title or legend band,
    panels that have titles get ``panel_title_h`` inches of room for them (as
    ``map_facet`` reserves it), so the titles do not lie in the band. With a
    band or ``margins_in`` but no ``panel``, the figure stays ``figsize`` and
    the panels fill what the bands and margins leave. ``suptitle`` is matplotlib's own, placed by
    matplotlib over the figure rather than in a band. Returns the Figure.
    """
    from idd_figures.lib.frames import panel_slice

    if projection is not None and (sharex or sharey):
        msg = "sharex/sharey are not supported with projection= (projected axes cannot share plain ones)"
        raise ValueError(msg)
    for name, mode in (("sharex", sharex), ("sharey", sharey)):
        if mode not in (False, True, "all", "none", "row", "col"):
            msg = f"{name} must be False, True, 'row' or 'col'; got {mode!r}"
            raise ValueError(msg)
    if tick_labels not in ("all", "outer"):
        msg = f"tick_labels must be 'all' or 'outer', got {tick_labels!r}"
        raise ValueError(msg)

    def pk(info):
        if panel_kwargs is None:
            return {}
        return panel_kwargs(info) if callable(panel_kwargs) else dict(panel_kwargs)

    def scale(given, info):
        return given(info) if callable(given) else given

    shape, places = _facet_places(
        data, row=row, col=col, row_order=row_order, col_order=col_order, ncol=ncol
    )
    lettered = _panel_letters(letters, len(places), [info for _, _, info in places])
    cells = [
        cell(
            (i, j),
            _facet_content(painter, panel_slice(data, info), pk(info)),
            name=f"{i}_{j}",
            projection=projection,
            sharex=_share_with(sharex, i, j),
            sharey=_share_with(sharey, i, j),
            title=_facet_title(titles, info),
            title_kwargs=title_style,
            letter=letter,
            letter_style=letter_style,
            xscale=scale(xscale, info),
            yscale=scale(yscale, info),
            xlim=scale(xlim, info),
            ylim=scale(ylim, info),
            xticks=scale(xticks, info),
            yticks=scale(yticks, info),
            grid=scale(grid, info),
            axes=scale(axes, info),
        )
        for (i, j, info), letter in zip(places, lettered, strict=True)
    ]

    bands = {"title": title, "legend": legend, "colorbar": colorbar}
    if panel is None and margins_in is None and not any(v is not None for v in bands.values()):
        if footroom:
            msg = "footroom is room in inches: it goes with panel=, margins_in= or a band"
            raise ValueError(msg)
        spec = Grid(shape=shape, cells=cells, margins=margins, wspace=wspace, hspace=hspace)
        fig = panel_grid(spec, figsize=figsize or (12, 8))
    else:
        if margins is not None:
            msg = (
                "margins is in figure fractions; with panel=, margins_in= or a title / "
                "legend / colorbar band the margins are margins_in= (inches)"
            )
            raise ValueError(msg)
        if panel is not None and figsize is not None:
            msg = "give panel= (one panel's inches) or figsize= (the whole figure), not both"
            raise ValueError(msg)
        above = title is not None or (legend is not None and legend_at == "above")
        headroom = panel_title_h if above and titles not in (None, False) else 0.0
        if panel is not None:
            body_size = (
                grid_span(shape[1], panel[0], wspace),
                grid_span(shape[0], panel[1], hspace),
            )
        else:
            inches = {**_DEFAULT_MARGINS_IN, **_sides(margins_in, "margins_in")}
            width, height = figsize or (12, 8)
            body_size = (
                width
                - inches["left"]
                - inches["right"]
                - (colorbar_w if colorbar is not None else 0),
                height
                - inches["top"]
                - inches["bottom"]
                - (title_h if title is not None else 0)
                - (legend_h if legend is not None else 0)
                - headroom
                - footroom,
            )
        fig = banded_grid(
            Grid(shape=shape, cells=cells, wspace=wspace, hspace=hspace),
            body_size=body_size,
            title_h=title_h,
            legend_h=legend_h,
            colorbar_w=colorbar_w,
            headroom=headroom,
            margins_in=margins_in,
            legend_at=legend_at,
            footroom=footroom,
            **bands,
        )
    _outer_labels(
        fig.axes_by_name,
        places,
        sharex=sharex,
        sharey=sharey,
        tick_labels=tick_labels,
        xlabel=xlabel,
        ylabel=ylabel,
    )
    if suptitle:
        fig.suptitle(suptitle)
    return fig


def pair_grid(
    data,
    *,
    columns,
    labels=None,
    panel=(2.2, 2.2),
    scatter_kwargs=None,
    histogram_kwargs=None,
    bins_kwargs=None,
    wspace=0.08,
    hspace=0.08,
    title=None,
    title_h=0.5,
    margins_in=None,
    letters=None,
    letter_style=None,
):
    """Every pair of ``columns`` as a scatter, each column's histogram on the diagonal.

    The panel in row i and column j has ``columns[j]`` on x and ``columns[i]`` on
    y (:func:`painters.scatter.scatter_panel`); the diagonal is the column's
    histogram (:func:`painters.histogram.histogram_panel` of the bins that
    :func:`helpers.histogram.histogram_bins` counts). ``scatter_kwargs`` and
    ``histogram_kwargs`` go to the two painters, over dots of size 6 at half
    opacity; ``bins_kwargs`` goes to the binning, over 20 bins. This function is
    a figure made from a frame in one call, so it runs the binning that a caller
    of ``panel_grid`` would run itself. The panels of a column share x, and the scatters of a
    row share y. Tick labels and axis labels (``labels[column]``, else the
    column's name) are on the bottom row and the first column only; a histogram
    has no y ticks, its height being a count, not the row's variable.

    Each panel is ``panel`` inches; the figure is the panels, their spacing, the
    ``title`` band (see :func:`banded_grid`) and ``margins_in``. The panels are
    named ``"{i}_{j}"``. ``letters`` is a sequence of the panels' letters, row by
    row, and ``letter_style`` places and styles them (see :func:`cell`). Returns
    the Figure.
    """
    from idd_figures.lib.helpers.histogram import histogram_bins
    from idd_figures.lib.painters.histogram import histogram_panel
    from idd_figures.lib.painters.scatter import scatter_panel

    names = list(columns)
    text = {**{name: name for name in names}, **(labels or {})}
    n = len(names)
    dots = {"s_default": 6, "alpha": 0.5, **(scatter_kwargs or {})}
    binning = {"bins": 20, **(bins_kwargs or {})}
    bars = dict(histogram_kwargs or {})
    lettered = iter(_panel_letters(letters, n * n))
    cells = []
    for i, y_name in enumerate(names):
        y_anchor = f"{i}_{1 if i == 0 else 0}"  # the row's first scatter
        for j, x_name in enumerate(names):
            name = f"{i}_{j}"
            if i == j:
                counted = histogram_bins(data, value=x_name, **binning)
                content, sharey = paint(histogram_panel, counted, **bars), None
            else:
                content = paint(scatter_panel, data, x=x_name, y=y_name, **dots)
                sharey = None if name == y_anchor else y_anchor
            cells.append(
                cell(
                    (i, j),
                    content,
                    name=name,
                    sharex=None if i == 0 else f"0_{j}",
                    sharey=sharey,
                    letter=next(lettered),
                    letter_style=letter_style,
                )
            )
    fig = banded_grid(
        grid((n, n), cells, wspace=wspace, hspace=hspace),
        body_size=(grid_span(n, panel[0], wspace), grid_span(n, panel[1], hspace)),
        title=title,
        title_h=title_h,
        margins_in=margins_in,
    )
    for i, y_name in enumerate(names):
        for j, x_name in enumerate(names):
            ax = fig.axes_by_name[f"{i}_{j}"]
            bottom, first = i == n - 1, j == 0
            ax.set_xlabel(text[x_name] if bottom else "")
            ax.set_ylabel(text[y_name] if first else "")
            ax.tick_params(labelbottom=bottom, labelleft=first and i != j)
            if i == j:
                ax.set_yticks([])
    return fig
