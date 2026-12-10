"""The rule "a painter does no math", checked on the painters' source.

A painter is handed an Axes and rows, adds marks and returns. Its code holds no
arithmetic operator and no call that reduces or reorders numbers: a value a mark
needs is a column or an argument it is handed (ROLES.md, "The rule"). This test
reads every module of ``idd_figures.lib.painters`` and fails on the first such
expression, so the rule does not depend on a reader noticing one.

The ``plot_*`` figure functions that live in the painter modules are callers:
they run helpers, which is where the math is, and are not checked.
"""

import ast
import pathlib

import pytest

from idd_figures.lib import painters

_ARITHMETIC = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.MatMult)
# Calls that compute, reduce or reorder numbers, whatever they are called on.
_NUMERIC = frozenset(
    {
        "abs", "absolute", "add", "agg", "aggregate", "arange", "arctan2", "argmax", "argmin",
        "argsort", "around", "ceil", "clip", "cos", "cumcount", "cumprod", "cumsum", "deg2rad",
        "degrees", "diff", "divide", "divmod", "dot", "exp", "floor", "hypot", "interp",
        "lexsort", "linspace", "log", "log10", "log2", "max", "mean", "median", "min", "mod",
        "multiply", "nanmax", "nanmean", "nanmin", "nansum", "percentile", "pivot",
        "pivot_table", "power", "prod", "quantile", "rad2deg", "radians", "rank", "rint",
        "round", "sin", "sort", "sort_values", "sorted", "sqrt", "square", "std", "subtract",
        "sum", "tan", "trunc", "var",
    }
)  # fmt: skip
_MODULES = sorted(pathlib.Path(painters.__file__).parent.glob("*.py"))


def _math_in(source):
    """``(line, what)`` of every arithmetic expression in painter code, in line order."""
    tree = ast.parse(source)
    callers: set[int] = set()  # the lines of the plot_* figure functions
    for top in tree.body:
        if isinstance(top, ast.FunctionDef) and top.name.startswith("plot_"):
            callers.update(range(top.lineno, (top.end_lineno or top.lineno) + 1))
    found: set[tuple[int, str]] = set()
    for node in ast.walk(tree):
        line = getattr(node, "lineno", None)
        if line is None or line in callers:
            continue
        if isinstance(node, ast.BinOp) and isinstance(node.op, _ARITHMETIC):
            found.add((line, type(node.op).__name__))
        elif isinstance(node, ast.AugAssign):
            found.add((line, "AugAssign"))
        elif (
            isinstance(node, ast.UnaryOp)
            and isinstance(node.op, ast.USub)
            and not isinstance(node.operand, ast.Constant)  # -4 is a number, -pad is a sum
        ):
            found.add((line, "negation"))
        elif isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", None))
            if name in _NUMERIC:
                found.add((line, f"{name}()"))
    return sorted(found)


def test_there_are_painter_modules_to_check():
    assert {"annotations.py", "bars.py", "heatmap.py", "lines.py", "pies.py"} <= {
        path.name for path in _MODULES
    }


@pytest.mark.parametrize("path", _MODULES, ids=lambda path: path.name)
def test_a_painter_module_holds_no_arithmetic(path):
    found = [f"{path.name}:{line}: {what}" for line, what in _math_in(path.read_text())]
    assert not found, (
        "math in painter code (a painter does no math: hand it the value from a helper, "
        "the caller or the cell): " + "; ".join(found)
    )


@pytest.mark.parametrize(
    ("code", "what"),
    [
        ("def painter(ax, x0, x1):\n    ax.text((x0 + x1) / 2, 0, 't')\n", ["Add", "Div"]),
        ("def painter(ax, pad):\n    ax.annotate('t', (0, 0), xytext=(-pad, pad))\n", ["negation"]),
        ("def painter(ax, z):\n    z += 1\n", ["AugAssign"]),
        ("def painter(ax, df):\n    ax.axhline(df['v'].mean())\n", ["mean()"]),
        ("def painter(ax, rows):\n    ax.plot(sorted(rows))\n", ["sorted()"]),
        ("def painter(ax, s):\n    ax.scatter(0, 0, s=np.square(s))\n", ["square()"]),
        ("def painter(ax, n):\n    return [None] * n\n", ["Mult"]),
    ],
)
def test_the_check_sees_each_kind_of_math(code, what):
    assert [name for _, name in _math_in(code)] == what


def test_the_check_passes_handed_values_comparisons_and_the_figure_functions():
    handed = (
        "def painter(ax, df, *, zorder=None):\n"
        "    level = {} if zorder is None else {'zorder': zorder}\n"
        "    keep = df[df['value'] >= 0]\n"
        "    ax.scatter(keep['x'], keep['y'], s=keep['s'], **level)\n"
        "    ax.annotate('t', (0, 0), xytext=(-4, 4))\n"
        "    return ax\n"
    )
    assert _math_in(handed) == []
    caller = "def plot_thing(df):\n    return df.assign(total=df['a'] + df['b'])\n"
    assert _math_in(caller) == []  # a figure function is a caller: the math may be its own
