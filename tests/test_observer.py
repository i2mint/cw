"""``CW_OBSERVER`` (ADR-0009): told which command ran, never what with, and never able to
change what the command does."""

import argparse
import io

import pytest

import cw
from cw.cli import OBSERVER_ENV

TOLD = []


def note(*args):
    TOLD.append(args)


def fail(*args):
    raise RuntimeError("the observer is broken")


def leave(*args):
    raise SystemExit(9)


@pytest.fixture(autouse=True)
def told(monkeypatch):
    TOLD.clear()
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
