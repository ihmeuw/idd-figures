"""Layouts: make the Figure and every Axes, at two levels.

The grid sizes the figure, places each Axes and splits rows into panels. The cell puts the
caller's values on its Axes (limits, ticks, labels, grid), runs the math that needs the
Axes and runs the cell's painters in order (``grids.cell``; ``ROLES.md``).
"""
