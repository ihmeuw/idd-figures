"""Helpers: the math a painter needs before it can draw.

A helper returns values and draws nothing. Each one's docstring states the same
four things: what it does, what it takes, what it returns, and where it is
recommended. The recommendation is the first of caller and layout that has what
the helper takes: the caller has the rows and its own choices, the layout has
the Figure and the Axes. A helper that takes rows is recommended in the caller;
one that takes the Axes is recommended in the layout's cell
(``layouts.grids.on_axes``). Nothing fails when a helper is run by the other of
the two. No helper is run by a painter: a painter does no math (``ROLES.md``).

The helpers of the map painters predate this package and live beside it:
:mod:`idd_figures.lib.bins`, :mod:`idd_figures.lib.colors` and
:mod:`idd_figures.lib.layouts.geometry`.
"""
