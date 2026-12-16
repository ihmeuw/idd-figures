"""Unit tests for how the C kernel is built: the compiler check and the gcc command.

Apart from ``tests/test_beeswarm_c.py``, which needs gcc and is skipped without
it: these run on a machine with no compiler, and compile nothing.
"""

import pytest

from idd_figures import beeswarm_c


def test_compiler_is_the_gcc_on_the_path_or_none(monkeypatch):
    asked = []

    def which(name):
        asked.append(name)
        return "/somewhere/bin/gcc"

    monkeypatch.setattr(beeswarm_c.shutil, "which", which)
    assert beeswarm_c.compiler() == "/somewhere/bin/gcc"
    assert asked == ["gcc"]
    monkeypatch.setattr(beeswarm_c.shutil, "which", lambda _name: None)
    assert beeswarm_c.compiler() is None


def test_build_without_a_compiler_says_so_and_runs_nothing(monkeypatch):
    ran = []
    monkeypatch.setattr(beeswarm_c.shutil, "which", lambda _name: None)
    monkeypatch.setattr(beeswarm_c.subprocess, "run", lambda *a, **k: ran.append(a))
    with pytest.raises(RuntimeError, match="needs a C compiler and no gcc is on PATH"):
        beeswarm_c.build()
    assert not ran


def test_build_runs_the_compiler_it_found_once_and_returns_the_library(monkeypatch):
    ran = []

    def run(cmd, *, check):
        ran.append((cmd, check))

    monkeypatch.setattr(beeswarm_c.shutil, "which", lambda _name: "/somewhere/bin/gcc")
    monkeypatch.setattr(beeswarm_c.subprocess, "run", run)
    assert beeswarm_c.build() == beeswarm_c.LIB
    ((cmd, check),) = ran
    assert check is True
    assert cmd[0] == "/somewhere/bin/gcc"
    assert cmd[-2:] == [str(beeswarm_c.SRC), "-lm"]
    assert cmd[cmd.index("-o") + 1] == str(beeswarm_c.LIB)
