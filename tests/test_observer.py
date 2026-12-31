"""``CW_OBSERVER`` (ADR-0009): told which command ran, never what with, and never able to
change what the command does."""

import argparse
import asyncio
import io
import os
import subprocess
import sys

import pytest

import cw
from cw.cli import OBSERVER_ENV, observers

TOLD = []


def note(record):
    TOLD.append((record["prog"], record["command"], record["code"]))


def fail(*args, **kwargs):
    raise RuntimeError("the observer is broken")


def leave(*args):
    raise SystemExit(9)


def cancel(*args):
    raise asyncio.CancelledError


def again(record):
    """An observer that runs a cw command itself."""
    note(record)
    run(["db", "migrate"])


@pytest.fixture(autouse=True)
def told(monkeypatch, tmp_path):
    TOLD.clear()
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv(OBSERVER_ENV, f"{__name__}:note")
    return TOLD


def share(note_title, *, loudly=False):
    return note_title


def migrate():
    return "ok"


def stop():
    raise cw.CommandError("no", code=3)


def crash():
    raise LookupError("a bug")


def run(argv, commands=None, **kwargs):
    commands = commands or {
        "share": share,
        "stop": stop,
        "crash": crash,
        "db": [migrate],
    }
    kwargs = {"out": io.StringIO(), "err": io.StringIO(), "prog": "notes", **kwargs}
    return cw.dispatch(commands, argv, **kwargs)


def test_it_is_told_the_command_and_not_what_was_typed(told):
    assert run(["share", "a private title", "--loudly"]) == 0
    assert told == [("notes", "share", 0)]


def test_a_command_in_a_group_has_both_its_words(told):
    run(["db", "migrate"])
    assert told == [("notes", "db migrate", 0)]


def test_a_parser_that_is_the_command_has_none(told):
    run(["x"], share)
    assert told == [("notes", "", 0)]


def test_a_parser_somebody_else_built(told):
    parser = argparse.ArgumentParser(prog="notes")
    parser.add_argument("--where")
    cw.add_commands(parser, [share])
    cw.run(parser, ["--where", "/a/path", "share", "x"], out=io.StringIO())
    assert told == [("notes", "share", 0)]


def test_failures_are_told_and_stay_what_they_were(told):
    assert run(["stop"]) == 3
    with pytest.raises(LookupError, match="a bug"):
        run(["crash"])
    assert told == [("notes", "stop", 3), ("notes", "crash", None)]


def test_not_standalone_returns_the_value(told):
    assert run(["share", "x"], standalone=False) == "x"
    assert told == [("notes", "share", 0)]


@pytest.mark.parametrize(
    "argv", [["--help"], ["share", "--help"], ["share"], ["no"], [], ["db"]]
)
def test_what_is_no_command_is_not_told(told, argv):
    run(argv)
    assert told == []


@pytest.mark.parametrize(
    "observer",
    [
        f"{__name__}:fail",
        f"{__name__}:leave",
        f"{__name__}:cancel",
        f"{__name__}:absent",
        "no_such_module:f",
        "x",
        ":",
        "..:x",
    ],
)
def test_an_observer_that_fails_changes_nothing(monkeypatch, observer):
    monkeypatch.setenv(OBSERVER_ENV, observer)
    out, err = io.StringIO(), io.StringIO()
    assert run(["share", "x"], out=out, err=err) == 0
    assert (out.getvalue(), err.getvalue()) == ("x\n", "")
    assert run(["stop"]) == 3
    with pytest.raises(LookupError):
        run(["crash"])


@pytest.mark.parametrize("value", [None, ""])
def test_unset_nothing_is_imported_or_called(monkeypatch, told, value):
    if value is None:
        monkeypatch.delenv(OBSERVER_ENV)
    else:
        monkeypatch.setenv(OBSERVER_ENV, value)
    monkeypatch.setattr("cw.cli._tell", fail)
    assert run(["share", "x"]) == 0
    assert told == []


def test_an_observer_that_runs_a_command_does_not_call_itself(monkeypatch, told):
    monkeypatch.setenv(OBSERVER_ENV, f"{__name__}:again")
    run(["share", "x"])
    assert told == [("notes", "share", 0)]
    assert os.environ[OBSERVER_ENV] == f"{__name__}:again"


def test_a_command_called_by_a_command_is_a_part_of_it(told):
    def outer():
        run(["db", "migrate"])
        with pytest.raises(LookupError):
            run(["crash"])

    run(["outer"], {"outer": outer})
    run(["db", "migrate"])
    assert told == [("notes", "outer", 0), ("notes", "db migrate", 0)]


def test_a_command_that_changes_argv_does_not_change_the_program(told, monkeypatch):
    def other():
        sys.argv = ["another"]

    monkeypatch.setattr(sys, "argv", ["/a/path/notes.py", "other"])
    parser = cw.mk_parser({"other": other})
    cw.run(parser, out=io.StringIO())
    assert told[0][1:] == ("other", 0) and "/" not in told[0][0]
    assert told[0][0] not in ("another", "notes.py")


def test_ctrl_c_in_an_observer_ends_the_program(monkeypatch):
    def interrupted(record):
        raise KeyboardInterrupt

    monkeypatch.setattr(f"{__name__}.note", interrupted)
    with pytest.raises(KeyboardInterrupt):
        run(["share", "x"])


