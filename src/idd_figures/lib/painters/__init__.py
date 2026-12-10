"""Painters: each is handed an Axes and rows of data, adds marks and returns the Axes.

No Figure, no IO, and nothing set on the Axes (labels, ticks, limits, scale): those are
values the caller gives the layout's cell. ``ROLES.md`` lists each painter with the math it
needs, its helper, the rows it takes and what its Axes needs.
"""
