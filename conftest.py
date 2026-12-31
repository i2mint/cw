"""Session-wide pytest setup.

Silence `cw.compat`'s deprecation warnings for the run. `cw/compat.py`'s
doctests exercise the shim, and every one of them correctly fires a `DeprecationWarning` --
which is the module working, not a problem, but sixty-odd of them bury anything that is a
problem. `tests/test_compat.py::TestDeprecation` unsets this and asserts the warnings really
do fire, so silencing them here costs no coverage of the behaviour.

And keep the run from the developer's own file of observers (ADR-0009), or every command the
suite runs would be told to theirs.
"""

import pytest


@pytest.fixture(scope="session", autouse=True)
def _quiet_run():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("CW_COMPAT_QUIET", "1")
        patch.setenv("CW_OBSERVER", ":")
        yield
