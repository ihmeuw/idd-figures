# idd_figures: the package

This folder is what a repo gets when it installs idd-figures. Where a line below says "in
the source repo", the file it names is not installed with the package.

## What is here

- `lib/`: the figure library: painters, layouts, helpers and the modules they share.
  Guide: `lib/CLAUDE.md`.
- The beeswarm: four modules at this level and `_c/beeswarm_core.c`. Guide: the next
  section.
- `constants.py`: default styling values, relative path fragments and enums.
- `paths.py`: `load_paths`, for a script or notebook that needs an absolute,
  machine-specific path. The library usually receives its data through caller-supplied
  callbacks, so most code needs none.

## The beeswarm

The placement of a beeswarm's dots, kept apart from drawing them.

- `beeswarm_core.py`: the layout engines, in a dimensionless space where the collision
  diameter is 1. `layout` takes anchors in data units and the diameter in category-axis
  and value-axis units, runs an engine and converts back. `find_optimal_size` searches for
  the largest diameter whose layout is valid and fits. Nothing in it knows about pixels,
  figures, axes or markers. `Gravity` holds the parameters of the gravity layout, which
  adds a density term to the step cost; its strength is `g`, and `g = 0` is exactly what
  the code calls "phi+drop".
- `beeswarm_shapes.py`: the one collision contract. Given the value-axis separations to
  the marks already placed, a shape returns the forbidden offset intervals. `CircleShape`
  is closed form. `PolygonShape` is exact for a convex mark; a non-convex mark is packed
  by its hull, or by convex pieces with `mode="decompose"`.
- `idd_beeswarm.py`: the matplotlib wrapper. It turns a scatter size into a collision
  diameter in pixels, then into the core's units, and converts the chosen diameter back.
  The layout is computed for the Axes as it is at call time: resizing the figure,
  `tight_layout` or `bbox_inches="tight"` afterwards invalidates the packing.
- `beeswarm_c.py` and `_c/beeswarm_core.c`: an optional C kernel behind ctypes, with the
  same dimensionless inputs and tie-break rule as the Python engines. `build()` compiles
  it with gcc; the compiled library is not in git. `layout(..., backend="auto")` uses the
  kernel when it is available and the configuration has a C engine, and Python otherwise;
  `backend="c"` raises instead of falling back; `backend="python"` always runs Python.

### Compiling the C kernel

An install of idd-figures has the C source and no compiled library: nothing compiles it
when the package is installed, and `backend="auto"` runs Python, with no message, until it
is built. `idd_figures.beeswarm_core.has_fast_backend()` says whether the kernel will be
used.

The build needs gcc on `PATH`. `idd_figures.beeswarm_c.compiler()` returns the gcc that
would be run, or None when there is none; `gcc --version` in the shell is the same check.
With a compiler, the build is one command, run with the environment's Python:

```
python -c "import idd_figures.beeswarm_c as c; print(c.compiler()); print(c.build())"
```

It prints the compiler and the path of the library it wrote, `_c/libbeeswarm_core.so`
beside the C source, inside the installed package: that folder has to be writable. Without
a compiler `build()` raises a RuntimeError that says so and runs nothing; the Python
engines give the same layouts, more slowly. A library older than its C source does not
count as available: after an update that changes the C source, the build is run again.

In a figure a beeswarm has no painter of its own: `lib/helpers/beeswarm.py` computes the
positions on the Axes, through the layout's `on_axes`, and the scatter painter draws the
dots.

More, in the source repo: `tests/test_beeswarm_c.py` compares the C kernel with the Python
engines; `.claude/BEESWARM_EXTRACTION_RECORD.md` and `.claude/BEESWARM_GRAVITY_RECORD.md`
hold the study behind the four modules and the design of `Gravity`.
