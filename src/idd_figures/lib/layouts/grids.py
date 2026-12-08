"""GridSpec-based figure layouts: a recursive ``panel_grid`` + ``facet_grid``.

A figure is a tree of GridSpecs. Every position is explicit: we NEVER call
``tight_layout`` / ``constrained_layout``, and saving uses ``bbox_inches=None``
(see :mod:`idd_figures.lib.io`). A cell holds a painter call, a nested grid, or a
reserved slot (label / legend / colorbar / blank). Nesting uses
``GridSpecFromSubplotSpec``. A map is a painter call like any other, built with
``layouts.maps.map_cell`` (that module imports the geo stack; this one does not).

Build a tree with the small constructors (``grid``, ``cell``, ``paint``,
``label``, ``legend``, ``colorbar``, ``blank``, ``inset``) and realise it with
``panel_grid(spec, figsize=...)``. ``facet_grid`` is sugar that generates the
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

__all__ = [
    "banded_grid",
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
class Paint:
    painter: Callable
    data: Any
    kwargs: dict = field(default_factory=dict)
    # What the content asks of its cell, for content that is not drawn on a plain Axes
    # (a map: ``layouts.maps.map_cell``). The grid applies all three, so the caller of a
    # grid says nothing more for such a cell.
    projection: Any = None  # the Axes' projection, when the cell itself names none
    aspect: Any = None  # set on the Axes after the painter, inside the cell (adjustable="box")
    preview: bool = False  # marks the Figure: ``io.save_figure`` names the file ``*_preview``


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


@dataclass
class Blank:
    pass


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
    # A scale name ("log") or a dict of Axes.set_xscale arguments. The layout sets it when
    # the Axes is created, before the cell is painted: a painter never sets a scale.
    xscale: Any = None
    yscale: Any = None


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
    return Cell(at=at, content=content, **kw)


def paint(painter, data, **kwargs):
    return Paint(painter, data, kwargs)


def label(text, **kw):
    return Label(text, kw)


def legend(handles=None, **kw):
    return Legend(handles, kw)


def colorbar(mappable, **kw):
    return Colorbar(mappable, kw)


def blank():
    return Blank()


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


def _cell_projection(c):
    """The projection of a cell's Axes: the cell's own, else the one its content asks for."""
    if c.projection is None and isinstance(c.content, Paint):
        return c.content.projection
    return c.projection


def _paint_cell(fig, ax, content):
    """Run a cell's painter, then give the cell what its content asks for besides: its
    aspect (after the painter, because a geopandas plot resets an Axes' aspect) and the
    Figure's preview mark."""
    content.painter(ax, content.data, **content.kwargs)
    if content.aspect is not None:
        ax.set_aspect(content.aspect, adjustable="box")
    if content.preview:
        fig._idd_preview = True  # noqa: SLF001 -- own convention, read by io.save_figure


def _realize(node, fig, parent_spec, registry, deferred, declared):
    """Create the tree's Axes and run its painters; queue legends and colour bars.

    ``deferred`` collects the ``(ax, content)`` of every legend and colour-bar
    cell, which :func:`_draw_deferred` draws once the whole tree is painted.
    ``declared`` collects the axis scales the cells declare (:func:`_declare_scale`).
    """
    gs = _make_gs(node, fig, parent_spec)
    for c in node.cells:
        r, col = c.at
        sub = gs[_as_slice(r), _as_slice(col)]
        content = c.content

        if isinstance(content, Grid):
            _realize(content, fig, sub, registry, deferred, declared)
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

        if isinstance(content, Paint):
            _paint_cell(fig, ax, content)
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
        elif isinstance(content, Legend):
            ax.axis("off")
            deferred.append((ax, content))
        elif isinstance(content, Colorbar):
            deferred.append((ax, content))

        if c.title:
            ax.set_title(c.title, **(c.title_kwargs or {}))


def _draw_deferred(fig, deferred):
    """Draw the legend and colour-bar cells, in tree order, after all painters."""
    for ax, content in deferred:
        if isinstance(content, Colorbar):
            fig.colorbar(content.mappable, cax=ax, **content.kwargs)
        elif isinstance(content.handles, tuple):
            handles, labels = content.handles
            ax.legend(handles, labels, **{"loc": "center", **content.kwargs})


def panel_grid(spec, *, figsize, fig=None):
    """Realise a grid tree ``spec`` into a Figure of the exact ``figsize``.

    No auto-layout is applied. Returns the Figure; the caller owns IO. Named
    cells are retrievable afterwards via ``fig.axes_by_name`` (name -> Axes).

    A cell's ``xscale`` / ``yscale`` (a scale name such as ``"log"``, or a dict of
    ``Axes.set_xscale`` arguments) is set on its Axes before its painter runs.
    The scale belongs to the cell, as the projection does: painters draw on the
    Axes they are given and do not set it. Cells that share an axis share its
    scale; it is declared on the first of them.

    A cell whose content is a map (:func:`idd_figures.lib.layouts.maps.map_cell`)
    gets the map projection, keeps the map's shape inside the cell and, for a
    preview, marks the Figure, without the caller naming any of it.
    """
    if fig is None:
        fig = plt.figure(figsize=figsize)
    registry: dict = {}
    deferred: list = []
    _realize(spec, fig, None, registry, deferred, {})
    _draw_deferred(fig, deferred)
    fig.axes_by_name = registry  # post-layout annotation needs the named cells back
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
):
    """``body`` under a title row and a legend row, beside a colour-bar column.

    ``body`` is a ``grid`` (or one cell's content, such as ``paint(...)``) drawn
    ``body_size = (width, height)`` inches large; a single panel that needs a cell
    property (``xscale``, a name) is ``grid((1, 1), [cell((0, 0), paint(...), ...)])``.
    Each band is optional and is a cell of its own:

    - ``title``: a text, or a ``label(...)`` node; a row ``title_h`` inches tall
      across the figure, named ``"title"``.
    - ``legend``: a ``(handles, labels)`` pair, or a ``legend(...)`` node; a row
      ``legend_h`` inches tall under the title, named ``"legend"``. A pair is
      drawn on one line without a frame; for several lines pass
      ``legend(pair, ncol=...)`` and a taller ``legend_h``.
    - ``colorbar``: a mappable, or a ``colorbar(...)`` node; a column
      ``colorbar_w`` inches wide at the right, the bar named ``"colorbar"``. The
      bar is narrow and at the left of the column, over the middle of its height;
      the rest of the column holds its ticks and label.

    ``headroom`` is an empty row of that many inches over the body, for what the
    body draws above its Axes (panel titles, a second x axis): without it that
    content lies in the band above, or in the top margin.

    The figure is the body plus the bands plus ``margins_in`` (see
    :func:`inch_grid`). Returns the Figure.
    """
    width, height = body_size
    rows: list = []  # (inches, content node or None for an empty row, cell name)
    if title is not None:
        node = title if isinstance(title, Label) else label(title, fontsize="large")
        rows.append((title_h, node, "title"))
    if legend is not None:
        node = legend
        if not isinstance(legend, Legend):
            node = Legend(tuple(legend), {"ncol": max(len(legend[1]), 1), "frameon": False})
        rows.append((legend_h, node, "legend"))
    if headroom > 0:
        rows.append((headroom, None, None))
    widths = [width] if colorbar is None else [width, colorbar_w]
    cells = [
        cell((k, slice(0, len(widths))), node, name=name)
        for k, (_, node, name) in enumerate(rows)
        if node is not None
    ]
    cells.append(cell((len(rows), 0), body))
    if colorbar is not None:
        node = colorbar if isinstance(colorbar, Colorbar) else Colorbar(colorbar)
        cells.append(cell((len(rows), 1), inset(node, name="colorbar", **_COLORBAR_INSET)))
    return inch_grid([*(row[0] for row in rows), height], widths, cells, margins_in=margins_in)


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
):
    """Facet ``painter`` over the unique values of ``row`` and/or ``col``.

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

    ``sharex`` / ``sharey`` are ``False``, ``True`` (every panel shares with the
    first), ``"row"`` (the panels of a row share) or ``"col"`` (the panels of a
    column). With ``tick_labels="outer"`` an axis shared along a row or a column
    shows its tick labels on the outer panel only (the default ``"all"`` leaves
    every panel's). ``xlabel`` is put under the bottom panel of each column and
    ``ylabel`` beside the first panel of each row; the other panels then have no
    label on that axis, whatever the painter set. ``projection`` (stock name or a
    projection object, e.g. a cartopy CRS) is applied to EVERY cell: required
    for facets of maps/ternaries, incompatible with axis sharing. ``xscale`` /
    ``yscale`` (a scale name such as ``"log"``, or a dict of ``Axes.set_xscale``
    arguments) is every panel's axis scale, set before its painter runs; a
    callable ``info -> scale`` gives each panel its own (None leaves that
    panel's scale as it is, linear). Panels that share an axis share its scale.

    Size. By default the figure is ``figsize`` ((12, 8) when None) with
    ``margins`` in figure fractions. With ``panel=(width, height)`` every panel
    is that many inches and the figure is what the panels, their spacing, the
    bands and ``margins_in`` (inches) add up to. ``title`` (a figure title row),
    ``legend`` (a legend row) and ``colorbar`` (a colour-bar column) are bands of
    ``title_h`` / ``legend_h`` / ``colorbar_w`` inches, each a cell of its own;
    see :func:`banded_grid` for what they take. Under a title or legend band,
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
    cells = [
        cell(
            (i, j),
            paint(painter, panel_slice(data, info), **pk(info)),
            name=f"{i}_{j}",
            projection=projection,
            sharex=_share_with(sharex, i, j),
            sharey=_share_with(sharey, i, j),
            title=_facet_title(titles, info),
            title_kwargs=title_style,
            xscale=scale(xscale, info),
            yscale=scale(yscale, info),
        )
        for i, j, info in places
    ]

    bands = {"title": title, "legend": legend, "colorbar": colorbar}
    if panel is None and margins_in is None and not any(v is not None for v in bands.values()):
        spec = grid(shape, cells, margins=margins, wspace=wspace, hspace=hspace)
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
        above = title is not None or legend is not None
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
                - headroom,
            )
        fig = banded_grid(
            grid(shape, cells, wspace=wspace, hspace=hspace),
            body_size=body_size,
            title_h=title_h,
            legend_h=legend_h,
            colorbar_w=colorbar_w,
            headroom=headroom,
            margins_in=margins_in,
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
    wspace=0.08,
    hspace=0.08,
    title=None,
    title_h=0.5,
    margins_in=None,
):
    """Every pair of ``columns`` as a scatter, each column's histogram on the diagonal.

    The panel in row i and column j has ``columns[j]`` on x and ``columns[i]`` on
    y (:func:`painters.scatter.scatter_panel`); the diagonal is the column's
    histogram (:func:`painters.histogram.histogram_panel`). ``scatter_kwargs``
    and ``histogram_kwargs`` go to the two painters, over dots of size 6 at half
    opacity and 20 bins. The panels of a column share x, and the scatters of a
    row share y. Tick labels and axis labels (``labels[column]``, else the
    column's name) are on the bottom row and the first column only; a histogram
    has no y ticks, its height being a count, not the row's variable.

    Each panel is ``panel`` inches; the figure is the panels, their spacing, the
    ``title`` band (see :func:`banded_grid`) and ``margins_in``. The panels are
    named ``"{i}_{j}"``. Returns the Figure.
    """
    from idd_figures.lib.painters.histogram import histogram_panel
    from idd_figures.lib.painters.scatter import scatter_panel

    names = list(columns)
    text = {**{name: name for name in names}, **(labels or {})}
    n = len(names)
    dots = {"s_default": 6, "alpha": 0.5, **(scatter_kwargs or {})}
    bars = {"bins": 20, **(histogram_kwargs or {})}
    cells = []
    for i, y_name in enumerate(names):
        y_anchor = f"{i}_{1 if i == 0 else 0}"  # the row's first scatter
        for j, x_name in enumerate(names):
            name = f"{i}_{j}"
            if i == j:
                content, sharey = paint(histogram_panel, data, value=x_name, **bars), None
            else:
                content = paint(scatter_panel, data, x=x_name, y=y_name, **dots)
                sharey = None if name == y_anchor else y_anchor
            cells.append(
                cell((i, j), content, name=name, sharex=None if i == 0 else f"0_{j}", sharey=sharey)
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