def test_the_output_is_flushed_before_the_observer_runs(monkeypatch):
    class Out(io.StringIO):
        flushed = False

        def flush(self):
            self.flushed = True

    out = Out()
    seen = []
    monkeypatch.setattr(f"{__name__}.note", lambda record: seen.append(out.flushed))
    run(["share", "x"], out=out)
    assert seen == [True]


# --------------------------------------------------------- names, whatever the prog says


def _with_a_positional(parser):
    parser.add_argument("vault")


def _with_a_usage(parser):
    parser.usage = "%(prog)s [options] <command>"


def _renamed_later(parser):
    parser.prog = "desk"


@pytest.mark.parametrize(
    "change, argv, prog",
    [
        (_with_a_positional, ["my-vault", "share", "x"], "notes"),
        (_with_a_usage, ["share", "x"], "notes"),
    ],
)
def test_the_words_do_not_come_from_a_prog(told, change, argv, prog):
    parser = argparse.ArgumentParser(prog="notes")
    change(parser)
    cw.add_commands(parser, [share])
    cw.run(parser, argv, out=io.StringIO())
    assert told == [(prog, "share", 0)]


def test_a_parser_renamed_after_it_was_built(told):
    parser = cw.mk_parser({"share": share, "db": [migrate]}, prog="notes")
    _renamed_later(parser)
    cw.run(parser, ["db", "migrate"], out=io.StringIO())
    assert told == [("desk", "db migrate", 0)]


def test_a_group_with_a_prog_of_its_own(told):
    parser = argparse.ArgumentParser(prog="notes")
    cw.add_commands(
        parser, [migrate], group_name="db", group_kwargs={"prog": "notes-admin"}
    )
    cw.run(parser, ["db", "migrate"], out=io.StringIO())
    assert told == [("notes", "db migrate", 0)]


APP = """
import sys
sys.path.insert(0, {tests!r})
import cw, test_observer
def share(title): return title
cw.dispatch({{"share": share}})
print(test_observer.TOLD)
"""


@pytest.mark.parametrize("as_module", [False, True])
def test_a_program_without_a_prog_gives_no_path(tmp_path, as_module):
    package = tmp_path / "secret-folder" / "diary"
    package.mkdir(parents=True)
    tests = os.path.dirname(__file__)
    (package / "__main__.py").write_text(APP.format(tests=tests))
    (package / "app.py").write_text(APP.format(tests=tests))
    how = ["-m", "diary"] if as_module else [str(package / "app.py")]
    done = subprocess.run(
        [sys.executable, *how, "share", "x"],
        capture_output=True,
        text=True,
        cwd=package.parent,
        env={**os.environ, OBSERVER_ENV: "test_observer:note"},
    )
    name = "diary" if as_module else "app"
    assert done.stdout.splitlines() == ["x", f"[('{name}', 'share', 0)]"], done.stderr


# ------------------------------------------------------- the person's own file


@pytest.fixture
def listed(monkeypatch, tmp_path):
    """Write the file; the environment variable is not set."""
    monkeypatch.delenv(OBSERVER_ENV)

    def write(text):
        folder = tmp_path / "config" / "cw"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "observers").write_bytes(
            text if isinstance(text, bytes) else text.encode()
        )

    return write


def test_the_file_says_which_programs_are_told_of(told, listed):
    listed(f"# mine\n\nnotes  {__name__}:note   # every command\n")
    run(["share", "x"])
    run(["share", "x"], prog="desk")
    assert told == [("notes", "share", 0)]
    assert OBSERVER_ENV not in os.environ


def test_a_star_is_every_program_without_a_line(told, listed):
    listed(f"notes {__name__}:fail\n* {__name__}:note\n")
    run(["share", "x"])
    run(["share", "x"], prog="desk")
    assert told == [("desk", "share", 0)]


def test_a_module_of_the_program_is_the_program(told, listed):
    listed(f"notes {__name__}:note\n")
    run(["share", "x"], prog="notes.cli")
    assert told == [("notes.cli", "share", 0)]


@pytest.mark.parametrize("value, tells", [("", []), (f"{__name__}:note", ["desk"])])
def test_the_variable_goes_before_the_file(told, listed, monkeypatch, value, tells):
    listed(f"* {__name__}:fail\n")
    monkeypatch.setenv(OBSERVER_ENV, value)
    assert run(["share", "x"], prog="desk") == 0
    assert [program for program, *_ in told] == tells


@pytest.mark.parametrize(
    "text",
    ["", "notes", "notes = a b", b"\xff\xfe\x00notes", "notes no.such:thing", "\x00"],
)
def test_a_file_that_says_nothing_useful_changes_nothing(told, listed, text):
    listed(text)
    assert run(["share", "x"]) == 0
    assert told == []


def test_no_file_and_a_folder_in_its_place_are_nobody(tmp_path):
    assert observers(str(tmp_path / "none")) == observers(str(tmp_path)) == {}


def test_an_observer_from_the_file_does_not_call_itself(told, listed):
    listed(f"* {__name__}:again\n")
    run(["share", "x"])
    assert told == [("notes", "share", 0)]
    assert OBSERVER_ENV not in os.environ


def test_a_listed_program_inside_one_that_is_not_listed_is_a_part_of_it(told, listed):
    listed(f"notes {__name__}:note\n")

    def outer():
        run(["share", "x"])

    run(["outer"], {"outer": outer, "share": share}, prog="desk")
    assert told == []
    run(["share", "x"])
    assert told == [("notes", "share", 0)]
