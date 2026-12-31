> built 2026-12-31 19:41 UTC from 4d8b8dc (master) · cw 0.1.21. Details: build_info.json

# index.html.md

# cw — your functions, as a command-line tool

```python
import cw


def greet(name, *, loudly=False):
    """Say hello to someone."""
    return f"HELLO {name}" if loudly else f"hello {name}"


if __name__ == "__main__":
    raise SystemExit(cw.dispatch(greet))
```

```console
$ python greet.py world --loudly
HELLO world
```

`pip install cw` — no dependencies, MIT, and `import cw` costs stdlib only.

An MIT replacement for `argh`: the same grammar and the same `--help`, so an argh CLI migrates with one import line ([Migrating from argh](https://github.com/i2mint/cw#migrating-from-argh)).

---

## What it does

You hand `cw.dispatch` a function, a list of functions, a dict, or a module. It reads the signatures, builds an `argparse` parser, calls the function you asked for, prints what it returned, and returns an exit code. Nothing to decorate, nothing to declare.

```console
$ python greet.py --help
usage: greet.py [-h] [-l] name

Say hello to someone.

positional arguments:
  name          -

options:
  -h, --help    show this help message and exit
  -l, --loudly  False

$ python greet.py
usage: greet.py [-h] [-l] name
greet.py: error: the following arguments are required: name
$ echo $?
2
```

That help column (`-` for a parameter without help, the default’s repr for an option) is argh’s output, reproduced byte for byte; `config` help strings or `convention=cw.MODERN` change it (both below). The parser is a plain `argparse.ArgumentParser`, so `argcomplete` works on it unchanged.

### More than one command

Pass anything with several functions in it. A **callable value is a command**; a **mapping or iterable value is a group**:

```python
import cw


def add(a: int, b: int):
    """Add two numbers."""
    return a + b


def ls(path=".", *, long=False):
    """List a directory."""
    return [f"{path}/one", f"{path}/two"]


COMMANDS = {"add": add, "list": ls, "git-ops": {"add": add}}
if __name__ == "__main__":
    raise SystemExit(cw.dispatch(COMMANDS, prog="tool"))
```

```console
$ tool --help
usage: tool [-h] {add,list,git-ops} ...

positional arguments:
  {add,list,git-ops}
    add               Add two numbers.
    list              List a directory.
    git-ops

options:
  -h, --help          show this help message and exit

$ tool add 2 3
5
$ tool list -p /tmp
/tmp/one
/tmp/two
```

Six things `cw.dispatch(obj)` accepts, each decided by the value of `obj`:

| `obj`                         | becomes                                                                 |
|-------------------------------|-------------------------------------------------------------------------|
| any callable                  | **one command**, with no command word at all                            |
| `[f, g]` — any iterable       | commands named from each `__name__`                                     |
| `{'name': f}` — a mapping     | commands named **by the key**                                           |
| `{'grp': <any of the above>}` | a **group** (one level deep, argh’s limit)                              |
| a module, or any object       | its public callable attributes; `__all__`, if present, is the name list |
| `'pkg.mod:name'` — a string   | **always exactly one command**, imported lazily                         |

A name from a key or `__all__` beats `__name__`, and is then hyphenated: `{'parse_pth_paths': f}` gives you `parse-pth-paths`.

### What a command’s return value does

`None` prints nothing. A list, a tuple or a **generator** prints one line per item — lazily, flushing as it goes, so a long-running command streams. Anything else prints as one line, `dict`s included. `0`, `False` and `''` do print.

```python
>>> import cw
>>> def lines():
...     return ['a', 'b']
>>> cw.dispatch(lines, [])
a
b
0
```

Raise `cw.CommandError` for an expected failure: one line to stderr, no traceback, and an exit code you choose. Any other exception keeps its traceback, because a bug deserves one.

## `config` — this call’s particulars

`config` is a plain dict, **shaped exactly like `obj`** and keyed the way you type it on the command line. Its leaves are `add_argument` keyword arguments:

```python
CONFIG = {
    "path": {"help": "the directory to list", "metavar": "DIR"},
    "long": {"flags": ["-l", "--long"], "help": "one line per entry"},
}
cw.dispatch(ls, config=CONFIG, prog="ls")
```

```console
$ ls --help
usage: ls [-h] [-p DIR] [-l]

List a directory.

options:
  -h, --help          show this help message and exit
  -p DIR, --path DIR  the directory to list (default: '.')
  -l, --long          one line per entry (default: False)
```

For several commands it nests the same way `obj` does — `{'git-ops': {'add': {'a': {'help': '...'}}}}` — and **a key that names no command, group or parameter is a startup error**, listing the names that do exist. That is on purpose: a mis-keyed config entry that silently does nothing is the failure mode this rule exists to kill.

Two leaf values are not `add_argument` kwargs:

- `cw.HIDE` removes a parameter from the command line entirely, leaving it to its own default. This is how you keep a dependency-injection parameter out of the CLI.
- `{'codec': callable}` decodes a parsed token *after* parsing — the place for a `str -> object` conversion that `argparse`’s `type=` would get wrong, because argparse applies `type=` to defaults and to `const` too.

```python
>>> def serve(host='0.0.0.0', port=8080, pool=None):
...     return f'{host}:{port}'
>>> parser = cw.mk_parser(serve, config={'pool': cw.HIDE})
>>> [a.dest for a in parser._actions][1:]
['host', 'port']
```

## `convention` — what the defaults ARE

`config` is per call; `convention` is per **context** — a repo, a house style, the fleet. It is a frozen dataclass of nine fields, and two values ship.

**`cw.ARGH` is the default, and it reproduces `argh` 0.31.3 bit-for-bit** — footguns included. That is the point: a repo swaps its dispatcher for cw and its `--help` does not move. Concretely, under `ARGH`:

- a parameter **with a default becomes an option**, one without becomes a positional;
- `bool=True` becomes `store_false` (so `--loudly` on `loudly=True` turns it *off*);
- an option’s help column is `repr(default)` unless you give it one;
- short flags come from the first character, and **if two parameters share one, neither gets a short flag** — `-h` is always lost to `--help`;
- a `dict` return value is **not** iterated; a `map` object prints as `<map object at 0x...>`;
- `**kwargs` is silently dropped from the parser.

**`cw.MODERN` is the same grammar with the sharp edges filed off** — and it is one keyword:

```python
cw.dispatch(COMMANDS, convention=cw.MODERN)
```

It makes a parameter positional only when the signature says so (`*`-keyword-only becomes an option), resolves type annotations even when you have overridden something, hyphenates group names, iterates anything iterable that is not a `str`/`bytes`/`Mapping`, and unwraps `Optional[X]`, `Enum` and `pathlib.Path`.

```python
>>> import cw
>>> def counted():
...     return map(str, range(2))
>>> cw.dispatch(counted, [])                        # ARGH: a map is not a list
<map object at 0x...>
0
>>> cw.dispatch(counted, [], convention=cw.MODERN)  # MODERN: anything iterable
0
1
0
```

Every improvement cw has ships as a named convention value that **defaults off**. There is no third value and no `Convention(...)` you are expected to build; if you want one, `dataclasses.replace(cw.ARGH, short_flags=False)` is a `Convention`.

**The house idiom is `functools.partial`**, not a cw-specific binder:

```python
import functools, cw

dispatch = functools.partial(cw.dispatch, convention=cw.MODERN, prog="mytool")
```

**Help from the docstring.** `convention=cw.DOCUMENTED` is `MODERN` plus `help_from_docstring`: each parameter’s help column is its entry in a Google-style `Args:` section (`name (type): text`, continuation lines allowed), the default is stated once (`(default: 3)`, or `(not set)` for `None` and empty), the `Args:` block is left out of the command description, and no short flags are inferred from first letters. A parameter without an entry keeps the `MODERN` look; a `config` help string still wins. Works with the default help formatter.

**One `ARGH` behaviour worth knowing before it surprises you:** under `cw.ARGH`, *any* `config` entry (or `@compat.arg`) on a function switches type-annotation inference off for **the whole function** — so adding a `help` string to one parameter can change another parameter’s coercion from `int` to `str`. That is argh’s rule (`can_use_hints = not declared_args`), reproduced deliberately; see [ADR-0003](https://github.com/i2mint/cw/blob/master/docs/adr/0003-the-merge-ladder.md). `convention=cw.MODERN` is the way out.

## Escape hatches

Everything above is `cw.dispatch`, which is the composition of two functions you can use separately.

**Build a parser, run it later.** `mk_parser` is pure — no parsing, no I/O, no side effects — which is what makes it inspectable from a test:

```python
>>> parser = cw.mk_parser(COMMANDS, prog='tool')
>>> type(parser) is __import__('argparse').ArgumentParser
True
>>> cw.run(parser, ['add', '2', '3'])
5
0
```

The convention travels *with* the parser, so `convention=cw.MODERN` stays one act even when build and run are two calls. (How that works — one reserved `set_defaults` key on a parser that is deliberately not a subclass — is [ADR-0002](https://github.com/i2mint/cw/blob/master/docs/adr/0002-the-ingress-stash.md).)

**Bind a function to a parser you built yourself:**

```python
>>> import argparse
>>> parser = argparse.ArgumentParser(prog='count')
>>> parser.add_argument('--verbose', action='store_true') and None
>>> def tally(word, *, times=1):
...     return [word] * times
>>> _ = cw.set_default_command(parser, tally)
>>> cw.run(parser, ['hi', '-t', '2'])
hi
hi
0
```

**Grow a parser one group at a time.** The shape `t/priv` and `i/wads` use — a parser object, then repeated `add_commands` — is `cw.add_commands`, and it is the only way to pass per-group `add_subparsers` keywords such as `title`:

```python
>>> parser = cw.mk_parser([], prog='priv')
>>> def status(): "Say how things are."
>>> _ = cw.add_commands(parser, [status], group_name='git_ops',
...                     group_kwargs={'title': 'Git operations'})
>>> cw.run(parser, ['git_ops', 'status'])
0
```

`cw.mk_parser([], prog=...)` is the empty-parser seed. A plain `argparse.ArgumentParser()` works too and renders identically — `add_commands` gives every subparser `cw.ArghHelpFormatter` when the parent still carries argparse’s stock one, which is exactly what argh does — but then the *root* parser’s own `--help` uses argparse’s formatter, again exactly as under argh. Pass `formatter_class=cw.ArghHelpFormatter` yourself if you want the root to match too.

**`add_commands` takes any `obj` `dispatch` takes, a mapping included** — so a group whose members you want to name yourself is a mapping, exactly as it would be inside `dispatch`:

```python
>>> parser = cw.mk_parser([], prog='priv')
>>> _ = cw.add_commands(parser, {'st': status}, group_name='git_ops',
...                     group_kwargs={'title': 'Git operations'})
>>> cw.run(parser, ['git_ops', 'st'])
0
```

### Wanting a group `title` from the mapping form

`cw.dispatch({'archive': {...}})` builds the group, but a single mapping has nowhere to put the group’s own `add_subparsers` keywords. **That is deliberate, not a gap**: `add_commands` already takes a mapping *and* `group_kwargs`, so the answer is two calls rather than a fourth behaviour-carrying keyword on `dispatch` ([#31](https://github.com/i2mint/cw/issues/31), [ADR-0008](https://github.com/i2mint/cw/blob/master/docs/adr/0008-no-fourth-channel-for-group-kwargs.md)). The console-script idiom is:

```python
TOP_COMMANDS = {"list": list_cmd, "info": info_cmd}
ARCHIVE_COMMANDS = {"list": archive_list_cmd, "log": archive_log_cmd}


def mk_parser():
    parser = cw.mk_parser(TOP_COMMANDS, prog="xa")
    cw.add_commands(
        parser,
        ARCHIVE_COMMANDS,
        group_name="archive",
        group_kwargs={"title": "Postmortem archive"},
    )
    return parser


def main():
    raise SystemExit(cw.run(mk_parser()))
```

Two things bite people here, and cw’s error messages now name both:

- **`group_kwargs['help']` is silently inert; you want `'title'`.** The group’s row in the *parent’s* `--help` is fed by `add_parser(help=...)`, which both argh and cw source from `group_kwargs['title']`. `help` is forwarded to `add_subparsers()`, where argparse accepts it and renders it nowhere a reader looks. cw reproduces argh exactly — that is the product — but it is a trap that shipped a group description nobody ever saw in at least one fleet repo.
- **`cw.run` *returns* an exit code where argh’s `parser.dispatch()` raised it.** Splitting the build from the run is precisely when the `raise SystemExit(...)` gets dropped, and a console script that starts exiting `0` on a usage error breaks every CI step that checks `$?`. Nothing else catches it: unit tests pass, and a `--help` diff shows nothing.

Trying it any of the other three ways is an error that names this one:

```pycon
>>> cw.dispatch({"archive": {"log": status}}, [], group_kwargs={"title": "T"})
Traceback (most recent call last):
  ...
TypeError: 'group_kwargs' cannot be passed here. cw's group keywords belong to
cw.add_commands, ...
```

**A mapping value must be the commands, not the factory that returns them.** A callable value is always a *command*, because there is no way to tell a zero-argument factory from a command that takes no arguments — so write the parentheses:

```python
>>> def dispatch_funcs():
...     return [status]
>>> list(cw.commands_from({'git_ops': dispatch_funcs()}))     # a GROUP
['git_ops']
>>> list(cw.commands_from({'git_ops': dispatch_funcs}))       # a COMMAND
['git-ops']
```

Note the hyphen in the second one: `{'git_ops': dispatch_funcs}` — no parentheses — gives you a *command* called `git-ops` that prints the reprs of the group’s members, exit 0.

**Capture the output.** `out=` and `err=` are plain parameters resolved at *call* time, so a test can pass a `StringIO` — something an `argh` CLI cannot do, because argh binds `output_file=sys.stdout` in a signature default:

```python
>>> import io
>>> out = io.StringIO()
>>> cw.dispatch(lines, [], out=out)
0
>>> out.getvalue()
'a\nb\n'
```

They capture argparse’s own `--help`, `usage:` and `error:` output. They do **not** capture a command body’s own `print()`, which goes where the process’s `print` goes — as it does under argh.

**Skip the CLI entirely.** `standalone=False` makes the same call an ordinary function call: nothing printed, nothing caught, the function’s own return value:

```python
>>> cw.dispatch(greet, ['world', '--loudly'], standalone=False)
'HELLO world'
```

**Change how results are printed** — `egress=` is one keyword:

```python
>>> cw.dispatch(lambda: {'a': 1}, [], egress=cw.json_egress)
{
  "a": 1
}
0
```

`cw.argh_egress` (the default), `cw.iterable_egress` (MODERN’s) and `cw.json_egress` ship; an egress is any `(result, *, out, err) -> int`.

**Change how types are inferred** — `decode=` is one keyword, taking `(inspect.Parameter, hint) -> add_argument kwargs | callable | None`. `cw.argh_decode` and `cw.modern_decode` ship.

Those three — `decode=`, `egress=`, `convention=` — are cw’s only seams, and the list of things that are deliberately **not** seams is as binding as the list that are. Both are in [ADR-0001](https://github.com/i2mint/cw/blob/master/docs/adr/0001-the-v1-seam-table.md).

**Shell completion:**

```bash
pip install 'cw[completion]'
```

then put `# PYTHON_ARGCOMPLETE_OK` at the top of your console script. `cw.run` calls `argcomplete` for you when it is installed, and does nothing when it is not.

**Knowing which commands get used** is the choice of whoever runs them, not of the CLI: put a line `notes  package.module:function` in `~/.config/cw/observers`, or `$XDG_CONFIG_HOME/cw/observers` where that is set (`*` for every program), or set `CW_OBSERVER=package.module:function` for all of them, and after each command that function is called with `{"prog": "notes", "command": "db migrate", "code": 0}` (the code is `None` when an exception went through). It is never handed an argument, a value or a result, and one that is missing or raises changes nothing. With neither, which is the default, nothing is imported or called; `CW_OBSERVER=:` switches the file off ([ADR-0009](https://github.com/i2mint/cw/blob/master/docs/adr/0009-an-observer-belongs-to-the-person.md)).

## Migrating from `argh`

`cw` replaces `argh` (LGPL-3.0-or-later) with an MIT package that reproduces its grammar. There are two steps and you can stop after the first for as long as you like.

**Step 1 — one line.** `cw.compat` implements argh’s eleven measured names:

```diff
-import argh
+from cw import compat as argh
```

Everything warns once, on first use; `CW_COMPAT_QUIET=1` silences it for a repo that has decided to live here for a while. Declare the dependency as:

```toml
dependencies = ["cw>=0.1,<0.2"]
```

**Grep for three import forms before you do it.** The one-line change rewrites `import argh`; it cannot rewrite a name or a submodule somebody imported directly.

| grep for                                        | why it breaks                                                                                                                                                                                                                                                      | write instead                             |
|-------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------|
| `from argh import CommandError`                 | the module still imports argh, and cw will not catch an exception class it has never heard of — `CommandError: boom` / exit 1 becomes an unhandled traceback. **The shim structurally cannot fix this one**; it is the single highest-value line on the checklist. | `from cw import CommandError`             |
| `from argh.assembling import NameMappingPolicy` | `cw.compat` is a module, not a package, so there is no `cw.compat.assembling`                                                                                                                                                                                      | `from cw.compat import NameMappingPolicy` |
| `argh.interaction.confirm`                      | same reason — there is no `interaction` namespace                                                                                                                                                                                                                  | `argh.confirm` (i.e. `cw.confirm`)        |

Each of the last two raises an `AttributeError` naming the replacement, so a missed one is a startup failure rather than a silent change.

**Check which argh entry point the repo used.** `cw.ARGH` reproduces argh’s *explicit* `BY_NAME_IF_HAS_DEFAULT` policy, which is what `argh.dispatch_commands` / `dispatch_command` use (their `old_name_mapping_policy=True` default; `old_name_mapping_policy=False` selects `BY_NAME_IF_KWONLY`, as in argh). `ArghParser()` + `add_commands()` (or `set_default_command`) with no `name_mapping_policy` is argh’s *legacy* mode (policy `None`), which is a third grammar: it decides **per function**. A function with a defaulted positional parameter is read as `BY_NAME_IF_HAS_DEFAULT`; any other function (required positionals and/or keyword-only parameters) as `BY_NAME_IF_KWONLY`. (argh raises `ArgumentNameMappingError` for a function that has both a defaulted positional and a keyword-only parameter; cw reads it as `BY_NAME_IF_HAS_DEFAULT` instead of crashing.) They diverge on a **keyword-only parameter with no default**:

```python
def greet(*, who: str, punct: str = "!"): ...
```

| what the repo wrote                                              | usage                          |
|------------------------------------------------------------------|--------------------------------|
| `argh.dispatch_commands(funcs)`, or `cw.ARGH`                    | `greet [-h] [-p PUNCT] who`    |
| `ArghParser().add_commands(funcs)` (legacy), or `cw.ARGH_LEGACY` | `greet [-h] -w WHO [-p PUNCT]` |

`cw.compat`’s `add_commands`, `set_default_command` and `ArghParser.add_commands` map “no policy” to `cw.ARGH_LEGACY`, so Step 1 keeps the legacy grammar exactly ([#46](https://github.com/i2mint/cw/issues/46); `tests/argh_parity/test_legacy_parity.py` diffs it against live argh over the whole shape matrix). `dispatch_*` with no policy stay on `cw.ARGH`, as in argh. After deleting the compat import, keep the legacy grammar with the convention itself:

```python
import cw

cw.dispatch(funcs, convention=cw.ARGH_LEGACY)
```

Or choose a single grammar for every command, with `convention=cw.MODERN` or `dataclasses.replace(cw.ARGH, naming=cw.BY_NAME_IF_KWONLY)`. That changes `def plain(x, y=1)` from `plain [-h] [-y Y] x` to `plain [-h] x [y]`, so diff `--help` for every command either way (`cw.testing` below does exactly that).

**Step 2 — delete the compat import.** `dispatch_commands(funcs)` becomes `cw.dispatch(funcs)`; `@argh.arg(...)` decorators become one `config` dict; `argh`’s `__name__`-mutation trick for renaming a command becomes a mapping key.

**Prove the migration did nothing.** `cw.testing` records a CLI’s behaviour before the change and replays it after:

```bash
# on the old code -- this half imports no cw
python -m cw.testing characterize 'mytool' --cases ./cases.txt -o before.json
# on the new
python -m cw.testing replay before.json --prog 'mytool'
# ... and, when the migration promised --help would not move:
python -m cw.testing replay before.json --prog 'mytool' --strict-help
python -m cw.testing diff-help before.json --prog 'mytool'   # read it, do not assert it
```

`replay` asserts the exit code and both streams in full for every non-`--help` case, and the normalised `usage:` line for a `--help` one. A `--help` **body** that moved is reported as the non-fatal `help-differs` — never as `identical` — because a change of *formatter* moves only the help column and the description block and would otherwise be invisible. `--strict-help` makes it fatal; `diff-help` prints it for a human.

The recording half **imports no `cw`** — it is one file you can copy into a repo that will never depend on cw, which is most of them.

Two things to expect, both argh’s rules that cw reproduces:

- `config` keys are spelled the way the **command line** reads (`parse-pth-paths`), while `obj` keys and `__all__` entries are Python identifiers. Adjacent dicts, two spellings. A wrong key is a startup error, not a silent drop.
- Under `cw.ARGH`, one `config` entry disables annotation inference for the whole function (above, and [ADR-0003](https://github.com/i2mint/cw/blob/master/docs/adr/0003-the-merge-ladder.md)).

## cw’s own CLI

```bash
python -m cw specs 'mypkg.cli:main'    # what flags would this function get, and why?
python -m cw help  'mypkg.cli:main'    # the --help cw would print for it
python -m cw specs 'mypkg.cli:main' -c argh-legacy   # as ArghParser().add_commands would read it (also: argh, modern)
python -m cw parity                    # cw's own migration gate, 8 shapes / 137 cases
python -m cw audit .                   # is any argh left in this migrated tree? (exit 1 if so)
```

`specs` is the one that earns its place day to day — it answers  *“why did that parameter not get a short flag?”* without building, running or importing anybody’s `__main__`.

`audit` is the gate for the part of a migration no `--help` golden can see. It reads the source (stdlib only, `argh` need not be installed) and reports `path:line: code: message` for `import argh` / `from argh import ...`, `from argh import CommandError` (a different class from `cw.CommandError`, so its raise sites escape `cw.run` as tracebacks), live `argh.dispatch*` / `ArghParser` calls (including under `if __name__ == "__main__"`), `argh` declared in `pyproject.toml` / `setup.cfg` / `setup.py` / `requirements*.txt`, and a bare `cw.dispatch(...)` statement that drops the exit code. A file it cannot parse is reported as `unparsable` (it fails the gate: an audit cannot vouch for what it did not read — exclude the directory instead). A line can opt out with a `# cw-audit: ignore` comment. In a consumer’s test suite:

```python
from pathlib import Path


def test_no_residual_argh():
    from cw.audit import assert_no_argh

    assert_no_argh(
        Path(__file__).parents[1]
    )  # raises AssertionError listing each finding
```

## Resolving a function from a string

`cw.resolution` is older than the dispatcher and independent of it: it turns a string specification into a callable, which is what lets a CLI accept *a function* as a parameter value.

```python
>>> from cw import resolve_to_function, parse_ast_spec
>>> resolve_to_function('builtins.len')([1, 2, 3])
3
>>> resolve_to_function('str.upper()', parse_ast_spec)('hello')
'HELLO'
```

Both spellings of a reference work — the dot path above, and the `'pkg.mod:name'` colon form the rest of cw uses (`python -m cw`, `mk_parser`’s `obj:`, `commands_from`):

```python
>>> import os.path
>>> resolve_to_function('os.path:join') is os.path.join
True
```

`parse_json_spec`, `parse_ast_spec` and `parse_spec_with_dot_path` are the three spec grammars; `resource_inputs` wraps a function so that named parameters are resolved on the way in. It is the one place cw touches a third-party package, and it is an optional extra:

```bash
pip install 'cw[resource]'
```

## Install

```bash
pip install cw                  # the CLI. no dependencies.
pip install 'cw[completion]'    # + argcomplete, for shell completion
pip install 'cw[resource]'      # + i2, for cw.resource_inputs
pip install 'cw[dev]'           # + pytest and argh, to run the differential test suite
```

Python 3.10+.

## Design notes

Eight decisions, with their evidence, in [`docs/adr/`](https://github.com/i2mint/cw/blob/master/docs/adr/):

|                                                                                                           |                                                                              |
|-----------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [ADR-0001](https://github.com/i2mint/cw/blob/master/docs/adr/0001-the-v1-seam-table.md)                   | The three seams, and everything that is deliberately not one                 |
| [ADR-0002](https://github.com/i2mint/cw/blob/master/docs/adr/0002-the-ingress-stash.md)                   | How a plain `ArgumentParser` carries its convention and ingress into `run`   |
| [ADR-0003](https://github.com/i2mint/cw/blob/master/docs/adr/0003-the-merge-ladder.md)                    | The four-tier merge ladder is argh’s field-specific merge, not `dict.update` |
| [ADR-0004](https://github.com/i2mint/cw/blob/master/docs/adr/0004-grammar-errata.md)                      | `group_kwargs`, mapping-key naming, MODERN’s help column                     |
| [ADR-0005](https://github.com/i2mint/cw/blob/master/docs/adr/0005-release-and-rollback-policy.md)         | Release, pinning and rollback — `cw.ARGH` is frozen once published           |
| [ADR-0006](https://github.com/i2mint/cw/blob/master/docs/adr/0006-the-v1-cut-list.md)                     | What v1 does not ship, and where each cut comes back                         |
| [ADR-0007](https://github.com/i2mint/cw/blob/master/docs/adr/0007-what-the-adversarial-review-changed.md) | What three adversarial reviews changed, and the blind spots that hid it      |
| [ADR-0008](https://github.com/i2mint/cw/blob/master/docs/adr/0008-no-fourth-channel-for-group-kwargs.md)  | Why a group’s `group_kwargs` gets no channel in the mapping form             |

Two properties worth stating because they are easy to lose and hard to get back: `cw.mk_parser` returns a **plain** `ArgumentParser`, and **`import cw` pulls stdlib only** — both are asserted by tests, not by intention.


# api.html.md

# API reference

| [`cw`](_autosummary/cw.html.md#module-cw)   | Tools to wire a string-only environment to a Python function call.   |
|-----------------------------------------------------------------|----------------------------------------------------------------------|


# _autosummary/cw.html.md

# cw

Tools to wire a string-only environment to a Python function call.

`cw` is a codec layer between a string-only environment – the command line – and a
Python function call, with somewhere to put the `str -> object` conversion on the way in
and the `result -> stdout` conversion on the way out:

```default
argv (strings)
  |
  |  ARGPARSE -- lexing, --help, usage:, subparsers, and the type= site
  v
Namespace  {dest: str | list[str] | bool | None}
  |
  |  INGRESS -- Namespace -> (args, kwargs), honouring /, *args, * and **kwargs
  v
(args, kwargs) --> f --> result
                          |
                          |  EGRESS -- result -> lines -> exit code
                          v
                     stdout + exit code
```

Two properties are load-bearing rather than incidental:

* **cw produces a plain** [`argparse.ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser), never a subclass, so tools that
  are argparse-typed at their signature (`argcomplete.autocomplete`) keep working.
* \*\*Importing `cw` costs stdlib only.\*\* The one third-party dependency, `i2`, is
  imported inside [`cw.resource_inputs()`](_autosummary/cw.html.md#cw.resource_inputs) and nowhere else, and is an optional extra
  (`pip install 'cw[resource]'`). `tests/test_import_is_cheap.py` asserts this in a
  fresh subprocess, which is the only place the claim can honestly be checked.

```pycon
>>> import cw, io
>>> def greet(name, *, loudly=False):
...     '''Say hello to someone.'''
...     return f'HELLO {name}' if loudly else f'hello {name}'
>>> out = io.StringIO()
>>> cw.dispatch(greet, ['world', '--loudly'], out=out)
0
>>> out.getvalue()
'HELLO world\n'
```

The same command as a function, for a test that does not want a CLI at all:

```pycon
>>> cw.dispatch(greet, ['world'], standalone=False)
'hello world'
```

```pycon
>>> cw.resolve_to_function('builtins.len') is len
True
```

### Functions

| [`add_commands`](_autosummary/cw.html.md#cw.add_commands)(parser, obj, /, \*[, ...])           | Add `obj`'s commands to an existing parser, optionally under one group.         |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`dispatch`](_autosummary/cw.html.md#cw.dispatch)(obj[, argv, config, convention, ...])    | The front door: `dispatch == run o mk_parser`.                                  |
| [`enable_completion`](_autosummary/cw.html.md#cw.enable_completion)(parser, /, \*[, silent])        | Offer `parser` to `argcomplete`, if it is installed.                            |
| [`mk_parser`](_autosummary/cw.html.md#cw.mk_parser)(obj, /, \*[, config, convention, ...])  | Build the parser `obj` describes.                                               |
| [`run`](_autosummary/cw.html.md#cw.run)(parser[, argv, config, convention, ...])      | Parse `argv` with `parser`, call the command it names, and report.              |
| [`set_default_command`](_autosummary/cw.html.md#cw.set_default_command)(parser, func, /, \*[, ...])   | Bind one function to `parser`: add its arguments, and stash how to call it.     |
| [`commands_from`](_autosummary/cw.html.md#cw.commands_from)(obj, /, \*[, convention, \_depth])  | `obj` -> `{name: callable}`, with a nested mapping for each group.              |
| [`argh_decode`](_autosummary/cw.html.md#cw.argh_decode)(param, hint)                          | Seam 1's default: argh's annotation guesser, if-branch for if-branch.           |
| [`cli_name`](_autosummary/cw.html.md#cw.cli_name)(name, /, \*[, hyphenate])                | The one name-mangling rule, applied to commands, groups, flags and config keys. |
| [`command_name`](_autosummary/cw.html.md#cw.command_name)(func, /, \*[, hyphenate])            | The command word for a callable: its `__name__`, with `_` becoming `-`.         |
| [`modern_decode`](_autosummary/cw.html.md#cw.modern_decode)(param, hint)                        | Seam 1's shipped alternative: `Optional[X]`, `Enum` and `pathlib` support.      |
| [`argh_egress`](_autosummary/cw.html.md#cw.argh_egress)(result, \*[, out, err])               | Seam 2's default: argh's type **whitelist**, footguns included.                 |
| [`confirm`](_autosummary/cw.html.md#cw.confirm)(action, /, \*[, default, skip, in_, out]) | A `y/n` prompt, reproducing `argh.confirm` -- the fleet's one interaction use.  |
| [`iterable_egress`](_autosummary/cw.html.md#cw.iterable_egress)(result, \*[, out, err])           | `cw.MODERN`'s egress: the `Iterable` protocol instead of argh's whitelist.      |
| [`json_egress`](_autosummary/cw.html.md#cw.json_egress)(result, \*[, out, err, indent, ...])  | One JSON document, for a command whose result is data rather than lines.        |
| [`write_lines`](_autosummary/cw.html.md#cw.write_lines)(lines, /, \*[, out, flush])           | Write `str(line) + '\n'` for each item, **lazily**.                             |
| [`parse_ast_spec`](_autosummary/cw.html.md#cw.parse_ast_spec)(func_spec)                         | Parse AST-formatted function call specification.                                |
| [`parse_json_spec`](_autosummary/cw.html.md#cw.parse_json_spec)(func_spec)                        | Parse JSON-formatted function specification.                                    |
| [`parse_spec_with_dot_path`](_autosummary/cw.html.md#cw.parse_spec_with_dot_path)(func_spec)               | Default parser for simple dot-path function specifications.                     |
| [`resolve_func_from_dot_path`](_autosummary/cw.html.md#cw.resolve_func_from_dot_path)(dot_path)              | Resolve a function from a dot-separated import path.                            |
| [`resolve_to_function`](_autosummary/cw.html.md#cw.resolve_to_function)(func_spec[, ...])             | Resolve various function specifications into callable functions.                |
| [`resource_inputs`](_autosummary/cw.html.md#cw.resource_inputs)(func, resource, \*[, ...])        | Wrap a function to source specified inputs through configurable resolvers.      |

### Classes

| [`ArghHelpFormatter`](_autosummary/cw.html.md#cw.ArghHelpFormatter)(prog[, indent_increment, ...])   | The default help look: raw description, `repr`-ed defaults, `None` as `'-'`.   |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| [`Codec`](_autosummary/cw.html.md#cw.Codec)(decode[, passthrough])                       | A per-parameter, post-parse decoder for one parameter (the "ingress site").    |
| [`Convention`](_autosummary/cw.html.md#cw.Convention)([naming, short_flags, ...])             | The grammar switches, as one hashable value.                                   |

### Exceptions

| [`CommandError`](_autosummary/cw.html.md#cw.CommandError)([message, code])   | An *expected* failure: one line to stderr, no traceback, `exit(code)`.                     |
|----------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| [`BoundKeywordWarning`](_autosummary/cw.html.md#cw.BoundKeywordWarning)             | A `functools.partial`'s pre-bound keyword is still exposed as a CLI option.                |
| [`CommandTreeError`](_autosummary/cw.html.md#cw.CommandTreeError)                | `obj` does not describe a command tree, and guessing would ship a wrong CLI.               |
| [`GrammarError`](_autosummary/cw.html.md#cw.GrammarError)                    | A signature and its overrides cannot be reconciled into a CLI.                             |
| [`UnresolvedHintWarning`](_autosummary/cw.html.md#cw.UnresolvedHintWarning)           | A string annotation was read raw, so its parameter loses its type (`resolve_hints=False`). |
| [`IngressError`](_autosummary/cw.html.md#cw.IngressError)                    | A parsed namespace cannot be turned into a call to this function.                          |

### *class* cw.ArghHelpFormatter(prog, indent_increment=2, max_help_position=24, width=None)

Bases: [`ArgumentDefaultsHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentDefaultsHelpFormatter), [`RawDescriptionHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.RawDescriptionHelpFormatter)

The default help look: raw description, `repr`-ed defaults, `None` as `'-'`.

Three behaviours, all reproduced from recorded help output rather than transcribed from
any implementation:

1. the description and epilog are **not** re-wrapped (from
   [`argparse.RawDescriptionHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.RawDescriptionHelpFormatter));
2. a help string that does not already mention the default gets
   `' (default: ...)'` appended (from
   [`argparse.ArgumentDefaultsHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentDefaultsHelpFormatter));
3. every `%(...)s` field in a help string is filled from the action, with three
   adjustments: a `default` renders as `repr(default)`, or as
   `NONE_IN_HELP` when it is `None`; anything carrying a `__name__`
   (a `type`, a callable default) renders as that name; and `choices` render
   joined by `CHOICES_SEPARATOR`.

The three class attributes below are the parametrization point – subclass and rebind
one to change the look, and pass your subclass as `formatter_class`.

```pycon
>>> import argparse
>>> parser = argparse.ArgumentParser(prog='demo', add_help=False,
...                                  formatter_class=ArghHelpFormatter)
>>> _ = parser.add_argument('--scale', default=None, help=DFLT_HELP)
>>> _ = parser.add_argument('--name', default='ann', help=DFLT_HELP)
>>> _ = parser.add_argument('--n', default=3, help=DFLT_HELP)
>>> _ = parser.add_argument('--flag', action='store_true', help=DFLT_HELP)
>>> collapsed = ' '.join(parser.format_help().split())
```

`None` is a dash, and every other default is its `repr`:

```pycon
>>> '--scale SCALE -' in collapsed
True
>>> "--name NAME 'ann'" in collapsed
True
>>> '--n N 3' in collapsed
True
>>> '--flag False' in collapsed
True
```

A help string of your own keeps the `ArgumentDefaultsHelpFormatter` suffix, and the
default in it is `repr`-ed too:

```pycon
>>> _ = parser.add_argument('--mine', default='e', help='an explicit help string')
>>> "an explicit help string (default: 'e')" in ' '.join(parser.format_help().split())
True
```

A `type` or a callable default renders by name rather than by `repr`:

```pycon
>>> parser = argparse.ArgumentParser(prog='demo', add_help=False,
...                                  formatter_class=ArghHelpFormatter)
>>> _ = parser.add_argument('--n', type=int, default=1, help='%(type)s')
>>> _ = parser.add_argument('--pick', choices=['a', 'b'], help='%(choices)s')
>>> collapsed = ' '.join(parser.format_help().split())
>>> '--n N int' in collapsed
True
>>> '--pick {a,b} a, b' in collapsed
True
```

#### CHOICES_SEPARATOR *= ', '*

What `choices` are joined by when a help string interpolates `%(choices)s`.

#### NONE_IN_HELP *= '-'*

What a `None` default renders as in the help column.

#### *static* render_default(obj, `/`)

How a non-`None` default is rendered. `repr`, so a `str` keeps its quotes and
is distinguishable from the bare word.

### *exception* cw.BoundKeywordWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

A `functools.partial`’s pre-bound keyword is still exposed as a CLI option.

Its own category so that a repo which has decided the flag is fine can silence exactly
this warning without changing its CLI, and without silencing anything else:

```default
warnings.filterwarnings('ignore', category=cw.BoundKeywordWarning)
```

### *class* cw.Codec(decode, passthrough=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A per-parameter, post-parse decoder for one parameter (the “ingress site”).

argparse’s `type=` is the wrong place for a *semantic* decoder – one that maps a
token to something that is not a scalar – because argparse also applies `type=` to a
string `default` and to a `const`. A decoder that resolves names to objects would
therefore be handed the sentinel and the default too. So cw offers a second,
**opt-in**, per-parameter site, which runs after parsing.

Two fields and deliberately nothing else: `nargs` / `const` / `default` / `help`
/ flag spellings are *token grammar* and belong in `config`, next to every other
`add_argument` keyword.

* **Parameters:**
  * **decode** ([`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – `value -> value`. Called only on strings.
  * **passthrough** ([`Container`](https://docs.python.org/3/library/typing.html#typing.Container)) – Values `decode` must never see, so a sentinel can survive.

It applies if and only if the value is a `str`, which is argparse’s own `type=`
rule:

```pycon
>>> codec = Codec(decode=str.upper)
>>> codec('abc')
'ABC'
>>> codec(3)
3
>>> codec(None) is None
True
```

Elementwise for a list-valued (`nargs`) parameter:

```pycon
>>> codec(['a', 'b'])
['A', 'B']
```

And never on a passthrough value – which is what lets a sentinel survive:

```pycon
>>> pick = Codec(decode=str.upper, passthrough={'list'})
>>> pick('list'), pick('bass')
('list', 'BASS')
```

### *exception* cw.CommandError(message='', `*`, code=1)

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

An *expected* failure: one line to stderr, no traceback, `exit(code)`.

Anything else a command raises keeps its traceback, because an unexpected failure is a
bug and a bug deserves one.

* **Parameters:**
  * **message** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The single line written to the error stream.
  * **code** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The process exit code. Keyword-only.

```pycon
>>> err = CommandError('no such thing')
>>> str(err), err.code
('no such thing', 1)
>>> CommandError('bad config', code=7).code
7
```

It is an ordinary exception, so it raises and catches like one:

```pycon
>>> try:
...     raise CommandError('nope', code=3)
... except CommandError as err:
...     print(f'{err} -> exit {err.code}')
nope -> exit 3
```

### *exception* cw.CommandTreeError

Bases: [`TypeError`](https://docs.python.org/3/builtins/exceptions.html#TypeError)

`obj` does not describe a command tree, and guessing would ship a wrong CLI.

### *class* cw.Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The grammar switches, as one hashable value.

Every field is read somewhere in `cw.grammar` or `cw.commands`; a field that
changed nothing would be exactly the speculative generality this design refuses.

```pycon
>>> Convention() == ARGH
True
>>> hash(Convention()) == hash(ARGH)
True
```

#### decode(hint)

Seam 1: `(Parameter, hint) -> add_argument kwargs | callable | None`.

* **Return type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### default_in_help *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

Give every argument the help string `'%(default)s'`.

#### egress(`*`, out=None, err=None)

Seam 2: `(result, *, out, err) -> exit code`.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

#### help_from_docstring *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Take each parameter’s help from the `Args:` section of the function’s (Google-style)
docstring, state its default once (`(default: X)`, or `(not set)` for `None`
and empty), and leave the `Args:` block out of the command description. A
parameter with no entry keeps the `default_in_help` look. The default is stated once
only under [`cw.base.ArghHelpFormatter`](_autosummary/cw.base.html.md#cw.base.ArghHelpFormatter) (the default `formatter_class`); an
`argparse.ArgumentDefaultsHelpFormatter` of your own appends its own suffix. `DOCUMENTED` is
`MODERN` with this on and the inferred short flags off.

#### hints_when_declared *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Keep inferring from type hints even when a parameter has been overridden. argh
switches hint inference off for the *whole function* as soon as one `@arg`
appears; ADR-0003 extends “overridden” to cover `config` entries too.

#### hyphenate_commands *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

`a_b` becomes the command `a-b`.

#### hyphenate_groups *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

`git_ops` becomes the group `git-ops`. argh leaves a group name verbatim.

#### naming *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'by_name_if_has_default'*

a default makes it an option),
`BY_NAME_IF_KWONLY` (keyword-only makes it an option; a default only makes a
positional optional) or `BY_NAME_LEGACY` (argh’s no-policy mode: one of the two
above, picked per function).

* **Type:**
  `BY_NAME_IF_HAS_DEFAULT` (argh’s explicit rule

#### resolve_hints *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Resolve annotations with [`typing.get_type_hints()`](https://docs.python.org/3/library/typing.html#typing.get_type_hints) instead of reading
`__annotations__` raw. `False` reproduces argh’s blindness to PEP 563, under
which every annotation is a string and therefore infers nothing.

#### short_flags *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

Infer `-x` from a parameter’s first character – suppressed when two parameters
share one, and always lost to `--help` for `h`.

### *exception* cw.GrammarError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

A signature and its overrides cannot be reconciled into a CLI.

Raised eagerly, at parser-construction time, so a mis-keyed `config` entry is a
startup failure with a message rather than a flag that silently never appears.

### *exception* cw.IngressError

Bases: [`KeyError`](https://docs.python.org/3/builtins/exceptions.html#KeyError)

A parsed namespace cannot be turned into a call to this function.

In practice this means a parameter with no default was hidden from the command line
(`config={'x': cw.HIDE}`), so nothing supplies it and the function’s own signature
cannot either.

### *exception* cw.UnresolvedHintWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

A string annotation was read raw, so its parameter loses its type (`resolve_hints=False`).

Its own category so a repo that wants argh’s blindness can silence exactly this:

```default
warnings.filterwarnings('ignore', category=cw.UnresolvedHintWarning)
```

### cw.add_commands(parser, obj, /, \*, group_name=None, namespace=None, group_kwargs=None, namespace_kwargs=None, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), decode=None)

Add `obj`’s commands to an existing parser, optionally under one group.

`namespace=` and `namespace_kwargs=` are argh’s pre-0.30 spellings of
`group_name=` and `group_kwargs=`. argh renamed them with no alias, which left four
fleet call sites passing a keyword nothing reads; accepting both revives them.

When `group_name` is given, `config` is keyed by *command* name – `config` always
has the same shape as the `obj` beside it, and here that `obj` is the group’s
members.

```pycon
>>> import argparse, cw
>>> from cw.cli import add_commands
>>> def status(): ...
>>> parser = argparse.ArgumentParser(prog='priv')
>>> _ = add_commands(parser, [status], group_name='git_ops')
>>> parser.format_usage()
'usage: priv [-h] {git_ops} ...\n'
```

`group_name` follows `convention.hyphenate_groups` exactly as a group derived from a
mapping key does, so `cw.MODERN` means one thing whichever spelling of a group you use:

```pycon
>>> parser = argparse.ArgumentParser(prog='priv')
>>> _ = add_commands(parser, [status], group_name='git_ops', convention=cw.MODERN)
>>> parser.format_usage()
'usage: priv [-h] {git-ops} ...\n'
```

`obj` is anything [`cw.dispatch()`](_autosummary/cw.html.md#cw.dispatch) takes, **a mapping included** – which is what
makes this the answer to “a group in the mapping form wants `title=`” (issue #31,
ADR-0008). Seed the parser with [`mk_parser()`](_autosummary/cw.html.md#cw.mk_parser) rather than `ArgumentParser()` so
the root gets cw’s formatter too, and remember that `cw.run` *returns* the exit code
rather than raising it:

```pycon
>>> parser = cw.mk_parser({'info': status}, prog='xa')
>>> _ = add_commands(parser, {'log': status}, group_name='archive',
...                  group_kwargs={'title': 'Postmortem archive'})
>>> parser.format_usage()
'usage: xa [-h] {info,archive} ...\n'
>>> 'Postmortem archive' in parser.format_help()
True
```

The group’s row in the **parent’s** `--help` is fed by `group_kwargs['title']`, and
only by that. `help` is accepted, forwarded to `add_subparsers` and rendered
nowhere – see `_add_group()`, which is where that is implemented and explained.

* **Return type:**
  [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)

### cw.argh_decode(param, hint)

Seam 1’s default: argh’s annotation guesser, if-branch for if-branch.

A type implies more than a converter, which is why this returns a mapping of
`add_argument` kwargs rather than a callable: `list[str]` implies `nargs='*'`,
`Literal['a', 'b']` implies `choices`, `Optional[int]` implies
`required=False`. The covered set is exactly argh’s – `str`, `int`, `float`,
`bool`, `list`, `list[T]`, `Literal[...]` and `Union`/`Optional` – and
nothing else, because argh recognises nothing else.

```pycon
>>> p = inspect.Parameter('x', inspect.Parameter.KEYWORD_ONLY)
>>> argh_decode(p, int)
{'type': <class 'int'>}
>>> argh_decode(p, typing.Literal['a', 'b'])
{'choices': ('a', 'b'), 'type': <class 'str'>}
>>> argh_decode(p, list[int]) == {'nargs': '*', 'type': int}
True
>>> argh_decode(p, typing.Optional[int]) == {'type': int, 'required': False}
True
>>> argh_decode(p, dict)          # not in argh's if-chain: no inference at all
{}
```

* **Return type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### cw.argh_egress(result, `*`, out=None, err=None)

Seam 2’s default: argh’s type **whitelist**, footguns included.

`None` writes nothing. A generator, `list` or `tuple` writes one line per item.
*Everything else* – including a `dict`, a `set` and a `map` object – writes one
line, which is its `str`.

```pycon
>>> import io
>>> def show(result):
...     buffer = io.StringIO()
...     argh_egress(result, out=buffer)
...     return buffer.getvalue()
>>> show(['a', 'b'])
'a\nb\n'
>>> show({'a': 1, 'b': 2})
"{'a': 1, 'b': 2}\n"
>>> show(map(str, range(2)))
'<map object at 0x...>\n'
>>> show(None)
''
```

`err` is accepted and unused: it is part of the `cw.Egress` contract, so that
an egress which *does* write to the error stream is a drop-in replacement.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### cw.cli_name(name, `/`, `*`, hyphenate=True)

The one name-mangling rule, applied to commands, groups, flags and config keys.

ADR-0004 rule 2: derived names and the keys you address them by must go through the
*same* function, or a `config` written in one spelling silently misses a command
named in the other.

```pycon
>>> cli_name('git_ops'), cli_name('git_ops', hyphenate=False)
('git-ops', 'git_ops')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.command_name(func, `/`, `*`, hyphenate=True)

The command word for a callable: its `__name__`, with `_` becoming `-`.

```pycon
>>> def pack_go(): ...
>>> command_name(pack_go)
'pack-go'
```

Anything without a `__name__` – a `functools.partial`, a callable instance –
has no name to derive, and guessing one is how you ship the wrong CLI:

```pycon
>>> import functools
>>> command_name(functools.partial(pack_go))
Traceback (most recent call last):
  ...
TypeError: cannot derive a command name from functools.partial(...): it has no
__name__. Pass it explicitly with the mapping form: cw.dispatch({"my-command": obj})
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.commands_from(obj, `/`, `*`, convention=None, \_depth=0)

`obj` -> `{name: callable}`, with a nested mapping for each group.

* **Parameters:**
  * **obj** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Any of the six forms in this module’s docstring.
  * **convention** – Supplies `hyphenate_commands` and `hyphenate_groups`. Defaults to
    `cw.ARGH`.
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]
* **Returns:**
  A mapping of command-line name to callable, whose values may themselves be such a
  mapping – one level deep, no further.

A mapping value that is itself a mapping or a list is a group, which is how `t/xa`
gets two different commands both called `list`:

```pycon
>>> def list_cmd(): ...
>>> def archive_list_cmd(): ...
>>> tree = commands_from({'list': list_cmd,
...                       'archive': {'list': archive_list_cmd}})
>>> {name: sorted(value) if isinstance(value, dict) else value.__name__
...  for name, value in tree.items()}
{'list': 'list_cmd', 'archive': ['list']}
```

Group names are **verbatim** under `cw.ARGH` – `priv git_ops` is a string in
priv’s own README – and hyphenated under `cw.MODERN`:

```pycon
>>> import cw
>>> def g(): ...
>>> list(commands_from({'git_ops': [g]}))
['git_ops']
>>> list(commands_from({'git_ops': [g]}, convention=cw.MODERN))
['git-ops']
```

A zero-argument factory that *returns* commands is not called for you, because there is
no way to tell one from a command that happens to take no arguments – and Python
already has parentheses:

```pycon
>>> def dispatch_funcs():
...     return [g]
>>> list(commands_from({'git_ops': dispatch_funcs()}))
['git_ops']
```

A list of attribute *names* – `priv.__all__` is 47 strings – is refused, with the
two spellings that do work:

```pycon
>>> commands_from(['ls', 'rm'])
Traceback (most recent call last):
  ...
cw.commands.CommandTreeError: 'ls' is a string, and a list of strings is ambiguous: it
could be attribute names or object references. Pass the module itself (its __all__ is
used), or spell the mapping: {name: getattr(module, name) for name in module.__all__}.
```

### cw.confirm(action, `/`, `*`, default=None, skip=False, in_=None, out=None)

A `y/n` prompt, reproducing `argh.confirm` – the fleet’s one interaction use.

* **Parameters:**
  * **action** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What is about to happen, phrased as the subject of a question.
  * **default** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – What an empty or unrecognised answer means. `None` means “keep asking
    while the answer is empty, and return `None` if it is unrecognised”.
  * **skip** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Return `default` without prompting – for a `--yes` flag.
  * **in_** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where the answer is read from. Defaults to [`sys.stdin`](https://docs.python.org/3/library/sys.html#sys.stdin), resolved now.
  * **out** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where the prompt is written. Defaults to [`sys.stdout`](https://docs.python.org/3/library/sys.html#sys.stdout), resolved now.
* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool)]

```pycon
>>> import io
>>> out = io.StringIO()
>>> confirm('Delete everything', in_=io.StringIO('y\n'), out=out)
True
>>> out.getvalue()
'Delete everything? (y/n)'
```

A default is shown by which letter is capitalised, and is what an empty answer means:

```pycon
>>> confirm('Proceed', default=True, in_=io.StringIO('\n'), out=io.StringIO())
True
>>> confirm('Proceed', default=False, in_=io.StringIO('\n'), out=io.StringIO())
False
```

`skip=True` is how a `--yes` flag is spelt; nothing is read and nothing is written:

```pycon
>>> confirm('Proceed', default=True, skip=True) is True
True
```

Unlike the streams, the *questions* are not a seam: this is a y/n prompt, and anything
richer is the caller’s own code.

### cw.dispatch(obj, argv=None, \*, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), decode=None, egress=None, out=None, err=None, standalone=True, completion=True, \*\*parser_kwargs)

The front door: `dispatch == run o mk_parser`.

Everything [`mk_parser()`](_autosummary/cw.html.md#cw.mk_parser) and [`run()`](_autosummary/cw.html.md#cw.run) take, in one call. The console-script
idiom is:

```default
def main():
    raise SystemExit(cw.dispatch(COMMANDS, prog='priv'))
```

and the house dispatch – the thing that makes a project’s per-call configs shrink to
nothing – is [`functools.partial()`](https://docs.python.org/3/library/functools.html#functools.partial), not a cw-specific binder:

```default
dispatch = functools.partial(cw.dispatch, convention=cw.MODERN, prog='priv')
```

```pycon
>>> import cw, io
>>> def add(a: int, b: int):
...     return a + b
>>> out = io.StringIO()
>>> cw.dispatch(add, ['2', '3'], out=out)
0
>>> out.getvalue()
'5\n'
```

A usage error is argparse’s, and keeps argparse’s exit code – which matters, because a
console script that starts exiting 0 on a bad command line breaks every CI step that
checks it:

```pycon
>>> cw.dispatch(add, ['nope'], out=io.StringIO(), err=io.StringIO())
2
```

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### cw.enable_completion(parser, `/`, `*`, silent=True)

Offer `parser` to `argcomplete`, if it is installed.

* **Parameters:**
  * **parser** ([`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)) – The parser to complete against. A plain `ArgumentParser` – which is what
    `argcomplete.autocomplete` is typed for, and the reason cw never subclasses.
  * **silent** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Swallow the `ImportError` when `argcomplete` is absent, which is the
    point: completion is an optional extra (`pip install 'cw[completion]'`) and a
    CLI must run without it. `silent=False` re-raises, for a script that means to
    require it.
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  Whether completion was enabled.

The import is inside the function on purpose. `import cw` costs stdlib only, and a
module-scope third-party import here would quietly undo that for all 66 console
scripts. There is a test that greps for it.

```pycon
>>> import argparse
>>> from cw.cli import enable_completion
>>> enable_completion(argparse.ArgumentParser()) in (True, False)
True
```

### cw.iterable_egress(result, `*`, out=None, err=None)

`cw.MODERN`’s egress: the `Iterable` protocol instead of argh’s whitelist.

A `map`, a `set`, a `dict_keys` – anything iterable that is not a `str`,
`bytes` or `Mapping` – writes one line per item.

```pycon
>>> import io
>>> def show(result):
...     buffer = io.StringIO()
...     iterable_egress(result, out=buffer)
...     return buffer.getvalue()
>>> show(map(str, range(2)))
'0\n1\n'
>>> show({'a': 1})
"{'a': 1}\n"
>>> show('one line')
'one line\n'
```

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### cw.json_egress(result, `*`, out=None, err=None, indent=2, dumps=None, passthrough=())

One JSON document, for a command whose result is data rather than lines.

`dumps` is the encoder, `(result) -> str` (default `json.dumps(result,
indent=indent, default=str)`; `indent` is ignored when you pass your own), so a
host with a strict encoder (`NaN` as `null`, numpy values as Python) plugs it in.
A result that is an instance of one of the `passthrough` types is printed with
`str`, unencoded: `passthrough=(str,)` lets a command that returns a file path
be used as `$(cli report ...)`.

An iterator is materialised first (JSON has no streaming form), and anything JSON does
not know is rendered with `str` rather than raising – which is what
`t/xa/xa/cli.py`’s hand-rolled version does, and it is the behaviour a CLI wants.

```pycon
>>> import io
>>> buffer = io.StringIO()
>>> json_egress({'b': 1, 'a': [2, 3]}, out=buffer, indent=None)
0
>>> buffer.getvalue()
'{"b": 1, "a": [2, 3]}\n'
```

```pycon
>>> buffer = io.StringIO()
>>> _ = json_egress(iter('ab'), out=buffer, indent=None)
>>> buffer.getvalue()
'["a", "b"]\n'
```

```pycon
>>> buffer = io.StringIO()
>>> _ = json_egress('/p.md', out=buffer, passthrough=(str,))
>>> buffer.getvalue()
'/p.md\n'
>>> _ = json_egress({'a': 1}, out=buffer, dumps=lambda r: 'custom')
>>> buffer.getvalue()
'/p.md\ncustom\n'
```

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### cw.mk_parser(obj, /, \*, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), decode=None, \*\*parser_kwargs)

Build the parser `obj` describes. No parsing, no I/O, no side effects.

* **Parameters:**
  * **obj** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – A callable, a list, a mapping, a module, or a `'pkg.mod:name'` reference –
    see [`cw.commands`](_autosummary/cw.commands.html.md#module-cw.commands) for what each one means.
  * **config** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)]) – This call’s particulars, keyed the way you address the thing on the command
    line: `{param: add_argument_kwargs}` for a single command,
    `{command: {param: ...}}` for several, nested once more for a group.
  * **convention** ([`Convention`](_autosummary/cw.convention.html.md#cw.convention.Convention)) – What the defaults ARE. `cw.ARGH` by default.
  * **decode** – Seam 1, overriding `convention.decode` when given.
  * **parser_kwargs** – Passed verbatim to [`argparse.ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser) –
    `prog`, `description`, `epilog`, `formatter_class`, `allow_abbrev`.
* **Return type:**
  [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)
* **Returns:**
  A plain [`argparse.ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser). Not a subclass – see the module
  docstring for why that is load-bearing.

```pycon
>>> import argparse, cw
>>> def ls(path='.'): ...
>>> type(cw.mk_parser(ls)) is argparse.ArgumentParser
True
```

A single callable is one command with no command word; anything else is subcommands:

```pycon
>>> cw.mk_parser(ls, prog='x').format_usage()
'usage: x [-h] [-p PATH]\n'
>>> cw.mk_parser([ls], prog='x').format_usage()
'usage: x [-h] {ls} ...\n'
```

Completion is **not** fired here. `argcomplete.autocomplete()` reads the
environment and may exit the process, and `mk_parser` is what a test inspects; so
completion happens in [`run()`](_autosummary/cw.html.md#cw.run), which is also where argh does it.

### cw.modern_decode(param, hint)

Seam 1’s shipped alternative: `Optional[X]`, `Enum` and `pathlib` support.

Composition is fall-through, not a registry: three `if`s and then
`return argh_decode(param, hint)`. Nothing to register, nothing to order.

`Optional[X]` is unwrapped to `X` rather than read as “the first member wins”,
which is the single most useful difference: under argh, `n: int | None = None`
quietly becomes `nargs='?'`.

```pycon
>>> p = inspect.Parameter('x', inspect.Parameter.KEYWORD_ONLY)
>>> modern_decode(p, typing.Optional[int]) == {'type': int}
True
>>> modern_decode(p, pathlib.Path) == {'type': pathlib.Path}
True
>>> class Colour(enum.Enum):
...     RED = 'r'
>>> decoded = modern_decode(p, Colour)
>>> decoded['type']('RED'), decoded['type']('r')
(<Colour.RED: 'r'>, <Colour.RED: 'r'>)
```

The help column advertises what the converter accepts, rather than member `repr`s
the converter would reject:

```pycon
>>> decoded['metavar']
'{RED}'
```

Abstract sequence interfaces mean what they say, which argh-compatible mode
cannot do — argh recognises `list` and nothing else:

```pycon
>>> modern_decode(p, typing.Sequence[str]) == {'nargs': '*', 'type': str}
True
>>> argh_decode(p, typing.Sequence[str])
{}
```

* **Return type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### cw.parse_ast_spec(func_spec)

Parse AST-formatted function call specification.

Expected format: ‘function_name(arg1=value1, arg2=value2)’

* **Parameters:**
  **func_spec** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – String representing a function call with keyword arguments
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  Tuple of (function_name, parameters_dict)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If the expression is malformed or unsafe

### Examples

```pycon
>>> parse_ast_spec('len()')
('len', {})
```

```pycon
>>> parse_ast_spec('str.replace(old="a", new="b")')
('str.replace', {'old': 'a', 'new': 'b'})
```

```pycon
>>> parse_ast_spec('range(start=0, stop=10)')
('range', {'start': 0, 'stop': 10})
```

### cw.parse_json_spec(func_spec)

Parse JSON-formatted function specification.

Expected format: ‘{“func”: “function_name”, “params”: {“key”: “value”}}’

* **Parameters:**
  **func_spec** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – JSON string with func and params keys
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  Tuple of (function_name, parameters_dict)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If JSON is malformed or missing required keys

### Examples

```pycon
>>> parse_json_spec('{"func": "len", "params": {}}')
('len', {})
```

```pycon
>>> parse_json_spec('{"func": "str.replace", "params": {"old": "a", "new": "b"}}')
('str.replace', {'old': 'a', 'new': 'b'})
```

### cw.parse_spec_with_dot_path(func_spec)

Default parser for simple dot-path function specifications.

Validates that func_spec is a dot path (`'pkg.mod.name'`) or a colon reference
(`'pkg.mod:name'`) – word characters and dots, with at most one colon – then
returns it as-is with empty kwargs.

* **Parameters:**
  **func_spec** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Function specification string
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  Tuple of (function_key, kwargs_dict)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If func_spec contains invalid characters

### Examples

```pycon
>>> parse_spec_with_dot_path('os.path.join')
('os.path.join', {})
```

```pycon
>>> parse_spec_with_dot_path('len')
('len', {})
```

```pycon
>>> parse_spec_with_dot_path('os.path:join')
('os.path:join', {})
```

### cw.resolve_func_from_dot_path(dot_path)

Resolve a function from a dot-separated import path.

Both spellings of a reference are accepted: the dot path this function is named
after, and the `'pkg.mod:name'` colon form the rest of cw documents (see
[`cw.commands.import_object()`](_autosummary/cw.commands.html.md#cw.commands.import_object)). The colon form is the unambiguous one – it
says where the module ends and the attribute path begins.

* **Parameters:**
  **dot_path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – String like ‘os.path.join’, ‘builtins.len’, ‘str.upper’, or the
  colon form ‘os.path:join’ / ‘json:JSONDecoder.decode’
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)
* **Returns:**
  The resolved callable function
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If the path cannot be resolved to a callable

### Examples

```pycon
>>> import os.path
>>> join_func = resolve_func_from_dot_path('os.path.join')
>>> join_func('a', 'b') == os.path.join('a', 'b')   # a separator, whichever OS
True
```

```pycon
>>> len_func = resolve_func_from_dot_path('builtins.len')
>>> len_func([1, 2, 3])
3
```

```pycon
>>> upper_func = resolve_func_from_dot_path('str.upper')
>>> upper_func('hello')
'HELLO'
```

The colon form resolves to the very same object:

```pycon
>>> resolve_func_from_dot_path('os.path:join') is os.path.join
True
>>> resolve_func_from_dot_path('json:JSONDecoder.decode')
<function JSONDecoder.decode at ...>
```

### cw.resolve_to_function(func_spec, func_key_and_kwargs=<function parse_ast_spec>, get_func=<function resolve_func_from_dot_path>)

Resolve various function specifications into callable functions.

This is the main entry point for function resolution. It handles:

- Direct callable objects (returned as-is)
- String specifications parsed via func_key_and_kwargs
- Function lookup via get_func
- Parameter binding via functools.partial

* **Parameters:**
  * **func_spec** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable), `FuncSpec`]) – Function specification (callable, string, etc.)
  * **func_key_and_kwargs** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`FuncSpec`], [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[`FuncKey`, [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]) – Parser function to extract key and params from spec.
    By default, will parse dot-path function names and call expressions.
  * **get_func** ([`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[`FuncKey`, [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)] | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`FuncKey`], [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)]) – Function or mapping to resolve function keys to callables
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)
* **Returns:**
  Resolved callable function, potentially with bound parameters
* **Raises:**
  * [**TypeError**](https://docs.python.org/3/builtins/exceptions.html#TypeError) – If func_spec type is unsupported or resolved function not callable
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If function resolution fails

### Examples

```pycon
>>> # Direct callable
>>> resolve_to_function(len)
<built-in function len>
```

```pycon
>>> # Simple string (dot path)
>>> length_func = resolve_to_function('builtins.len')
>>> length_func([1, 2, 3])
3
```

```pycon
>>> # JSON format
>>> json_func = resolve_to_function(
...     '{"func": "builtins.len", "params": {}}',
...     parse_json_spec
... )
>>> json_func([1, 2, 3])
3
```

```pycon
>>> # AST format
>>> ast_func = resolve_to_function('str.upper()', parse_ast_spec)
>>> ast_func('hello')
'HELLO'
```

```pycon
>>> # Colon reference -- the spelling the rest of cw documents
>>> import os.path
>>> resolve_to_function('os.path:join') is os.path.join
True
```

### cw.resource_inputs(func, resource, \*, default_ingress=<function resolve_to_function>)

Wrap a function to source specified inputs through configurable resolvers.

This decorator transforms specified function arguments using resolver functions,
making it particularly useful for CLI contexts where string inputs need to be
resolved to actual objects/functions.

* **Parameters:**
  * **func** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – The function to wrap
  * **resource** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`None`](https://docs.python.org/3/builtins/constants.html#None) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – 

    Dict mapping parameter names to resource specifications:
    - None: use default_ingress (resolve_to_function by default)
    - Callable: use the callable directly as resolver
    - Dict: use as kwargs for partial(default_ingress, \*\*dict)
  * **default_ingress** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – Default resolver function (default: resolve_to_function)
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)
* **Returns:**
  Wrapped function with resource resolution applied to specified parameters

### Examples

```pycon
>>> def func(apple, banana, carrot):
...     return f"{apple=}, {banana=}, {carrot=}"
>>>
>>> from cw.resolution import parse_ast_spec
>>> function_store = {'a': lambda: 1, 'b': lambda: 2}
>>>
>>> wrapped_func = resource_inputs(
...     func,
...     resource=dict(
...         apple=None,  # Use default resolve_to_function
...         carrot=dict(
...             func_key_and_kwargs=parse_ast_spec,
...             get_func=function_store.get
...         )
...     )
... )
>>>
```

Now apple will be resolved via resolve_to_function
carrot will be resolved via resolve_to_function with custom params
banana remains unchanged (passed through as-is)

```pycon
>>> # apple='builtins.len' -> resolve_to_function('builtins.len') -> len function
>>> # banana='test' -> unchanged (no resource specified)
>>> # carrot='a()' -> parsed as AST, resolved via function_store
>>> result = wrapped_func('builtins.len', 'test', 'a()')
>>> 'apple=<built-in function len>' in result
True
>>> "banana='test'" in result
True
>>> 'carrot=<function' in result and 'lambda' in result
True
```

### cw.run(parser, argv=None, `*`, config=None, convention=None, egress=None, out=None, err=None, standalone=True, completion=True)

Parse `argv` with `parser`, call the command it names, and report.

* **Parameters:**
  * **parser** ([`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)) – Any parser – one from [`mk_parser()`](_autosummary/cw.html.md#cw.mk_parser), or a hand-built one that has been
    given a function by [`set_default_command()`](_autosummary/cw.html.md#cw.set_default_command).
  * **argv** – The argument strings. `None` means [`sys.argv`](https://docs.python.org/3/library/sys.html#sys.argv) `[1:]`. Keyword or
    positional: four fleet call sites spell it as a keyword.
  * **config** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)]) – Per-parameter particulars, when they were not given at build time. Only the
    `codec=` entries can still take effect this late; the rest is token grammar
    and is already in the parser.
  * **convention** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Convention`](_autosummary/cw.convention.html.md#cw.convention.Convention)]) – Overrides the one the parser was built with – which is what supplies
    `egress` when you do not pass one.
  * **egress** – Seam 2, overriding `convention.egress` when given.
  * **out** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where results go. `None` means [`sys.stdout`](https://docs.python.org/3/library/sys.html#sys.stdout), resolved **now**.
  * **err** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where an expected failure goes. `None` means [`sys.stderr`](https://docs.python.org/3/library/sys.html#sys.stderr), now.
  * **standalone** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – `True` prints and returns an exit code; `False` returns the
    function’s own value and lets everything propagate.
  * **completion** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Offer the parser to `argcomplete` before parsing, as argh does.
* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)
* **Returns:**
  An `int` exit code when `standalone`, else whatever the command returned.

The convention travels with the parser, so flipping to `cw.MODERN` stays one act
even when the build and the run are two calls:

```pycon
>>> import cw, io
>>> def counted():
...     return map(str, range(2))
>>> parser = cw.mk_parser(counted, convention=cw.MODERN)
>>> out = io.StringIO()
>>> cw.run(parser, [], out=out)
0
>>> out.getvalue()
'0\n1\n'
```

Where the environment variable `OBSERVER_ENV`, or the person’s own file
(`observers()`), names a function, it is told the program, the command and the exit
code once the command has ended (ADR-0009).

An expected failure is one line and an exit code; an unexpected one keeps its
traceback, because a bug deserves one:

```pycon
>>> err = io.StringIO()
>>> def risky():
...     raise cw.CommandError('no such pipeline', code=3)
>>> cw.dispatch(risky, [], err=err)
3
>>> err.getvalue()
'CommandError: no such pipeline\n'
```

### cw.set_default_command(parser, func, /, \*, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), command=None)

Bind one function to `parser`: add its arguments, and stash how to call it.

This is what makes `run`’s reason for existing true – a repo can hand-build a
parser, `add_argument` to it, bind a function here, and still get cw’s ingress and
egress:

```pycon
>>> import argparse, cw, io
>>> from cw.cli import set_default_command
>>> parser = argparse.ArgumentParser(prog='count')
>>> def tally(word, *, times=1):
...     return [word] * times
>>> _ = set_default_command(parser, tally)
>>> out = io.StringIO()
>>> cw.run(parser, ['hi', '-t', '2'], out=out)
0
>>> out.getvalue()
'hi\nhi\n'
```

The function’s docstring becomes the parser’s description, unless the parser already
has one – argh’s rule, and it is what lets `description=` override it.

`command` is the command word this function is bound to, when there is one. It is used
only in messages – it is what lets the `functools.partial` warning print the
`config` key you would actually paste rather than a `'<command>'` placeholder – so
a caller binding a single command has no reason to pass it.

* **Return type:**
  [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)

### cw.write_lines(lines, `/`, `*`, out=None, flush=True)

Write `str(line) + '\n'` for each item, **lazily**.

Laziness is observable and is D2 row 18: a generator command that yields two lines and
then prompts must have those two lines on screen before the prompt. So the iterable is
never materialised, and each line is flushed as it is written (argh’s `always_flush`,
which defaults on).

```pycon
>>> import io
>>> buffer = io.StringIO()
>>> write_lines(iter([1, None, 'three']), out=buffer)
>>> buffer.getvalue()
'1\nNone\nthree\n'
```

Laziness, shown rather than asserted – the first line is on the stream before the
second one has been computed:

```pycon
>>> buffer = io.StringIO()
>>> def two_lines():
...     yield 'first'
...     print(f'(the stream already holds {buffer.getvalue()!r})')
...     yield 'second'
>>> write_lines(two_lines(), out=buffer)
(the stream already holds 'first\n')
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### Modules

| [`audit`](_autosummary/cw.audit.html.md#module-cw.audit)           | Audit a migrated source tree for what is left of `argh`.                              |
|----------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`base`](_autosummary/cw.base.html.md#module-cw.base)             | The small vocabulary cw's other modules share: sentinels, errors, and help rendering. |
| [`cli`](_autosummary/cw.cli.html.md#module-cw.cli)               | The argparse surface: building a parser, and running one.                             |
| [`commands`](_autosummary/cw.commands.html.md#module-cw.commands)     | Turning an object into the `{name: callable}` tree a parser is built from.            |
| [`compat`](_autosummary/cw.compat.html.md#module-cw.compat)         | Transitional argh shim: a one-line import change retires a repo.                      |
| [`convention`](_autosummary/cw.convention.html.md#module-cw.convention) | What cw's defaults ARE, as one frozen value per context.                              |
| [`docstring`](_autosummary/cw.docstring.html.md#module-cw.docstring)   | Per-parameter help from a Google-style `Args:` docstring section.                     |
| [`egress`](_autosummary/cw.egress.html.md#module-cw.egress)         | Result to stdout: how a function's return value becomes lines and an exit code.       |
| [`grammar`](_autosummary/cw.grammar.html.md#module-cw.grammar)       | How a Python signature becomes command-line arguments.                                |
| [`ingress`](_autosummary/cw.ingress.html.md#module-cw.ingress)       | Namespace to call: the lines that honour `/`, `*args`, `*` and `**kwargs`.            |
| [`resolution`](_autosummary/cw.resolution.html.md#module-cw.resolution) | Function resolution utilities for CLI parameterization.                               |
| [`testing`](_autosummary/cw.testing.html.md#module-cw.testing)       | Record a CLI's behaviour before a migration and assert it after.                      |


# _autosummary/cw.audit.html.md

# cw.audit

Audit a migrated source tree for what is left of `argh`.

Every other gate cw offers is blind to a *residual* `argh` by construction:
`cw.testing` goldens characterize `--help` (a `CommandError` fires after dispatch,
past anything a help corpus reaches), `python -m cw specs` looks at one signature, and
`cw.compat` only helps a module that switched to `from cw import compat as argh`. This
module is the gate that reads the *source*, so a migration can be called finished by a
check that runs in CI instead of by a prose warning.

Five checks, each with a stable code:

`import`
: `import argh` / `from argh import ...` anywhere. The headline check.

`command-error`
: `from argh import CommandError` (or `argh.CommandError` through an alias). The one
  residual that silently changes runtime behaviour rather than merely failing to import:
  `argh.CommandError is cw.CommandError` is `False`, so a raise of the former escapes
  `cw.run` as a traceback where argh printed `CommandError: <msg>` and exited 1.

`dispatch`
: A live `argh.dispatch*` / `ArghParser` / `EntryPoint` call, including under
  `if __name__ == "__main__"` (which looks dead and is not: `python -m pkg.mod` runs it).

`dependency`
: `argh` declared in `pyproject.toml` / `setup.cfg` / `setup.py` / `Pipfile` /
  `tox.ini` / `environment.yml` / `requirements*.txt` / `requirements*.lock`
  (also as a direct wheel or sdist link; the licence-exposure-only case when nothing imports it).

`discarded-exit`
: `cw.dispatch(...)` as a bare statement. cw *returns* the exit code where argh exited
  itself, so dropping it turns every non-zero exit into 0. Calls that pass `out=` /
  `err=` or `standalone=False` are capturing output (a test), and are not flagged,
  nor is anything in a test file.

`unparsable`
: A file that could not be read or parsed (Python 2, syntax newer than the interpreter
  running the audit, a NUL byte, absurd nesting). It fails the gate rather than being
  skipped: an audit cannot vouch for what it did not read. Exclude the directory.

Nothing here imports `argh`, or anything but the standard library: it reads files, and
the answer is the same whether or not `argh` is installed on the machine running it.

```pycon
>>> src = "from argh import CommandError\n"
>>> [(f.line, f.code) for f in audit_source(src)]
[(1, 'command-error'), (1, 'import')]
>>> [f.code for f in audit_source("import argh\nargh.dispatch_commands([f])\n")]
['import', 'dispatch']
>>> audit_source("from cw import compat as argh\nargh.dispatch_commands([f])\n")
[]
```

A line can opt out, for the rare place that is *meant* to touch real argh (a parity test):

```default
import argh  # cw-audit: ignore
```

Run it on a tree:

```default
python -m cw audit .
```

or gate on it in a consumer’s own test suite:

```default
def test_no_residual_argh():
    from cw.audit import assert_no_argh
    assert_no_argh(Path(__file__).parents[1])
```

### Module Attributes

| [`IGNORE_PRAGMA`](_autosummary/cw.audit.html.md#cw.audit.IGNORE_PRAGMA)            | The comment that exempts its line (any line of a multi-line statement).   |
|---------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`DEFAULT_EXCLUDE_DIRS`](_autosummary/cw.audit.html.md#cw.audit.DEFAULT_EXCLUDE_DIRS)     | Directory names never worth descending into, at any depth.                |
| [`DEFAULT_EXCLUDE_TOP_DIRS`](_autosummary/cw.audit.html.md#cw.audit.DEFAULT_EXCLUDE_TOP_DIRS) | Directory names skipped only directly under the audited root.             |

### Functions

| [`audit`](_autosummary/cw.audit.html.md#cw.audit.audit)([path, exclude_dirs, exclude_top_dirs])     | Audit a file or a source tree; return every residual `argh` finding.       |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------|
| [`audit_source`](_autosummary/cw.audit.html.md#cw.audit.audit_source)(source, \*[, path])                  | Findings for one Python source (text or bytes), sorted by line.            |
| [`audit_dependencies`](_autosummary/cw.audit.html.md#cw.audit.audit_dependencies)(text, \*[, path, always, ...]) | Findings for `argh` declared as a requirement in one metadata file's text. |
| [`format_findings`](_autosummary/cw.audit.html.md#cw.audit.format_findings)(findings)                         | The report: one `path:line: code: message` per finding, or the all-clear.  |
| [`assert_no_argh`](_autosummary/cw.audit.html.md#cw.audit.assert_no_argh)([path])                            | Raise `AssertionError` listing every residual `argh` under `path`.         |

### Classes

| [`Finding`](_autosummary/cw.audit.html.md#cw.audit.Finding)(path, line, code, message)   | One residual: where it is, which check found it, and what to do.   |
|---------------------------------------------------------------------------------------|--------------------------------------------------------------------|

### cw.audit.DEFAULT_EXCLUDE_DIRS *= frozenset({'.git', '.hg', '.mypy_cache', '.nox', '.pytest_cache', '.ruff_cache', '.tox', '_\_pycache_\_', 'node_modules', 'site-packages'})*

Directory names never worth descending into, at any depth.

### cw.audit.DEFAULT_EXCLUDE_TOP_DIRS *= frozenset({'.venv', 'build', 'dist', 'env', 'venv'})*

Directory names skipped only directly under the audited root. Deeper they are ordinary
package names (`pkg/build/`, `pkg/env/`), so skipping them there would hide source.
Any directory holding a `pyvenv.cfg` is a virtualenv wherever it is.

### *class* cw.audit.Finding(path, line, code, message)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One residual: where it is, which check found it, and what to do.

```pycon
>>> str(Finding("a.py", 3, "import", "argh is imported"))
'a.py:3: import: argh is imported'
```

### cw.audit.IGNORE_PRAGMA *= 'cw-audit: ignore'*

The comment that exempts its line (any line of a multi-line statement).

### cw.audit.assert_no_argh(path='.', \*\*kwargs)

Raise `AssertionError` listing every residual `argh` under `path`.

The consumer-side gate: one line in a test suite makes a half-finished migration a red
build. Keyword arguments go to [`audit()`](_autosummary/cw.audit.html.md#cw.audit.audit).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### cw.audit.audit(path='.', `*`, exclude_dirs=frozenset({'.git', '.hg', '.mypy_cache', '.nox', '.pytest_cache', '.ruff_cache', '.tox', '_\_pycache_\_', 'node_modules', 'site-packages'}), exclude_top_dirs=frozenset({'.venv', 'build', 'dist', 'env', 'venv'}))

Audit a file or a source tree; return every residual `argh` finding.

`path` may be a directory (walked), a Python file (any suffix when named explicitly; `.py`/`.pyi`/`.pyw` or a python
shebang when walked), or a metadata file.
`exclude_dirs` are skipped at any depth; `exclude_top_dirs` only directly under
`path` (`build`, `dist`, `.venv`…). Symlinked directories are not followed,
and a directory with a `pyvenv.cfg` is a virtualenv. Paths in the findings are
relative to `path` when it is a directory. A file that cannot be read or parsed is an
`unparsable` finding, not silence.

```pycon
>>> import tempfile, pathlib
>>> with tempfile.TemporaryDirectory() as tmp:
...     root = pathlib.Path(tmp)
...     _ = (root / "m.py").write_text("from argh import CommandError\n")
...     _ = (root / "pyproject.toml").write_text('dependencies = ["argh"]\n')
...     [(f.path, f.code) for f in audit(root)]
[('m.py', 'command-error'), ('m.py', 'import'), ('pyproject.toml', 'dependency')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Finding`](_autosummary/cw.audit.html.md#cw.audit.Finding)]

### cw.audit.audit_dependencies(text, `*`, path='<string>', always=False, pipfile=False, conda=False)

Findings for `argh` declared as a requirement in one metadata file’s text.

`always` treats every line as a candidate (a `requirements.txt`); `pipfile` reads
`[packages]` / `[dev-packages]` tables; `conda` reads `- argh` list entries
(an `environment.yml`, including its nested `- pip:` list).

```pycon
>>> text = '[project]\nname = "argh"\ndependencies = ["argh>=0.31", "x"]\n'
>>> [(f.line, f.code) for f in audit_dependencies(text)]
[(3, 'dependency')]
>>> audit_dependencies('keywords = ["argh"]\ndependencies = ["arghh"]')
[]
>>> audit_dependencies('[tool.ruff.lint.isort]\nknown-third-party = ["argh"]')
[]
>>> [f.line for f in audit_dependencies("x\nargh>=0.26  # old\n", always=True)]
[2]
>>> [f.line for f in audit_dependencies('[tool.poetry.dependencies]\nargh = "^0.26"')]
[2]
>>> [f.line for f in audit_dependencies("[options]\ninstall_requires = argh")]
[2]
>>> [f.line for f in audit_dependencies('[packages]\nargh = "*"', pipfile=True)]
[2]
>>> [f.line for f in audit_dependencies("dependencies:\n  - argh=0.26\n  - x", conda=True)]
[2]
>>> [f.line for f in audit_dependencies("https://h/argh-0.26-py3-none-any.whl", always=True)]
[1]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Finding`](_autosummary/cw.audit.html.md#cw.audit.Finding)]

### cw.audit.audit_source(source, `*`, path='<string>')

Findings for one Python source (text or bytes), sorted by line.

A file that cannot be analysed yields a single `unparsable` finding rather than an
exception or silence: an audit that crashes on one bad file reports nothing about the
rest, and one that skips it cannot vouch for it.

```pycon
>>> audit_source("import argh as a\na.CommandError('x')")[1].code
'command-error'
>>> audit_source("import cw\ncw.dispatch(f)")[0].code
'discarded-exit'
>>> audit_source("import cw\nraise SystemExit(cw.dispatch(f))")
[]
>>> audit_source("import cw, io\ncw.dispatch(f, out=io.StringIO())")
[]
>>> audit_source("import argh  # cw-audit: ignore")
[]
>>> audit_source(b"\xef\xbb\xbfimport argh\n")[0].code
'import'
>>> audit_source("def (:")[0].code
'unparsable'
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Finding`](_autosummary/cw.audit.html.md#cw.audit.Finding)]

### cw.audit.format_findings(findings)

The report: one `path:line: code: message` per finding, or the all-clear.

```pycon
>>> format_findings([])
'no residual argh found.'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/cw.base.html.md

# cw.base

The small vocabulary cw’s other modules share: sentinels, errors, and help rendering.

This is the bottom of cw’s import graph. Everything else in `cw` imports from here and
nothing here imports from `cw`, so this module stays trivially cheap and trivially
testable.

What lives here:

`MISSING` / `HIDE`
: Two named singletons. `MISSING` means “no value was supplied”, which `None` cannot
  mean because `None` is an ordinary default. `HIDE` is the `config` value meaning
  “this parameter is not a command-line argument at all”.

`CommandError`
: The one exception a command may raise to say “this is an expected failure”: one line to
  stderr, no traceback, and an exit code.

`ArghHelpFormatter`
: The help look cw reproduces by default – a raw (unwrapped) description, and a help
  column that renders each parameter’s default with `repr`, `None` as `'-'`.

`Codec`
: The optional, per-parameter, *post-parse* decoder (the “ingress site”), for turning a
  token into something argparse’s `type=` must not be asked to build.

`Decode` / `Egress`
: The call contracts of two of cw’s three seams, named once so the rest of the package
  (and its users) can spell them.

```pycon
>>> HIDE
cw.HIDE
>>> CommandError('nope', code=7).code
7
```

### Module Attributes

| [`MISSING`](_autosummary/cw.base.html.md#cw.base.MISSING)         | "No value was supplied" -- distinct from `None`, which is an ordinary default value.                   |
|------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------|
| [`HIDE`](_autosummary/cw.base.html.md#cw.base.HIDE)            | A `config` value meaning "this parameter is not a command-line argument at all".                       |
| [`Decode`](_autosummary/cw.base.html.md#cw.base.Decode)          | Seam 1.                                                                                                |
| [`Egress`](_autosummary/cw.base.html.md#cw.base.Egress)          | Seam 2.                                                                                                |
| [`DFLT_ERROR_CODE`](_autosummary/cw.base.html.md#cw.base.DFLT_ERROR_CODE) | The exit code a [`CommandError`](_autosummary/cw.base.html.md#cw.base.CommandError) uses when none is given. |
| [`DFLT_HELP`](_autosummary/cw.base.html.md#cw.base.DFLT_HELP)       | The help string cw gives a parameter that has none, so its default shows in the help column.           |

### Classes

| [`ArghHelpFormatter`](_autosummary/cw.base.html.md#cw.base.ArghHelpFormatter)(prog[, indent_increment, ...])   | The default help look: raw description, `repr`-ed defaults, `None` as `'-'`.   |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| [`Codec`](_autosummary/cw.base.html.md#cw.base.Codec)(decode[, passthrough])                       | A per-parameter, post-parse decoder for one parameter (the "ingress site").    |

### Exceptions

| [`CommandError`](_autosummary/cw.base.html.md#cw.base.CommandError)([message, code])   | An *expected* failure: one line to stderr, no traceback, `exit(code)`.   |
|----------------------------------------------------------------------------------|--------------------------------------------------------------------------|

### *class* cw.base.ArghHelpFormatter(prog, indent_increment=2, max_help_position=24, width=None)

Bases: [`ArgumentDefaultsHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentDefaultsHelpFormatter), [`RawDescriptionHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.RawDescriptionHelpFormatter)

The default help look: raw description, `repr`-ed defaults, `None` as `'-'`.

Three behaviours, all reproduced from recorded help output rather than transcribed from
any implementation:

1. the description and epilog are **not** re-wrapped (from
   [`argparse.RawDescriptionHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.RawDescriptionHelpFormatter));
2. a help string that does not already mention the default gets
   `' (default: ...)'` appended (from
   [`argparse.ArgumentDefaultsHelpFormatter`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentDefaultsHelpFormatter));
3. every `%(...)s` field in a help string is filled from the action, with three
   adjustments: a `default` renders as `repr(default)`, or as
   `NONE_IN_HELP` when it is `None`; anything carrying a `__name__`
   (a `type`, a callable default) renders as that name; and `choices` render
   joined by `CHOICES_SEPARATOR`.

The three class attributes below are the parametrization point – subclass and rebind
one to change the look, and pass your subclass as `formatter_class`.

```pycon
>>> import argparse
>>> parser = argparse.ArgumentParser(prog='demo', add_help=False,
...                                  formatter_class=ArghHelpFormatter)
>>> _ = parser.add_argument('--scale', default=None, help=DFLT_HELP)
>>> _ = parser.add_argument('--name', default='ann', help=DFLT_HELP)
>>> _ = parser.add_argument('--n', default=3, help=DFLT_HELP)
>>> _ = parser.add_argument('--flag', action='store_true', help=DFLT_HELP)
>>> collapsed = ' '.join(parser.format_help().split())
```

`None` is a dash, and every other default is its `repr`:

```pycon
>>> '--scale SCALE -' in collapsed
True
>>> "--name NAME 'ann'" in collapsed
True
>>> '--n N 3' in collapsed
True
>>> '--flag False' in collapsed
True
```

A help string of your own keeps the `ArgumentDefaultsHelpFormatter` suffix, and the
default in it is `repr`-ed too:

```pycon
>>> _ = parser.add_argument('--mine', default='e', help='an explicit help string')
>>> "an explicit help string (default: 'e')" in ' '.join(parser.format_help().split())
True
```

A `type` or a callable default renders by name rather than by `repr`:

```pycon
>>> parser = argparse.ArgumentParser(prog='demo', add_help=False,
...                                  formatter_class=ArghHelpFormatter)
>>> _ = parser.add_argument('--n', type=int, default=1, help='%(type)s')
>>> _ = parser.add_argument('--pick', choices=['a', 'b'], help='%(choices)s')
>>> collapsed = ' '.join(parser.format_help().split())
>>> '--n N int' in collapsed
True
>>> '--pick {a,b} a, b' in collapsed
True
```

#### CHOICES_SEPARATOR *= ', '*

What `choices` are joined by when a help string interpolates `%(choices)s`.

#### NONE_IN_HELP *= '-'*

What a `None` default renders as in the help column.

#### *static* render_default(obj, `/`)

How a non-`None` default is rendered. `repr`, so a `str` keeps its quotes and
is distinguishable from the bare word.

### *class* cw.base.Codec(decode, passthrough=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A per-parameter, post-parse decoder for one parameter (the “ingress site”).

argparse’s `type=` is the wrong place for a *semantic* decoder – one that maps a
token to something that is not a scalar – because argparse also applies `type=` to a
string `default` and to a `const`. A decoder that resolves names to objects would
therefore be handed the sentinel and the default too. So cw offers a second,
**opt-in**, per-parameter site, which runs after parsing.

Two fields and deliberately nothing else: `nargs` / `const` / `default` / `help`
/ flag spellings are *token grammar* and belong in `config`, next to every other
`add_argument` keyword.

* **Parameters:**
  * **decode** ([`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – `value -> value`. Called only on strings.
  * **passthrough** ([`Container`](https://docs.python.org/3/library/typing.html#typing.Container)) – Values `decode` must never see, so a sentinel can survive.

It applies if and only if the value is a `str`, which is argparse’s own `type=`
rule:

```pycon
>>> codec = Codec(decode=str.upper)
>>> codec('abc')
'ABC'
>>> codec(3)
3
>>> codec(None) is None
True
```

Elementwise for a list-valued (`nargs`) parameter:

```pycon
>>> codec(['a', 'b'])
['A', 'B']
```

And never on a passthrough value – which is what lets a sentinel survive:

```pycon
>>> pick = Codec(decode=str.upper, passthrough={'list'})
>>> pick('list'), pick('bass')
('list', 'BASS')
```

### *exception* cw.base.CommandError(message='', `*`, code=1)

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

An *expected* failure: one line to stderr, no traceback, `exit(code)`.

Anything else a command raises keeps its traceback, because an unexpected failure is a
bug and a bug deserves one.

* **Parameters:**
  * **message** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The single line written to the error stream.
  * **code** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The process exit code. Keyword-only.

```pycon
>>> err = CommandError('no such thing')
>>> str(err), err.code
('no such thing', 1)
>>> CommandError('bad config', code=7).code
7
```

It is an ordinary exception, so it raises and catches like one:

```pycon
>>> try:
...     raise CommandError('nope', code=3)
... except CommandError as err:
...     print(f'{err} -> exit {err.code}')
nope -> exit 3
```

### cw.base.DFLT_ERROR_CODE *= 1*

The exit code a [`CommandError`](_autosummary/cw.base.html.md#cw.base.CommandError) uses when none is given.

### cw.base.DFLT_HELP *= '%(default)s'*

The help string cw gives a parameter that has none, so its default shows in the help
column. Turned off by `Convention.default_in_help=False`.

### cw.base.Decode

Seam 1. `(parameter, hint) -> add_argument kwargs`.

Given a [`inspect.Parameter`](https://docs.python.org/3/library/inspect.html#inspect.Parameter) and its type hint (whatever
`Convention.resolve_hints` decided a “hint” is), return one of:

* `None` – infer nothing for this parameter; argparse leaves the token a `str`;
* a callable – shorthand for `{'type': that_callable}`;
* a Mapping – *any* `add_argument` kwargs (`type`, `nargs`, `choices`,
  `action`, `const`, `required`, …).

The Mapping return is not optional generality: a type implies more than a converter
(`list[str]` implies `nargs='*'`, `Literal['a', 'b']` implies `choices`), so a
seam that could only return a callable could not carry the grammar it exists to carry.

alias of `Callable`[[[`Parameter`](https://docs.python.org/3/library/inspect.html#inspect.Parameter), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`None`](https://docs.python.org/3/builtins/constants.html#None) | `Callable`[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)] | [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

### cw.base.Egress

Seam 2. `(result, *, out, err) -> exit code`.

How a function’s return value becomes lines on a stream and a process exit code.

alias of `Callable`[[…], [`int`](https://docs.python.org/3/builtins/functions.html#int)]

### cw.base.HIDE *= cw.HIDE*

A `config` value meaning “this parameter is not a command-line argument at all”.

The function’s own default applies instead. Its v1 consumer is a
[`functools.partial()`](https://docs.python.org/3/library/functools.html#functools.partial) whose pre-bound keyword [`inspect.signature()`](https://docs.python.org/3/library/inspect.html#inspect.signature) still
re-exposes; `HIDE` is how you stop that keyword from becoming a flag.

`HIDE` is used rather than the spelling `config[param] = None` because `None` is a
perfectly ordinary default value, and overloading it would be a latent bug.

### cw.base.MISSING *= cw.MISSING*

“No value was supplied” – distinct from `None`, which is an ordinary default value.


# _autosummary/cw.cli.html.md

# cw.cli

The argparse surface: building a parser, and running one.

Three functions, and the third is the composition of the first two:

```default
parser = cw.mk_parser(obj, ...)        # build.  Pure: no parsing, no I/O.
code   = cw.run(parser, argv, ...)     # parse, call, print, return an exit code.
code   = cw.dispatch(obj, argv, ...)   # == run(mk_parser(obj))
```

[`mk_parser()`](_autosummary/cw.cli.html.md#cw.cli.mk_parser) returns a **plain** [`argparse.ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser), never a subclass.
That is load-bearing rather than tasteful: `argcomplete.autocomplete(argument_parser:
argparse.ArgumentParser, ...)` is argparse-typed at its signature, so eight fleet repos and
ten `# PYTHON_ARGCOMPLETE_OK` markers survive the migration untouched – which the one
fleet repo that moved to `typer` could not manage.

Because the parser is plain, cw cannot keep per-subcommand state on it as an attribute.
It travels instead in one reserved `set_defaults` key, [`RESERVED_DEST`](_autosummary/cw.cli.html.md#cw.cli.RESERVED_DEST), which
carries the target function, its ingress and the convention that built it. A parameter of
that name is an error naming the collision, never silent corruption.

```pycon
>>> import cw, io
>>> def greet(name, *, loudly=False):
...     '''Say hello.'''
...     return f'HELLO {name}' if loudly else f'hello {name}'
>>> out = io.StringIO()
>>> cw.dispatch(greet, ['world'], out=out)
0
>>> out.getvalue()
'hello world\n'
```

`standalone=False` turns the same call into an ordinary function call – nothing is
printed, nothing is caught, and you get the function’s own return value:

```pycon
>>> cw.dispatch(greet, ['world', '--loudly'], standalone=False)
'HELLO world'
```

### Module Attributes

| [`RESERVED_DEST`](_autosummary/cw.cli.html.md#cw.cli.RESERVED_DEST)   | The one `set_defaults` key cw reserves on the parsers it builds.   |
|------------------------------------------------------------------|--------------------------------------------------------------------|

### Functions

| [`mk_parser`](_autosummary/cw.cli.html.md#cw.cli.mk_parser)(obj, /, \*[, config, convention, ...])   | Build the parser `obj` describes.                                           |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`run`](_autosummary/cw.cli.html.md#cw.cli.run)(parser[, argv, config, convention, ...])       | Parse `argv` with `parser`, call the command it names, and report.          |
| [`dispatch`](_autosummary/cw.cli.html.md#cw.cli.dispatch)(obj[, argv, config, convention, ...])     | The front door: `dispatch == run o mk_parser`.                              |
| [`add_commands`](_autosummary/cw.cli.html.md#cw.cli.add_commands)(parser, obj, /, \*[, ...])            | Add `obj`'s commands to an existing parser, optionally under one group.     |
| [`set_default_command`](_autosummary/cw.cli.html.md#cw.cli.set_default_command)(parser, func, /, \*[, ...])    | Bind one function to `parser`: add its arguments, and stash how to call it. |
| [`enable_completion`](_autosummary/cw.cli.html.md#cw.cli.enable_completion)(parser, /, \*[, silent])         | Offer `parser` to `argcomplete`, if it is installed.                        |

### Exceptions

| [`BoundKeywordWarning`](_autosummary/cw.cli.html.md#cw.cli.BoundKeywordWarning)   | A `functools.partial`'s pre-bound keyword is still exposed as a CLI option.   |
|------------------------------------------------------------------------|-------------------------------------------------------------------------------|

### *exception* cw.cli.BoundKeywordWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

A `functools.partial`’s pre-bound keyword is still exposed as a CLI option.

Its own category so that a repo which has decided the flag is fine can silence exactly
this warning without changing its CLI, and without silencing anything else:

```default
warnings.filterwarnings('ignore', category=cw.BoundKeywordWarning)
```

### cw.cli.RESERVED_DEST *= '_cw'*

The one `set_defaults` key cw reserves on the parsers it builds. Everything a built
parser needs to tell [`run()`](_autosummary/cw.cli.html.md#cw.cli.run) – which function this subcommand is, how to call it,
and under which convention – travels in it.

### cw.cli.add_commands(parser, obj, /, \*, group_name=None, namespace=None, group_kwargs=None, namespace_kwargs=None, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), decode=None)

Add `obj`’s commands to an existing parser, optionally under one group.

`namespace=` and `namespace_kwargs=` are argh’s pre-0.30 spellings of
`group_name=` and `group_kwargs=`. argh renamed them with no alias, which left four
fleet call sites passing a keyword nothing reads; accepting both revives them.

When `group_name` is given, `config` is keyed by *command* name – `config` always
has the same shape as the `obj` beside it, and here that `obj` is the group’s
members.

```pycon
>>> import argparse, cw
>>> from cw.cli import add_commands
>>> def status(): ...
>>> parser = argparse.ArgumentParser(prog='priv')
>>> _ = add_commands(parser, [status], group_name='git_ops')
>>> parser.format_usage()
'usage: priv [-h] {git_ops} ...\n'
```

`group_name` follows `convention.hyphenate_groups` exactly as a group derived from a
mapping key does, so `cw.MODERN` means one thing whichever spelling of a group you use:

```pycon
>>> parser = argparse.ArgumentParser(prog='priv')
>>> _ = add_commands(parser, [status], group_name='git_ops', convention=cw.MODERN)
>>> parser.format_usage()
'usage: priv [-h] {git-ops} ...\n'
```

`obj` is anything [`cw.dispatch()`](_autosummary/cw.html.md#cw.dispatch) takes, **a mapping included** – which is what
makes this the answer to “a group in the mapping form wants `title=`” (issue #31,
ADR-0008). Seed the parser with [`mk_parser()`](_autosummary/cw.cli.html.md#cw.cli.mk_parser) rather than `ArgumentParser()` so
the root gets cw’s formatter too, and remember that `cw.run` *returns* the exit code
rather than raising it:

```pycon
>>> parser = cw.mk_parser({'info': status}, prog='xa')
>>> _ = add_commands(parser, {'log': status}, group_name='archive',
...                  group_kwargs={'title': 'Postmortem archive'})
>>> parser.format_usage()
'usage: xa [-h] {info,archive} ...\n'
>>> 'Postmortem archive' in parser.format_help()
True
```

The group’s row in the **parent’s** `--help` is fed by `group_kwargs['title']`, and
only by that. `help` is accepted, forwarded to `add_subparsers` and rendered
nowhere – see `_add_group()`, which is where that is implemented and explained.

* **Return type:**
  [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)

### cw.cli.dispatch(obj, argv=None, \*, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), decode=None, egress=None, out=None, err=None, standalone=True, completion=True, \*\*parser_kwargs)

The front door: `dispatch == run o mk_parser`.

Everything [`mk_parser()`](_autosummary/cw.cli.html.md#cw.cli.mk_parser) and [`run()`](_autosummary/cw.cli.html.md#cw.cli.run) take, in one call. The console-script
idiom is:

```default
def main():
    raise SystemExit(cw.dispatch(COMMANDS, prog='priv'))
```

and the house dispatch – the thing that makes a project’s per-call configs shrink to
nothing – is [`functools.partial()`](https://docs.python.org/3/library/functools.html#functools.partial), not a cw-specific binder:

```default
dispatch = functools.partial(cw.dispatch, convention=cw.MODERN, prog='priv')
```

```pycon
>>> import cw, io
>>> def add(a: int, b: int):
...     return a + b
>>> out = io.StringIO()
>>> cw.dispatch(add, ['2', '3'], out=out)
0
>>> out.getvalue()
'5\n'
```

A usage error is argparse’s, and keeps argparse’s exit code – which matters, because a
console script that starts exiting 0 on a bad command line breaks every CI step that
checks it:

```pycon
>>> cw.dispatch(add, ['nope'], out=io.StringIO(), err=io.StringIO())
2
```

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### cw.cli.enable_completion(parser, `/`, `*`, silent=True)

Offer `parser` to `argcomplete`, if it is installed.

* **Parameters:**
  * **parser** ([`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)) – The parser to complete against. A plain `ArgumentParser` – which is what
    `argcomplete.autocomplete` is typed for, and the reason cw never subclasses.
  * **silent** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Swallow the `ImportError` when `argcomplete` is absent, which is the
    point: completion is an optional extra (`pip install 'cw[completion]'`) and a
    CLI must run without it. `silent=False` re-raises, for a script that means to
    require it.
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  Whether completion was enabled.

The import is inside the function on purpose. `import cw` costs stdlib only, and a
module-scope third-party import here would quietly undo that for all 66 console
scripts. There is a test that greps for it.

```pycon
>>> import argparse
>>> from cw.cli import enable_completion
>>> enable_completion(argparse.ArgumentParser()) in (True, False)
True
```

### cw.cli.mk_parser(obj, /, \*, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), decode=None, \*\*parser_kwargs)

Build the parser `obj` describes. No parsing, no I/O, no side effects.

* **Parameters:**
  * **obj** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – A callable, a list, a mapping, a module, or a `'pkg.mod:name'` reference –
    see [`cw.commands`](_autosummary/cw.commands.html.md#module-cw.commands) for what each one means.
  * **config** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)]) – This call’s particulars, keyed the way you address the thing on the command
    line: `{param: add_argument_kwargs}` for a single command,
    `{command: {param: ...}}` for several, nested once more for a group.
  * **convention** ([`Convention`](_autosummary/cw.convention.html.md#cw.convention.Convention)) – What the defaults ARE. `cw.ARGH` by default.
  * **decode** – Seam 1, overriding `convention.decode` when given.
  * **parser_kwargs** – Passed verbatim to [`argparse.ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser) –
    `prog`, `description`, `epilog`, `formatter_class`, `allow_abbrev`.
* **Return type:**
  [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)
* **Returns:**
  A plain [`argparse.ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser). Not a subclass – see the module
  docstring for why that is load-bearing.

```pycon
>>> import argparse, cw
>>> def ls(path='.'): ...
>>> type(cw.mk_parser(ls)) is argparse.ArgumentParser
True
```

A single callable is one command with no command word; anything else is subcommands:

```pycon
>>> cw.mk_parser(ls, prog='x').format_usage()
'usage: x [-h] [-p PATH]\n'
>>> cw.mk_parser([ls], prog='x').format_usage()
'usage: x [-h] {ls} ...\n'
```

Completion is **not** fired here. `argcomplete.autocomplete()` reads the
environment and may exit the process, and `mk_parser` is what a test inspects; so
completion happens in [`run()`](_autosummary/cw.cli.html.md#cw.cli.run), which is also where argh does it.

### cw.cli.run(parser, argv=None, `*`, config=None, convention=None, egress=None, out=None, err=None, standalone=True, completion=True)

Parse `argv` with `parser`, call the command it names, and report.

* **Parameters:**
  * **parser** ([`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)) – Any parser – one from [`mk_parser()`](_autosummary/cw.cli.html.md#cw.cli.mk_parser), or a hand-built one that has been
    given a function by [`set_default_command()`](_autosummary/cw.cli.html.md#cw.cli.set_default_command).
  * **argv** – The argument strings. `None` means [`sys.argv`](https://docs.python.org/3/library/sys.html#sys.argv) `[1:]`. Keyword or
    positional: four fleet call sites spell it as a keyword.
  * **config** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)]) – Per-parameter particulars, when they were not given at build time. Only the
    `codec=` entries can still take effect this late; the rest is token grammar
    and is already in the parser.
  * **convention** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Convention`](_autosummary/cw.convention.html.md#cw.convention.Convention)]) – Overrides the one the parser was built with – which is what supplies
    `egress` when you do not pass one.
  * **egress** – Seam 2, overriding `convention.egress` when given.
  * **out** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where results go. `None` means [`sys.stdout`](https://docs.python.org/3/library/sys.html#sys.stdout), resolved **now**.
  * **err** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where an expected failure goes. `None` means [`sys.stderr`](https://docs.python.org/3/library/sys.html#sys.stderr), now.
  * **standalone** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – `True` prints and returns an exit code; `False` returns the
    function’s own value and lets everything propagate.
  * **completion** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Offer the parser to `argcomplete` before parsing, as argh does.
* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)
* **Returns:**
  An `int` exit code when `standalone`, else whatever the command returned.

The convention travels with the parser, so flipping to `cw.MODERN` stays one act
even when the build and the run are two calls:

```pycon
>>> import cw, io
>>> def counted():
...     return map(str, range(2))
>>> parser = cw.mk_parser(counted, convention=cw.MODERN)
>>> out = io.StringIO()
>>> cw.run(parser, [], out=out)
0
>>> out.getvalue()
'0\n1\n'
```

Where the environment variable `OBSERVER_ENV`, or the person’s own file
(`observers()`), names a function, it is told the program, the command and the exit
code once the command has ended (ADR-0009).

An expected failure is one line and an exit code; an unexpected one keeps its
traceback, because a bug deserves one:

```pycon
>>> err = io.StringIO()
>>> def risky():
...     raise cw.CommandError('no such pipeline', code=3)
>>> cw.dispatch(risky, [], err=err)
3
>>> err.getvalue()
'CommandError: no such pipeline\n'
```

### cw.cli.set_default_command(parser, func, /, \*, config=None, convention=Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>), command=None)

Bind one function to `parser`: add its arguments, and stash how to call it.

This is what makes `run`’s reason for existing true – a repo can hand-build a
parser, `add_argument` to it, bind a function here, and still get cw’s ingress and
egress:

```pycon
>>> import argparse, cw, io
>>> from cw.cli import set_default_command
>>> parser = argparse.ArgumentParser(prog='count')
>>> def tally(word, *, times=1):
...     return [word] * times
>>> _ = set_default_command(parser, tally)
>>> out = io.StringIO()
>>> cw.run(parser, ['hi', '-t', '2'], out=out)
0
>>> out.getvalue()
'hi\nhi\n'
```

The function’s docstring becomes the parser’s description, unless the parser already
has one – argh’s rule, and it is what lets `description=` override it.

`command` is the command word this function is bound to, when there is one. It is used
only in messages – it is what lets the `functools.partial` warning print the
`config` key you would actually paste rather than a `'<command>'` placeholder – so
a caller binding a single command has no reason to pass it.

* **Return type:**
  [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)


# _autosummary/cw.commands.html.md

# cw.commands

Turning an object into the `{name: callable}` tree a parser is built from.

A function, a list, a mapping, a module, an instance, or a `'pkg.mod:name'` reference –
each has one meaning, and the meaning is decided by **the value, not by a string DSL**:

| `obj`                         | becomes                                                                                  |
|-------------------------------|------------------------------------------------------------------------------------------|
| any callable                  | **one command**, with no command word at all                                             |
| `[f, g]` – any iterable       | commands named from each `__name__`                                                      |
| `{'name': f}` – a mapping     | commands named **by the key**                                                            |
| `{'grp': <any of the above>}` | a **group**: a mapping or iterable *value* is a<br/>group, a callable value is a command |
| a module, or any other object | its public callable attributes; `__all__`, if<br/>present, is the name list              |
| `'pkg.mod:name'` – a string   | **always exactly one command**, imported lazily                                          |

Grouping is exactly one level deep – argh’s limit, and the fleet’s only two group users
(`t/xa` and `t/priv`) need exactly one.

```pycon
>>> def ls(path='.'): ...
>>> def rm(path): ...
>>> commands_from([ls, rm])
{'ls': <function ls at ...>, 'rm': <function rm at ...>}
```

\*\*The rule that makes `t/priv` work: a name from a mapping key or an `__all__` entry
wins over the function’s own `__name__``**, and then has ``hyphenate_commands` applied to
it like any other derived name. It is hardcoded and not configurable, because making it a
switch reintroduces exactly the ambiguity that produces the wrong name today:

```pycon
>>> import functools
>>> def packages_from_all_projects(project=None, *, config_type='setup.cfg'): ...
>>> partial = functools.partial(packages_from_all_projects, config_type='setup.cfg')
>>> list(commands_from({'packages_from_all_setup_cfgs': partial}))
['packages-from-all-setup-cfgs']
```

That is the correct name, and it was in the package’s `__all__` the whole time. Deriving
it from the `functools.partial` instead gives `packages-from-all-projects` – a command
that describes a different function – which is what the live CLI registers today and what
`i2.name_of_obj` also returns.

### Functions

| [`commands_from`](_autosummary/cw.commands.html.md#cw.commands.commands_from)(obj, /, \*[, convention, \_depth])   | `obj` -> `{name: callable}`, with a nested mapping for each group.   |
|-----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------|
| [`import_object`](_autosummary/cw.commands.html.md#cw.commands.import_object)(ref)                                 | `'pkg.mod:name'` -> the object, imported now.                        |

### Exceptions

| [`CommandTreeError`](_autosummary/cw.commands.html.md#cw.commands.CommandTreeError)   | `obj` does not describe a command tree, and guessing would ship a wrong CLI.   |
|---------------------------------------------------------------------|--------------------------------------------------------------------------------|

### *exception* cw.commands.CommandTreeError

Bases: [`TypeError`](https://docs.python.org/3/builtins/exceptions.html#TypeError)

`obj` does not describe a command tree, and guessing would ship a wrong CLI.

### cw.commands.commands_from(obj, `/`, `*`, convention=None, \_depth=0)

`obj` -> `{name: callable}`, with a nested mapping for each group.

* **Parameters:**
  * **obj** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Any of the six forms in this module’s docstring.
  * **convention** – Supplies `hyphenate_commands` and `hyphenate_groups`. Defaults to
    `cw.ARGH`.
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]
* **Returns:**
  A mapping of command-line name to callable, whose values may themselves be such a
  mapping – one level deep, no further.

A mapping value that is itself a mapping or a list is a group, which is how `t/xa`
gets two different commands both called `list`:

```pycon
>>> def list_cmd(): ...
>>> def archive_list_cmd(): ...
>>> tree = commands_from({'list': list_cmd,
...                       'archive': {'list': archive_list_cmd}})
>>> {name: sorted(value) if isinstance(value, dict) else value.__name__
...  for name, value in tree.items()}
{'list': 'list_cmd', 'archive': ['list']}
```

Group names are **verbatim** under `cw.ARGH` – `priv git_ops` is a string in
priv’s own README – and hyphenated under `cw.MODERN`:

```pycon
>>> import cw
>>> def g(): ...
>>> list(commands_from({'git_ops': [g]}))
['git_ops']
>>> list(commands_from({'git_ops': [g]}, convention=cw.MODERN))
['git-ops']
```

A zero-argument factory that *returns* commands is not called for you, because there is
no way to tell one from a command that happens to take no arguments – and Python
already has parentheses:

```pycon
>>> def dispatch_funcs():
...     return [g]
>>> list(commands_from({'git_ops': dispatch_funcs()}))
['git_ops']
```

A list of attribute *names* – `priv.__all__` is 47 strings – is refused, with the
two spellings that do work:

```pycon
>>> commands_from(['ls', 'rm'])
Traceback (most recent call last):
  ...
cw.commands.CommandTreeError: 'ls' is a string, and a list of strings is ambiguous: it
could be attribute names or object references. Pass the module itself (its __all__ is
used), or spell the mapping: {name: getattr(module, name) for name in module.__all__}.
```

### cw.commands.import_object(ref)

`'pkg.mod:name'` -> the object, imported now.

The house spelling – `py2mcp.mk_mcp_from_refs(['pkg.tools:verb'])` uses the same
one. The colon is required: it is what separates the module path from the attribute
path without guessing where one ends.

```pycon
>>> import_object('collections:OrderedDict')
<class 'collections.OrderedDict'>
>>> import_object('json:JSONDecoder.decode')
<function JSONDecoder.decode at ...>
>>> import_object('collections.OrderedDict')
Traceback (most recent call last):
  ...
ValueError: bad object reference 'collections.OrderedDict': expected 'pkg.mod:name',
with a colon between the module and the attribute.
```

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)


# _autosummary/cw.compat.html.md

# cw.compat

Transitional argh shim: a one-line import change retires a repo.

**Deprecated from day one.** This module exists so that a repo can stop depending on
LGPL-3.0-or-later `argh` *today*, in a diff a reviewer can read in one glance:

```default
-import argh
+from cw import compat as argh
```

and then migrate to cw’s real API on its own schedule. New code should never import it.
Every name warns once, on first use; `CW_COMPAT_QUIET=1` silences the lot for a repo that
has decided to live here for a while.

The surface is the fleet’s entire *measured* argh usage – nothing speculative:
`dispatch_commands` 34 · `dispatch_command` 30 · `ArghParser` 27 · `dispatch` 19 ·
`arg` 17 · `add_commands` 15 · `NameMappingPolicy` 4 · `CommandError` 4 ·
`completion` 2 · `confirm` 1, plus `set_default_command`.

Every function here is **three statements or fewer**. That is the design gauge, not a
coding-style preference: [`arg()`](_autosummary/cw.compat.html.md#cw.compat.arg) is thin *because* cw’s merge ladder already has a
function-attribute tier for it to write into, and if `@arg` had needed real work, the
ladder would have been in the wrong shape. The one function with a body worth reading is
[`dispatch()`](_autosummary/cw.compat.html.md#cw.compat.dispatch), and everything in it is argh-compatibility, not cw.

Four things this shim does **not** do, each of which a literal reading of argh’s signatures
would have got wrong:

1. **It does not swallow argparse’s exit code.** `argh.dispatch_commands` is typed
   `-> None`, but in argh the `SystemExit(2)` from a usage error propagates out of
   `main()`. `cw.dispatch` *returns* that 2 instead, so a literal `-> None` shim
   would make every migrated console script exit **0** on a bad command line – across 64
   dispatch-style call sites, breaking any CI step that checks `$?`. These shims re-raise
   a non-zero code.
2. \*\*It does not bind `sys.stdout` in a signature default.\*\* argh’s
   `output_file: IO = sys.stdout` is bound at import (`dispatching.py:77`), which is why
   `redirect_stdout` and pytest’s `capsys` capture nothing from an argh CLI. That is the
   single worst defect in argh’s dispatch surface, and putting it back into the shim that
   19 call sites will use would be an odd thing to do. Streams resolve at call time.
3. \*\*It does not forward argh’s dispatch keywords to `ArgumentParser`.\*\* They are split
   out explicitly (`_ARGH_DISPATCH_KWARGS`), or `dispatch_commands(...,
   output_file=f)` would raise `TypeError: ArgumentParser.__init__() got an unexpected
   keyword argument`.
4. \*\*It accepts BOTH `group_name=` and `namespace=`.\*\* argh 0.30 renamed the keyword
   with no alias, leaving four fleet call sites passing something nothing reads. Accepting
   both revives them – a change from “would crash” to “works”, which is worth knowing
   about before you run one.

And one thing it deliberately refuses to do: `named`, `aliases` and `add_subcommands`
have zero uses anywhere in the fleet and are **not** shipped. A module `__getattr__`
raises an informative error instead. `named` in particular was specified as a shim that
writes `func._cw['name']` – which nothing reads, so it would silently do nothing, which
is worse than the [`AttributeError`](https://docs.python.org/3/builtins/exceptions.html#AttributeError) it existed to prevent.

**One trap the shim structurally cannot fix**, and which belongs on every migration
checklist: `from argh import CommandError`. A module that imported the *name* rather than
the module still imports argh after the one-line change, and cw will not catch an exception
class it has never heard of, so `CommandError: boom` / exit 1 becomes an unhandled
traceback. `python -m cw audit <path>` finds it (and every other residual argh import,
live `argh.dispatch*`, and `argh` dependency); run it in CI after a migration.

```pycon
>>> import io
>>> from cw import compat as argh
>>> def hello(name, *, loudly=False):
...     '''Greet someone.'''
...     return f'HELLO {name}' if loudly else f'hello {name}'
>>> argh.dispatch_command(hello, ['world'], output_file=io.StringIO())
>>> argh.dispatch_command(hello, ['world'], output_file=None)
'hello world\n'
```

### Module Attributes

| [`CommandError`](_autosummary/cw.compat.html.md#cw.compat.CommandError)([message, code])   | argh's expected-failure exception, which is cw's.                           |
|----------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`completion`](_autosummary/cw.compat.html.md#cw.compat.completion)                      | `argh.completion.autocomplete(parser)` keeps working after the import swap. |

### Functions

| [`add_commands`](_autosummary/cw.compat.html.md#cw.compat.add_commands)(parser, functions, \*[, ...])       | argh's `add_commands`, accepting the pre-0.30 spelling as well.           |
|---------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`arg`](_autosummary/cw.compat.html.md#cw.compat.arg)(\*flags, \*\*add_argument_kwargs)            | argh's `@arg`: declare one argument's particulars on the function itself. |
| [`confirm`](_autosummary/cw.compat.html.md#cw.compat.confirm)(action[, default, skip])                 | argh's `confirm`: a yes/no prompt, with argh's exact wording.             |
| [`dispatch`](_autosummary/cw.compat.html.md#cw.compat.dispatch)(parser[, argv])                         | argh's `dispatch`: run a parser that already has its commands.            |
| [`dispatch_command`](_autosummary/cw.compat.html.md#cw.compat.dispatch_command)(function[, argv, ...])          | argh's `dispatch_command`: one function, no command word.                 |
| [`dispatch_commands`](_autosummary/cw.compat.html.md#cw.compat.dispatch_commands)(functions[, argv, ...])        | argh's `dispatch_commands`: build a parser for `functions` and run it.    |
| [`set_default_command`](_autosummary/cw.compat.html.md#cw.compat.set_default_command)(parser, function, \*[, ...]) | argh's `set_default_command`: make `function` the parser's only command.  |

### Classes

| [`ArghParser`](_autosummary/cw.compat.html.md#cw.compat.ArghParser)(\*args, \*\*kwargs)   | argh's `ArgumentParser` subclass -- 27 fleet call sites.           |
|-----------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [`NameMappingPolicy`](_autosummary/cw.compat.html.md#cw.compat.NameMappingPolicy)(\*values)      | argh's naming policy, **exported** -- which argh itself never did. |

### Exceptions

| [`CommandError`](_autosummary/cw.compat.html.md#cw.compat.CommandError)([message, code])   | argh's expected-failure exception, which is cw's.   |
|----------------------------------------------------------------------------------|-----------------------------------------------------|

### *class* cw.compat.ArghParser(\*args, \*\*kwargs)

Bases: [`ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser)

argh’s `ArgumentParser` subclass – 27 fleet call sites.

The three convenience methods, and nothing else. Note that this is the **only** class
in cw that subclasses [`argparse.ArgumentParser`](https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser), and it exists solely because
those 27 call sites already do. [`cw.mk_parser()`](_autosummary/cw.html.md#cw.mk_parser) returns a plain
`ArgumentParser`, which is what keeps `argcomplete.autocomplete` – typed against
`argparse.ArgumentParser` – working for the ten fleet files marked
`# PYTHON_ARGCOMPLETE_OK`.

```pycon
>>> from cw import compat as argh
>>> def ping():
...     return 'pong'
>>> parser = argh.ArghParser(prog='demo')
>>> parser.add_commands([ping])
>>> parser.dispatch(['ping'], output_file=None)
'pong\n'
```

It defaults `formatter_class` exactly as argh’s own `ArghParser.__init__` does.
Without that line the one-line migration changes `--help` for every repo that holds
a parser object: a `None` default renders `None` instead of argh’s `-`, a string
default loses its quotes, and a multi-paragraph docstring is reflowed into one.

```pycon
>>> from cw import ArghHelpFormatter
>>> ArghParser(prog='demo').formatter_class is ArghHelpFormatter
True
```

#### add_commands(\*args, \*\*kwargs)

[`cw.compat.add_commands()`](_autosummary/cw.compat.html.md#cw.compat.add_commands), on this parser.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### dispatch(\*args, \*\*kwargs)

[`cw.compat.dispatch()`](_autosummary/cw.compat.html.md#cw.compat.dispatch), on this parser.

#### set_default_command(\*args, \*\*kwargs)

[`cw.compat.set_default_command()`](_autosummary/cw.compat.html.md#cw.compat.set_default_command), on this parser.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *exception* cw.compat.CommandError(message='', `*`, code=1)

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

argh’s expected-failure exception, which is cw’s. Not an alias to keep around: it is the
same class, so `except argh.CommandError` in migrated code catches what cw raises.

### *class* cw.compat.NameMappingPolicy(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

argh’s naming policy, **exported** – which argh itself never did.

`hasattr(argh, 'NameMappingPolicy')` is `False`, so
`illustration/__main__.py:23`’s `getattr` guard is a permanent silent no-op and
`ir/__main__.py:19-34` needs a triple-nested try/except to reach it. Both work
against this.

The values are cw’s [`cw.Convention`](_autosummary/cw.html.md#cw.Convention) `naming` strings, so a policy passed here
reaches cw without a translation table in between.

```pycon
>>> NameMappingPolicy.BY_NAME_IF_HAS_DEFAULT.value
'by_name_if_has_default'
```

### cw.compat.add_commands(parser, functions, `*`, name_mapping_policy=None, group_name=None, namespace=None, group_kwargs=None, namespace_kwargs=None, func_kwargs=None)

argh’s `add_commands`, accepting the pre-0.30 spelling as well.

`namespace=` / `namespace_kwargs=` were renamed to `group_name=` /
`group_kwargs=` in argh 0.30 with no alias, which left `wads/__init__.py:98`,
`hedger/__main__.py:26`, `ke/__main__.py:24` and `ek/__main__.py:24` passing a
keyword nothing reads. Accepting both makes those four call sites work – flag it in
the migration notes, because “would crash” becoming “works” is still a change.

```pycon
>>> import argparse
>>> from cw import compat as argh
>>> def status():
...     '''Say how things are.'''
>>> parser = argparse.ArgumentParser(prog='priv')
>>> argh.add_commands(parser, [status], namespace='git_ops')
>>> parser.format_usage()
'usage: priv [-h] {git_ops} ...\n'
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### cw.compat.arg(\*flags, \*\*add_argument_kwargs)

argh’s `@arg`: declare one argument’s particulars on the function itself.

Three statements, because cw’s merge ladder already has a function-attribute tier
(`func._cw['params'][param]`) for this to write into. `_cw` is a plain attribute on
purpose: it is the documented contract, and it is what lets a repo declare CLI details
without importing cw at all.

Not deprecated by a warning, unlike the rest of this module – it is a decorator
evaluated at import time, so warning on it would fire before anybody could act, and it
is the one name here whose target (a plain attribute) is a supported cw contract rather
than a shim.

```pycon
>>> from cw import compat as argh
>>> @argh.arg('-i', '--ignore', nargs='*')
... def quickstart(project_dir, *, ignore=None):
...     '''Start a project.'''
>>> quickstart._cw['params']['ignore']
{'nargs': '*', 'flags': ['-i', '--ignore']}
```

Two argh keywords are *not* `add_argument` keywords and are handled the way argh
handles them. `dest=` says which parameter a differently-spelt flag refers to
(`argh/decorators.py:143-146`), so it decides the key rather than being passed on:

```pycon
>>> @argh.arg('--al', dest='alpha', help='aliased')
... def scale(alpha=1): ...
>>> sorted(scale._cw['params'])
['alpha']
```

And `completer=` is argcomplete’s per-argument hook, which `add_argument` rejects;
it travels in the leaf and [`cw.cli`](_autosummary/cw.cli.html.md#module-cw.cli) assigns it to the action it creates.

```pycon
>>> @argh.arg('--host', completer=lambda **kw: ['localhost'])
... def serve(host='0.0.0.0'): ...
>>> callable(serve._cw['params']['host']['completer'])
True
```

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)

### cw.compat.completion *= <cw.compat._Completion object>*

`argh.completion.autocomplete(parser)` keeps working after the import swap.

### cw.compat.confirm(action, default=None, skip=False, \*\*kwargs)

argh’s `confirm`: a yes/no prompt, with argh’s exact wording.

```pycon
>>> import io
>>> from cw import compat as argh
>>> argh.confirm('Go', skip=True) is None
True
```

### cw.compat.dispatch(parser, argv=None, \*\*kwargs)

argh’s `dispatch`: run a parser that already has its commands.

Accepts argh’s `output_file` / `errors_file` / `completion` and the four keywords
that were verified to have zero fleet uses, so a call site that passes one gets cw’s
behaviour rather than a `TypeError`. `output_file=None` returns the output string.

```pycon
>>> import io
>>> from cw import compat as argh
>>> parser = argh.ArghParser(prog='demo')
>>> def ping():
...     return 'pong'
>>> parser.add_commands([ping])
>>> parser.dispatch(['ping'], output_file=None)
'pong\n'
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### cw.compat.dispatch_command(function, argv=None, `*`, old_name_mapping_policy=True, \*\*kwargs)

argh’s `dispatch_command`: one function, no command word.

`old_name_mapping_policy=False` selects `BY_NAME_IF_KWONLY`, as in argh (`True`
is argh’s and cw’s default, `BY_NAME_IF_HAS_DEFAULT`); an explicit
`name_mapping_policy` overrides it.

### cw.compat.dispatch_commands(functions, argv=None, `*`, old_name_mapping_policy=True, \*\*kwargs)

argh’s `dispatch_commands`: build a parser for `functions` and run it.

The fleet’s most-used argh name (34 call sites). A usage error exits 2,
as in argh. `old_name_mapping_policy=False` selects
`BY_NAME_IF_KWONLY`, as in argh; an explicit `name_mapping_policy` overrides it.

```pycon
>>> import io
>>> from cw import compat as argh
>>> def add(a: int, b: int):
...     return a + b
>>> argh.dispatch_commands([add], ['add', '2', '3'], output_file=None)
'5\n'
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### cw.compat.set_default_command(parser, function, `*`, name_mapping_policy=None, \*\*kwargs)

argh’s `set_default_command`: make `function` the parser’s only command.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/cw.convention.html.md

# cw.convention

What cw’s defaults ARE, as one frozen value per context.

`config` and `convention` are the fleet’s existing pair of words – `streamlitfront`’s
`mk_app(objs, config=None, convention=None)` already uses them with exactly these
meanings, so cw rhymes with it rather than inventing a third vocabulary:

`convention`
: *What the defaults are.* A frozen dataclass, swapped per **context** – a repo, a
  house style, the whole fleet. Rebinding it is how a project’s per-call `config`
  entries shrink to nothing.

`config`
: *This call’s particulars.* A plain mapping, swapped per **call**.

Two values ship:

```pycon
>>> ARGH.naming, ARGH.short_flags, ARGH.resolve_hints
('by_name_if_has_default', True, False)
>>> ARGH.decode.__name__, ARGH.egress.__name__
('argh_decode', 'argh_egress')
>>> MODERN.naming, MODERN.resolve_hints, MODERN.hints_when_declared
('by_name_if_kwonly', True, True)
>>> MODERN.decode.__name__, MODERN.egress.__name__
('modern_decode', 'iterable_egress')
```

[`ARGH`](_autosummary/cw.convention.html.md#cw.convention.ARGH) is the default everywhere, and it reproduces argh 0.31.3 including the parts
nobody likes. Every improvement is opt-in, and opting in is **one** act:

```pycon
>>> import functools, cw
>>> dispatch = functools.partial(cw.dispatch, convention=MODERN)
```

That is the whole mechanism – there is no `cw.bind` and no `set_dispatch_defaults`.
Anything in between is a [`dataclasses.replace()`](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace):

```pycon
>>> import dataclasses
>>> half_way = dataclasses.replace(ARGH, resolve_hints=True)
>>> half_way.resolve_hints, half_way.naming
(True, 'by_name_if_has_default')
```

`decode` and `egress` – two of cw’s three seams – are fields here rather than only
`dispatch` keywords, for one reason: if `MODERN` did not carry its own, flipping to it
would need a coordinated three-keyword edit at every call site, and a seam whose
replacement touches every caller is in the wrong place. So `dispatch(decode=...)` and
`dispatch(egress=...)` default to `None`, meaning *take the convention’s*.

**The merge ladder** – what a convention presides over – is four tiers, later wins:

```default
1. signature inference     kind, default, name, flag spellings
2. hint inference          convention.decode(param, hint)
3. function attribute      func._cw['params'][param]     (cw.compat.arg writes it)
4. config                  config[...][param]            (this call's particulars)
```

Tiers 3 and 4 both count as “declared”, so either one switches tier 2 off for the *whole*
function unless `hints_when_declared` says otherwise; and the merge is argh’s
field-specific one, not `dict.update` (ADR-0003). It is implemented once, as
[`cw.grammar.specs_for_function()`](_autosummary/cw.grammar.html.md#cw.grammar.specs_for_function), and lives there rather than here because it is the
only place that knows what a [`cw.grammar.ArgSpec`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec) is. There is no second copy.

`formatter_class` is deliberately **not** a field (ADR-0006): it is already an
`argparse.ArgumentParser` keyword, and cw invents no vocabulary for anything argparse
already names. [`cw.mk_parser()`](_autosummary/cw.html.md#cw.mk_parser) defaults it to [`cw.ArghHelpFormatter`](_autosummary/cw.html.md#cw.ArghHelpFormatter) and passes
whatever you give it straight through, to the top parser and to every subparser.

### Module Attributes

| [`ARGH`](_autosummary/cw.convention.html.md#cw.convention.ARGH)        | argh 0.31.3's grammar, footguns included.                                                                                                                                     |
|--------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`ARGH_LEGACY`](_autosummary/cw.convention.html.md#cw.convention.ARGH_LEGACY) | argh's *no-policy* mode, i.e. what `ArghParser().add_commands(funcs)` builds: [`ARGH`](_autosummary/cw.convention.html.md#cw.convention.ARGH) except that `naming` is `BY_NAME_LEGACY`. |
| [`MODERN`](_autosummary/cw.convention.html.md#cw.convention.MODERN)      | The same machinery with the improvements switched on.                                                                                                                         |

### Classes

| [`Convention`](_autosummary/cw.convention.html.md#cw.convention.Convention)([naming, short_flags, ...])   | The grammar switches, as one hashable value.   |
|-------------------------------------------------------------------------------------------|------------------------------------------------|

### cw.convention.ARGH *= Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>)*

argh 0.31.3’s grammar, footguns included.
Specifically argh’s *explicit* `BY_NAME_IF_HAS_DEFAULT` (`argh.dispatch_commands`),
not its no-policy legacy mode (`ArghParser().add_commands`), which is
[`ARGH_LEGACY`](_autosummary/cw.convention.html.md#cw.convention.ARGH_LEGACY).

* **Type:**
  cw’s default in every entry point

### cw.convention.ARGH_LEGACY *= Convention(naming='by_name_legacy', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>)*

argh’s *no-policy* mode, i.e. what `ArghParser().add_commands(funcs)` builds:
[`ARGH`](_autosummary/cw.convention.html.md#cw.convention.ARGH) except that `naming` is `BY_NAME_LEGACY`. [`cw.compat`](_autosummary/cw.compat.html.md#module-cw.compat) uses it
when an `add_commands` / `set_default_command` call names no policy.

### *class* cw.convention.Convention(naming='by_name_if_has_default', short_flags=True, hyphenate_commands=True, hyphenate_groups=False, default_in_help=True, hints_when_declared=False, resolve_hints=False, help_from_docstring=False, decode=<function argh_decode>, egress=<function argh_egress>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The grammar switches, as one hashable value.

Every field is read somewhere in `cw.grammar` or `cw.commands`; a field that
changed nothing would be exactly the speculative generality this design refuses.

```pycon
>>> Convention() == ARGH
True
>>> hash(Convention()) == hash(ARGH)
True
```

#### decode(hint)

Seam 1: `(Parameter, hint) -> add_argument kwargs | callable | None`.

* **Return type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### default_in_help *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

Give every argument the help string `'%(default)s'`.

#### egress(`*`, out=None, err=None)

Seam 2: `(result, *, out, err) -> exit code`.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

#### help_from_docstring *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Take each parameter’s help from the `Args:` section of the function’s (Google-style)
docstring, state its default once (`(default: X)`, or `(not set)` for `None`
and empty), and leave the `Args:` block out of the command description. A
parameter with no entry keeps the `default_in_help` look. The default is stated once
only under [`cw.base.ArghHelpFormatter`](_autosummary/cw.base.html.md#cw.base.ArghHelpFormatter) (the default `formatter_class`); an
`argparse.ArgumentDefaultsHelpFormatter` of your own appends its own suffix. `DOCUMENTED` is
[`MODERN`](_autosummary/cw.convention.html.md#cw.convention.MODERN) with this on and the inferred short flags off.

#### hints_when_declared *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Keep inferring from type hints even when a parameter has been overridden. argh
switches hint inference off for the *whole function* as soon as one `@arg`
appears; ADR-0003 extends “overridden” to cover `config` entries too.

#### hyphenate_commands *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

`a_b` becomes the command `a-b`.

#### hyphenate_groups *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

`git_ops` becomes the group `git-ops`. argh leaves a group name verbatim.

#### naming *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'by_name_if_has_default'*

a default makes it an option),
`BY_NAME_IF_KWONLY` (keyword-only makes it an option; a default only makes a
positional optional) or `BY_NAME_LEGACY` (argh’s no-policy mode: one of the two
above, picked per function).

* **Type:**
  `BY_NAME_IF_HAS_DEFAULT` (argh’s explicit rule

#### resolve_hints *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Resolve annotations with [`typing.get_type_hints()`](https://docs.python.org/3/library/typing.html#typing.get_type_hints) instead of reading
`__annotations__` raw. `False` reproduces argh’s blindness to PEP 563, under
which every annotation is a string and therefore infers nothing.

#### short_flags *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

Infer `-x` from a parameter’s first character – suppressed when two parameters
share one, and always lost to `--help` for `h`.

### cw.convention.MODERN *= Convention(naming='by_name_if_kwonly', short_flags=True, hyphenate_commands=True, hyphenate_groups=True, default_in_help=True, hints_when_declared=True, resolve_hints=True, help_from_docstring=False, decode=<function modern_decode>, egress=<function iterable_egress>)*

The same machinery with the improvements switched on. `naming` follows parameter
kind rather than the presence of a default, annotations are actually resolved and
still consulted when a parameter is overridden, groups are hyphenated like commands,
`decode` additionally understands `Optional[X]`, `Enum` and `pathlib`, and
`egress` iterates anything iterable rather than argh’s three-type whitelist.

`default_in_help` stays `True` here (ADR-0004 rule 4): docstring-derived per-parameter
help is opt-in (`help_from_docstring`, see `DOCUMENTED`), so turning the default off would leave an undocumented flag with an
empty help column – strictly worse than argh, in the value the fleet is told to adopt.


# _autosummary/cw.docstring.html.md

# cw.docstring

Per-parameter help from a Google-style `Args:` docstring section.

[`split_args_section()`](_autosummary/cw.docstring.html.md#cw.docstring.split_args_section) cuts a docstring into the description (without the `Args:`
block) and `{parameter: text}`; [`documented_help()`](_autosummary/cw.docstring.html.md#cw.docstring.documented_help) turns one entry into the help
string cw puts in the help column when `Convention.help_from_docstring` is on.

```pycon
>>> doc = '''Copy a thing.
...
... Args:
...     src (str): where from, over
...         two lines.
...     dest: where to.
...
... Returns:
...     nothing.
... '''
>>> description, params = split_args_section(doc)
>>> description
'Copy a thing.\n\nReturns:\n    nothing.'
>>> params
{'src': 'where from, over two lines.', 'dest': 'where to.'}
```

### Module Attributes

| [`ARGS_HEADERS`](_autosummary/cw.docstring.html.md#cw.docstring.ARGS_HEADERS)   | Section headers that open a parameter list.                                 |
|-----------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`NOT_SET`](_autosummary/cw.docstring.html.md#cw.docstring.NOT_SET)        | What the help column says for a parameter whose default is `None` or empty. |

### Functions

| [`documented_help`](_autosummary/cw.docstring.html.md#cw.docstring.documented_help)(text[, default, flag])   | The help-column string for one documented parameter.            |
|-------------------------------------------------------------------------------------------|-----------------------------------------------------------------|
| [`split_args_section`](_autosummary/cw.docstring.html.md#cw.docstring.split_args_section)(doc)                  | `(description without the Args block, {parameter: help text})`. |

### cw.docstring.ARGS_HEADERS *= ('Args', 'Arguments', 'Parameters')*

Section headers that open a parameter list.

### cw.docstring.NOT_SET *= '(not set)'*

What the help column says for a parameter whose default is `None` or empty.

### cw.docstring.documented_help(text, default=cw.MISSING, `*`, flag=False)

The help-column string for one documented parameter.

The default is stated once, here: `(default: X)` for a real default and
`(not set)` for `None` or an empty one, so the formatter’s own
`(default: ...)` suffix is not added a second time (`DocumentedHelp`).
A switch (`flag`) states no default at all.

```pycon
>>> documented_help('how many', 3)
'how many (default: %(default)s)'
>>> documented_help('which one', None)
'which one (not set)'
>>> documented_help('100% sure', '')
'100%% sure (not set)'
>>> documented_help('be loud', False, flag=True)
'be loud'
>>> documented_help('how many. Defaults to 3.', 3)
'how many. Defaults to 3.'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.docstring.split_args_section(doc)

`(description without the Args block, {parameter: help text})`.

A docstring with no `Args:` section comes back unchanged with no entries.

```pycon
>>> split_args_section('Just a summary.')
('Just a summary.', {})
>>> split_args_section(None)
(None, {})
```

* **Return type:**
  [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]


# _autosummary/cw.egress.html.md

# cw.egress

Result to stdout: how a function’s return value becomes lines and an exit code.

This is the seam argh has **no hook for at all**, which is why `t/xa`’s `cli.py`
hand-rolls `print(json.dumps(out, indent=2, default=str))` *inside a command body*. In cw
it is one keyword argument:

```default
cw.dispatch(commands, egress=cw.json_egress)
```

Three egresses ship, and the only difference between the first two is which results count
as “several lines”:

[`argh_egress()`](_autosummary/cw.egress.html.md#cw.egress.argh_egress)
: argh’s `isinstance(result, (GeneratorType, list, tuple))` **whitelist**. A `dict`
  prints on one line, a `map` object prints as `<map object at 0x...>`, and a `set`
  prints as `{1}`. This is cw’s default because D2 says the default is argh.

[`iterable_egress()`](_autosummary/cw.egress.html.md#cw.egress.iterable_egress)
: The `Iterable` *protocol* instead, excluding `str`, `bytes` and `Mapping`. This
  is `cw.MODERN`’s, and it is the whole difference.

[`json_egress()`](_autosummary/cw.egress.html.md#cw.egress.json_egress)
: One JSON document, for a command whose result is structured data rather than lines.

**Streams resolve at call time.** `argh` binds `output_file: IO = sys.stdout` in a
signature default, so [`contextlib.redirect_stdout()`](https://docs.python.org/3/library/contextlib.html#contextlib.redirect_stdout) and pytest’s `capsys` capture
nothing from an argh CLI. cw takes `out=None` and looks up [`sys.stdout`](https://docs.python.org/3/library/sys.html#sys.stdout) *inside*
the call. That one line is what makes a cw CLI testable, and it is not a seam:

```pycon
>>> import io
>>> buffer = io.StringIO()
>>> argh_egress(['first', 'second'], out=buffer)
0
>>> buffer.getvalue()
'first\nsecond\n'
```

`None` prints nothing, but `0`, `False` and `''` all do – an argh rule worth
knowing, because it is the difference between a silent command and a command that prints a
blank line:

```pycon
>>> buffer = io.StringIO()
>>> argh_egress(None, out=buffer), buffer.getvalue()
(0, '')
>>> buffer = io.StringIO()
>>> argh_egress(0, out=buffer), buffer.getvalue()
(0, '0\n')
```

### Functions

| [`argh_egress`](_autosummary/cw.egress.html.md#cw.egress.argh_egress)(result, \*[, out, err])               | Seam 2's default: argh's type **whitelist**, footguns included.                                                                          |
|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| [`iterable_egress`](_autosummary/cw.egress.html.md#cw.egress.iterable_egress)(result, \*[, out, err])           | `cw.MODERN`'s egress: the `Iterable` protocol instead of argh's whitelist.                                                               |
| [`json_egress`](_autosummary/cw.egress.html.md#cw.egress.json_egress)(result, \*[, out, err, indent, ...])  | One JSON document, for a command whose result is data rather than lines.                                                                 |
| [`write_lines`](_autosummary/cw.egress.html.md#cw.egress.write_lines)(lines, /, \*[, out, flush])           | Write `str(line) + '\n'` for each item, **lazily**.                                                                                      |
| [`confirm`](_autosummary/cw.egress.html.md#cw.egress.confirm)(action, /, \*[, default, skip, in_, out]) | A `y/n` prompt, reproducing `argh.confirm` -- the fleet's one interaction use.                                                           |
| [`guard_no_coroutine`](_autosummary/cw.egress.html.md#cw.egress.guard_no_coroutine)(result)                        | Raise an informative [`TypeError`](https://docs.python.org/3/builtins/exceptions.html#TypeError) if `result` is an un-awaited coroutine. |

### cw.egress.argh_egress(result, `*`, out=None, err=None)

Seam 2’s default: argh’s type **whitelist**, footguns included.

`None` writes nothing. A generator, `list` or `tuple` writes one line per item.
*Everything else* – including a `dict`, a `set` and a `map` object – writes one
line, which is its `str`.

```pycon
>>> import io
>>> def show(result):
...     buffer = io.StringIO()
...     argh_egress(result, out=buffer)
...     return buffer.getvalue()
>>> show(['a', 'b'])
'a\nb\n'
>>> show({'a': 1, 'b': 2})
"{'a': 1, 'b': 2}\n"
>>> show(map(str, range(2)))
'<map object at 0x...>\n'
>>> show(None)
''
```

`err` is accepted and unused: it is part of the `cw.Egress` contract, so that
an egress which *does* write to the error stream is a drop-in replacement.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### cw.egress.confirm(action, `/`, `*`, default=None, skip=False, in_=None, out=None)

A `y/n` prompt, reproducing `argh.confirm` – the fleet’s one interaction use.

* **Parameters:**
  * **action** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What is about to happen, phrased as the subject of a question.
  * **default** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – What an empty or unrecognised answer means. `None` means “keep asking
    while the answer is empty, and return `None` if it is unrecognised”.
  * **skip** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Return `default` without prompting – for a `--yes` flag.
  * **in_** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where the answer is read from. Defaults to [`sys.stdin`](https://docs.python.org/3/library/sys.html#sys.stdin), resolved now.
  * **out** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TextIO`](https://docs.python.org/3/library/typing.html#typing.TextIO)]) – Where the prompt is written. Defaults to [`sys.stdout`](https://docs.python.org/3/library/sys.html#sys.stdout), resolved now.
* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool)]

```pycon
>>> import io
>>> out = io.StringIO()
>>> confirm('Delete everything', in_=io.StringIO('y\n'), out=out)
True
>>> out.getvalue()
'Delete everything? (y/n)'
```

A default is shown by which letter is capitalised, and is what an empty answer means:

```pycon
>>> confirm('Proceed', default=True, in_=io.StringIO('\n'), out=io.StringIO())
True
>>> confirm('Proceed', default=False, in_=io.StringIO('\n'), out=io.StringIO())
False
```

`skip=True` is how a `--yes` flag is spelt; nothing is read and nothing is written:

```pycon
>>> confirm('Proceed', default=True, skip=True) is True
True
```

Unlike the streams, the *questions* are not a seam: this is a y/n prompt, and anything
richer is the caller’s own code.

### cw.egress.guard_no_coroutine(result)

Raise an informative [`TypeError`](https://docs.python.org/3/builtins/exceptions.html#TypeError) if `result` is an un-awaited coroutine.

v1 does not run event loops. argh’s behaviour here is to print
`<coroutine object ...>` and warn – having never run the body – which is worse than
an error, so this is a deliberate, documented divergence from D2 rather than a gap in
it. It lives at the *call site* ([`cw.cli.run()`](_autosummary/cw.cli.html.md#cw.cli.run)) instead of inside one egress, so
that selecting a different egress cannot switch it off.

```pycon
>>> async def fetch(): ...
>>> guard_no_coroutine(fetch())
Traceback (most recent call last):
  ...
TypeError: fetch returned a coroutine, and cw does not run event loops. Wrap the body
in asyncio.run(...), or make the command synchronous.
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### cw.egress.iterable_egress(result, `*`, out=None, err=None)

`cw.MODERN`’s egress: the `Iterable` protocol instead of argh’s whitelist.

A `map`, a `set`, a `dict_keys` – anything iterable that is not a `str`,
`bytes` or `Mapping` – writes one line per item.

```pycon
>>> import io
>>> def show(result):
...     buffer = io.StringIO()
...     iterable_egress(result, out=buffer)
...     return buffer.getvalue()
>>> show(map(str, range(2)))
'0\n1\n'
>>> show({'a': 1})
"{'a': 1}\n"
>>> show('one line')
'one line\n'
```

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### cw.egress.json_egress(result, `*`, out=None, err=None, indent=2, dumps=None, passthrough=())

One JSON document, for a command whose result is data rather than lines.

`dumps` is the encoder, `(result) -> str` (default `json.dumps(result,
indent=indent, default=str)`; `indent` is ignored when you pass your own), so a
host with a strict encoder (`NaN` as `null`, numpy values as Python) plugs it in.
A result that is an instance of one of the `passthrough` types is printed with
`str`, unencoded: `passthrough=(str,)` lets a command that returns a file path
be used as `$(cli report ...)`.

An iterator is materialised first (JSON has no streaming form), and anything JSON does
not know is rendered with `str` rather than raising – which is what
`t/xa/xa/cli.py`’s hand-rolled version does, and it is the behaviour a CLI wants.

```pycon
>>> import io
>>> buffer = io.StringIO()
>>> json_egress({'b': 1, 'a': [2, 3]}, out=buffer, indent=None)
0
>>> buffer.getvalue()
'{"b": 1, "a": [2, 3]}\n'
```

```pycon
>>> buffer = io.StringIO()
>>> _ = json_egress(iter('ab'), out=buffer, indent=None)
>>> buffer.getvalue()
'["a", "b"]\n'
```

```pycon
>>> buffer = io.StringIO()
>>> _ = json_egress('/p.md', out=buffer, passthrough=(str,))
>>> buffer.getvalue()
'/p.md\n'
>>> _ = json_egress({'a': 1}, out=buffer, dumps=lambda r: 'custom')
>>> buffer.getvalue()
'/p.md\ncustom\n'
```

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### cw.egress.write_lines(lines, `/`, `*`, out=None, flush=True)

Write `str(line) + '\n'` for each item, **lazily**.

Laziness is observable and is D2 row 18: a generator command that yields two lines and
then prompts must have those two lines on screen before the prompt. So the iterable is
never materialised, and each line is flushed as it is written (argh’s `always_flush`,
which defaults on).

```pycon
>>> import io
>>> buffer = io.StringIO()
>>> write_lines(iter([1, None, 'three']), out=buffer)
>>> buffer.getvalue()
'1\nNone\nthree\n'
```

Laziness, shown rather than asserted – the first line is on the stream before the
second one has been computed:

```pycon
>>> buffer = io.StringIO()
>>> def two_lines():
...     yield 'first'
...     print(f'(the stream already holds {buffer.getvalue()!r})')
...     yield 'second'
>>> write_lines(two_lines(), out=buffer)
(the stream already holds 'first\n')
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/cw.grammar.html.md

# cw.grammar

How a Python signature becomes command-line arguments.

This is cw’s riskiest module and its most opinionated one: it reproduces argh 0.31.3’s
signature-to-`argparse` inference exactly, footguns included, because a CLI that reads
*almost* like the one it replaces is worse than one that reads nothing like it.

argh arrives at its grammar through two uncoordinated code paths – an annotation guesser
(`TypingHintArgSpecGuesser`) and a default-value guesser
(`guess_extra_parser_add_argument_spec_kwargs`) – which collide on `bool` and are
reconciled by two copy-pasted hand-patches. Here they are **one function with one
precedence order**: [`specs_for_function()`](_autosummary/cw.grammar.html.md#cw.grammar.specs_for_function).

Three things this module deliberately does *not* do:

* It never imports [`argparse`](https://docs.python.org/3/library/argparse.html#module-argparse). It produces [`ArgSpec`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec) values – plain data –
  and [`ArgSpec.add_argument_args()`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec.add_argument_args) turns one into the `(args, kwargs)` of an
  `add_argument` call. `cw.cli` is the only module that makes that call.
* It has no notion of a command tree, a parser, or a namespace. One function in, a list
  of arguments out.
* It hardcodes no policy. Every switch is read off the `convention` argument, so
  `convention=cw.MODERN` is one act that changes all of them at once.

The whole grammar in one look:

```pycon
>>> def greet(name, greeting='hello', *, shout=False, times: int = 1):
...     'Say hello.'
>>> for spec in specs_for_function(greet):
...     print(spec.param_name, spec.flags, spec.add_argument_kwargs())
name ['name'] {'help': '%(default)s'}
greeting ['-g', '--greeting'] {'default': 'hello', 'type': <class 'str'>, 'help': '%(default)s'}
shout ['-s', '--shout'] {'default': False, 'action': 'store_true', 'help': '%(default)s'}
times ['-t', '--times'] {'default': 1, 'type': <class 'int'>, 'help': '%(default)s'}
```

Read that output slowly, because every line of it is an argh compatibility decision:
`greeting` has a default so it becomes an *option* (`BY_NAME_IF_HAS_DEFAULT`);
`shout=False` becomes `store_true` (and `shout=True` would become `store_false`);
the short flags come from first characters and would vanish entirely if two parameters
shared one; and every help string is `'%(default)s'`, which
[`cw.base.ArghHelpFormatter`](_autosummary/cw.base.html.md#cw.base.ArghHelpFormatter) renders as `repr(default)`.

### Module Attributes

| [`ZERO_OR_MORE`](_autosummary/cw.grammar.html.md#cw.grammar.ZERO_OR_MORE)           | `argparse.ZERO_OR_MORE` -- "any number of values, including none".                                                                              |
|-------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| [`OPTIONAL`](_autosummary/cw.grammar.html.md#cw.grammar.OPTIONAL)               | `argparse.OPTIONAL` -- "one value, or none".                                                                                                    |
| [`BY_NAME_IF_HAS_DEFAULT`](_autosummary/cw.grammar.html.md#cw.grammar.BY_NAME_IF_HAS_DEFAULT) | A parameter is named on the command line iff it has a default value (argh's legacy policy, and the one every fleet script was written against). |
| [`BY_NAME_IF_KWONLY`](_autosummary/cw.grammar.html.md#cw.grammar.BY_NAME_IF_KWONLY)      | A parameter is named on the command line iff it is keyword-only.                                                                                |

### Functions

| [`argh_decode`](_autosummary/cw.grammar.html.md#cw.grammar.argh_decode)(param, hint)                           | Seam 1's default: argh's annotation guesser, if-branch for if-branch.           |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`modern_decode`](_autosummary/cw.grammar.html.md#cw.grammar.modern_decode)(param, hint)                         | Seam 1's shipped alternative: `Optional[X]`, `Enum` and `pathlib` support.      |
| [`cli_name`](_autosummary/cw.grammar.html.md#cw.grammar.cli_name)(name, /, \*[, hyphenate])                 | The one name-mangling rule, applied to commands, groups, flags and config keys. |
| [`command_name`](_autosummary/cw.grammar.html.md#cw.grammar.command_name)(func, /, \*[, hyphenate])             | The command word for a callable: its `__name__`, with `_` becoming `-`.         |
| [`specs_for_function`](_autosummary/cw.grammar.html.md#cw.grammar.specs_for_function)(func, /, \*[, convention, ...]) | The whole grammar: one function in, its command-line arguments out.             |

### Classes

| [`ArgSpec`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec)(param_name, flags[, required, ...])   | One command-line argument, as data, before argparse ever sees it.   |
|------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|

### Exceptions

| [`GrammarError`](_autosummary/cw.grammar.html.md#cw.grammar.GrammarError)   | A signature and its overrides cannot be reconciled into a CLI.   |
|-----------------------------------------------------------------|------------------------------------------------------------------|

### *class* cw.grammar.ArgSpec(param_name, flags, required=cw.MISSING, default=cw.MISSING, nargs=None, extra=dict(), codec=None, hidden=False, completer=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One command-line argument, as data, before argparse ever sees it.

`required`, `default` and `nargs` are held in their own fields rather than in
`extra` because argh merges them by rules that `dict.update` does not have (see
[`update()`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec.update)), and reproducing that merge is what makes `--help` byte-identical.

```pycon
>>> spec = ArgSpec('verbose', ['-v', '--verbose'], default=False)
>>> spec.add_argument_args()
(('-v', '--verbose'), {'default': False})
>>> spec.is_positional
False
```

#### add_argument_args()

The full `(args, kwargs)` of the `add_argument` call this spec describes.

A positional is registered under its **command-line** name, hyphens and all –
exactly as argh does – because argparse reads that one string twice, and the two
readings cannot be separated: it is the `{a,b}`-or-`project-dir` displayed in
`usage:` *and* the name in `error: argument project-dir: ...`. Synthesising a
`metavar` instead would win the second reading and lose the first, silently
turning `{a,b}` into `project-dir` for any hyphenated positional carrying
`choices`.

The price is a `dest` with a hyphen in it, which no Python call can use.
[`argparse_dest`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec.argparse_dest) names it and [`cw.cli`](_autosummary/cw.cli.html.md#module-cw.cli) renames it back on the way into
the call – one dictionary lookup, in one place.

```pycon
>>> spec = ArgSpec('project_dir', ['project-dir'])
>>> spec.add_argument_args()
(('project-dir',), {})
>>> spec.argparse_dest
'project-dir'
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

#### add_argument_kwargs()

The `**kwargs` half of the `add_argument` call.

`extra` is applied last, which reproduces argh’s
`dict(kwargs, **other_add_parser_kwargs)` – including the quirk that a `nargs`
guessed from a list-valued default overrides an explicitly declared one.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### *property* argparse_dest *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The namespace key argparse will store this argument under.

argparse derives it from the first long option (`--project-dir` ->
`project_dir`) or, for a positional, from the name itself – hyphens intact.

```pycon
>>> ArgSpec('project_dir', ['-p', '--project-dir']).argparse_dest
'project_dir'
>>> ArgSpec('project_dir', ['project-dir']).argparse_dest
'project-dir'
```

#### codec *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[Codec](_autosummary/cw.base.html.md#cw.base.Codec)]* *= None*

The optional post-parse decoder (`cw.ingress`’s site, not argparse’s `type=`).

#### completer *: [Any](https://docs.python.org/3/library/typing.html#typing.Any)* *= None*

argcomplete’s per-argument completer. Not an `add_argument` keyword – argparse
rejects it – so it travels here and `cw.cli` assigns it to the created action,
which is where `argcomplete` looks for it.

#### default *: [Any](https://docs.python.org/3/library/typing.html#typing.Any)* *= cw.MISSING*

`add_argument(default=...)`; `MISSING` means “do not pass it”.

#### extra *: [Dict](https://docs.python.org/3/library/typing.html#typing.Dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]*

`type`, `action`, `choices`, `help`…

* **Type:**
  Every other `add_argument` keyword

#### flags *: [List](https://docs.python.org/3/library/typing.html#typing.List)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

Option strings (`['-v', '--verbose']`) or a single positional CLI name.

#### *classmethod* from_override(param_name, override)

Build a spec from an override leaf – `add_argument` kwargs plus cw’s three.

The three cw additions are `flags` (explicit option strings, hyphenated the way
argh hyphenates `@arg`’s), `codec` (the post-parse decoder), and the whole
leaf being `cw.HIDE`, which [`specs_for_function()`](_autosummary/cw.grammar.html.md#cw.grammar.specs_for_function) handles before it
gets here.

```pycon
>>> ArgSpec.from_override(
...     'synth', {'flags': ['-s'], 'nargs': '?'})
ArgSpec(param_name='synth', flags=['-s'], required=cw.MISSING, default=cw.MISSING,
        nargs='?', extra={}, codec=None, hidden=False, completer=None)
```

* **Return type:**
  [`ArgSpec`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec)

#### hidden *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

keep the parameter, drop the CLI argument.

* **Type:**
  Set by a `cw.HIDE` override

#### *property* is_positional *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Is this a positional argument (as opposed to an option)?

```pycon
>>> ArgSpec('x', ['x']).is_positional
True
```

#### nargs *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]* *= None*

`add_argument(nargs=...)`; `None` means “do not pass it”.

#### param_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The name of the Python parameter this argument feeds.

#### required *: [Any](https://docs.python.org/3/library/typing.html#typing.Any)* *= cw.MISSING*

`add_argument(required=...)`; `MISSING` means “do not pass it”.

#### update(other)

Merge an override into this spec, by argh’s rules (`argh/dto.py:33-50`).

Four rules, none of which is `dict.update`, and each of which is observable:

* `flags` **append**: the inferred spellings survive and the declared ones are
  added after them if new. This is why theremin’s `@arg('--synth', '-s')` on a
  parameter whose short flag was suppressed renders `--synth [SYNTH], -s [SYNTH]`
  – long first – with no special case anywhere.
* `required` and `default` are taken only when the override *has* one.
* `nargs` is taken only when the override’s is **truthy**, so there is no way to
  unset an inferred `nargs` (argh has no spelling for it either; see ADR-0003).
* everything else is a plain `dict.update`.

```pycon
>>> inferred = ArgSpec('synth', ['--synth'], default='sine')
>>> inferred.update(ArgSpec('synth', ['--synth', '-s'], nargs='?'))
>>> inferred.flags
['--synth', '-s']
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### cw.grammar.BY_NAME_IF_HAS_DEFAULT *= 'by_name_if_has_default'*

A parameter is named on the command line iff it has a default value (argh’s legacy
policy, and the one every fleet script was written against).

This reproduces argh’s *explicit* `BY_NAME_IF_HAS_DEFAULT` – what
`argh.dispatch_commands` uses – not argh’s no-policy mode (`ArghParser().add_commands`
with no `name_mapping_policy`). The two differ for a keyword-only parameter with no
default: this policy makes it a positional, the no-policy mode makes it a required
option. For code that used the no-policy mode, `BY_NAME_LEGACY` is the match.

### cw.grammar.BY_NAME_IF_KWONLY *= 'by_name_if_kwonly'*

A parameter is named on the command line iff it is keyword-only. Position and
optionality become independent, which is what most people expect.

### *exception* cw.grammar.GrammarError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

A signature and its overrides cannot be reconciled into a CLI.

Raised eagerly, at parser-construction time, so a mis-keyed `config` entry is a
startup failure with a message rather than a flag that silently never appears.

### cw.grammar.OPTIONAL *= '?'*

`argparse.OPTIONAL` – “one value, or none”.

### cw.grammar.ZERO_OR_MORE *= '\*'*

`argparse.ZERO_OR_MORE` – “any number of values, including none”.

### cw.grammar.argh_decode(param, hint)

Seam 1’s default: argh’s annotation guesser, if-branch for if-branch.

A type implies more than a converter, which is why this returns a mapping of
`add_argument` kwargs rather than a callable: `list[str]` implies `nargs='*'`,
`Literal['a', 'b']` implies `choices`, `Optional[int]` implies
`required=False`. The covered set is exactly argh’s – `str`, `int`, `float`,
`bool`, `list`, `list[T]`, `Literal[...]` and `Union`/`Optional` – and
nothing else, because argh recognises nothing else.

```pycon
>>> p = inspect.Parameter('x', inspect.Parameter.KEYWORD_ONLY)
>>> argh_decode(p, int)
{'type': <class 'int'>}
>>> argh_decode(p, typing.Literal['a', 'b'])
{'choices': ('a', 'b'), 'type': <class 'str'>}
>>> argh_decode(p, list[int]) == {'nargs': '*', 'type': int}
True
>>> argh_decode(p, typing.Optional[int]) == {'type': int, 'required': False}
True
>>> argh_decode(p, dict)          # not in argh's if-chain: no inference at all
{}
```

* **Return type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### cw.grammar.cli_name(name, `/`, `*`, hyphenate=True)

The one name-mangling rule, applied to commands, groups, flags and config keys.

ADR-0004 rule 2: derived names and the keys you address them by must go through the
*same* function, or a `config` written in one spelling silently misses a command
named in the other.

```pycon
>>> cli_name('git_ops'), cli_name('git_ops', hyphenate=False)
('git-ops', 'git_ops')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.grammar.command_name(func, `/`, `*`, hyphenate=True)

The command word for a callable: its `__name__`, with `_` becoming `-`.

```pycon
>>> def pack_go(): ...
>>> command_name(pack_go)
'pack-go'
```

Anything without a `__name__` – a `functools.partial`, a callable instance –
has no name to derive, and guessing one is how you ship the wrong CLI:

```pycon
>>> import functools
>>> command_name(functools.partial(pack_go))
Traceback (most recent call last):
  ...
TypeError: cannot derive a command name from functools.partial(...): it has no
__name__. Pass it explicitly with the mapping form: cw.dispatch({"my-command": obj})
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.grammar.modern_decode(param, hint)

Seam 1’s shipped alternative: `Optional[X]`, `Enum` and `pathlib` support.

Composition is fall-through, not a registry: three `if`s and then
`return argh_decode(param, hint)`. Nothing to register, nothing to order.

`Optional[X]` is unwrapped to `X` rather than read as “the first member wins”,
which is the single most useful difference: under argh, `n: int | None = None`
quietly becomes `nargs='?'`.

```pycon
>>> p = inspect.Parameter('x', inspect.Parameter.KEYWORD_ONLY)
>>> modern_decode(p, typing.Optional[int]) == {'type': int}
True
>>> modern_decode(p, pathlib.Path) == {'type': pathlib.Path}
True
>>> class Colour(enum.Enum):
...     RED = 'r'
>>> decoded = modern_decode(p, Colour)
>>> decoded['type']('RED'), decoded['type']('r')
(<Colour.RED: 'r'>, <Colour.RED: 'r'>)
```

The help column advertises what the converter accepts, rather than member `repr`s
the converter would reject:

```pycon
>>> decoded['metavar']
'{RED}'
```

Abstract sequence interfaces mean what they say, which argh-compatible mode
cannot do — argh recognises `list` and nothing else:

```pycon
>>> modern_decode(p, typing.Sequence[str]) == {'nargs': '*', 'type': str}
True
>>> argh_decode(p, typing.Sequence[str])
{}
```

* **Return type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### cw.grammar.specs_for_function(func, `/`, `*`, convention=None, config=None, decode=None, parser_adds_help=True)

The whole grammar: one function in, its command-line arguments out.

Four tiers, later wins, merged field-by-field per ADR-0003 (argh’s
`ParserAddArgumentSpec.update`, *not* `dict.update`):

```default
1. signature inference     kind, default, name, flag spellings
2. hint inference          decode(param, hint)
3. function attribute      func._cw['params'][param]     (cw.compat.arg writes it)
4. config                  config[param]                 (this call's particulars)
```

Tier 2 is skipped entirely – for *every* parameter of the function – when tier 3 or
tier 4 is non-empty and `convention.hints_when_declared` is false. That is argh’s
`can_use_hints = not declared_args`: one override anywhere disables type inference
everywhere in that function. ADR-0003 extends “declared” to cover `config` too, so
that migrating an `@argh.arg` into a `config` entry does not silently switch hint
inference back on.

A `config` leaf of `cw.HIDE` removes the argument from the command line while
leaving the parameter to its own default:

```pycon
>>> def serve(host='0.0.0.0', port=8080, pool=None):
...     ...
>>> [s.flags for s in specs_for_function(serve, config={'pool': HIDE})]
[['--host'], ['--port']]
```

(`--port` and `--pool` share a first character, so neither gets a short flag, and
`--host` loses `-h` to `--help`. Both rules are argh’s.)

A `config` key naming no parameter is an error, not a silent no-op – unless the
function takes `**kwargs`, in which case the argument is added and delivered there
(argh’s rule):

```pycon
>>> specs_for_function(serve, config={'prot': {'help': 'typo'}})
Traceback (most recent call last):
  ...
cw.grammar.GrammarError: serve: override for 'prot' matches no parameter. This
function's parameters are: host, port, pool
```

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`ArgSpec`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec)]


# _autosummary/cw.ingress.html.md

# cw.ingress

Namespace to call: the lines that honour `/`, `*args`, `*` and `**kwargs`.

This is the one job `i2.Sig.mk_args_and_kwargs` was going to buy, and it is a page of
[`inspect`](https://docs.python.org/3/library/inspect.html#module-inspect). argh does the same job in its own dispatcher without i2, and so does cw:
split `POSITIONAL_ONLY` and `POSITIONAL_OR_KEYWORD` into positional arguments, put
`KEYWORD_ONLY` into a keyword dict, extend the positionals with `VAR_POSITIONAL`, and
collect whatever is left over for `VAR_KEYWORD`.

[`mk_ingress()`](_autosummary/cw.ingress.html.md#cw.ingress.mk_ingress) returns a callable whose contract is `{name: value} -> (args, kwargs)`
– deliberately the *same* contract as `i2.wrapper.Ingress`, so that an i2 `Ingress`
remains a drop-in substitute for anyone who wants one. The contract is honoured; the
import is not paid. (It is reachable as `cw.ingress.mk_ingress` and is deliberately not
re-exported from the `cw` facade: nobody has asked for it as a public name.)

```pycon
>>> def move(source, /, destination='.', *extra, force=False, **options):
...     ...
>>> ingress = mk_ingress(move)
>>> ingress({'source': 'a', 'destination': 'b', 'extra': ['c', 'd'],
...          'force': True, 'dry_run': 'yes'})
(('a', 'b', 'c', 'd'), {'force': True, 'dry_run': 'yes'})
```

Note what that shows and what it hides. `source` is positional-only and `destination`
is not, yet both are passed positionally – because a parameter’s *kind* decides how it is
called, while [`cw.grammar`](_autosummary/cw.grammar.html.md#module-cw.grammar) decides, separately, whether it is spelt `dest` or
`--destination` on the command line. And `dry_run` reaches `**options` only because
something put it in the mapping; under `cw.ARGH` the parser never adds an argument
for `**options` at all, so in a real dispatch that key is simply never there.

## Why this module exists at all: the anti-example

The fleet’s own code carried this for years, in an example script that acquires METAR
weather observations. It is reproduced verbatim because it is the clearest statement of
the problem ingress solves:

```default
if __name__ == '__main__':
    try:
        import argh

        _acquire_metar_data = acquire_metar_data

        def acquire_metar_data(airport_ids=DFLT_AIRPORT_IDS,
                               hours_before_now=DFLT_HOURS_BEFORE_NOW):
            airport_ids = airport_ids.split(',')
            hours_before_now = int(hours_before_now)
            return _acquire_metar_data(airport_ids, hours_before_now)

        argh.dispatch_command(_acquire_metar_data)

    except ImportError:
        print("You don't have argh: Pity (you should really ")

        acquire_metar_data()
```

Read it slowly. The author knew perfectly well that a command line hands you strings and
that the underlying function wants a list and an int, so they wrote the coercion by hand,
in a shadowing wrapper, immediately above the dispatch call – and then dispatched
`_acquire_metar_data`, the *original*, uncoerced function. The wrapper is never called.
The coercion never runs. Nothing raises; the CLI just quietly passes `'KJFK,KBOS'` where
a list was meant. (The fallback branch is broken too: it calls the rebound name with no
arguments, and its message is a sentence that stops mid-word.)

That is what hand-written, call-site ingress costs. The lesson cw takes from it is that
string-to-object conversion is a *seam of the framework*, declared once next to the
parameter it converts (`decode=`, or `type=` in a per-parameter config), never a block
of glue that a reader has to diff against the dispatch call to see is dead.

### Functions

| [`mk_ingress`](_autosummary/cw.ingress.html.md#cw.ingress.mk_ingress)(func, /, \*[, codecs])   | Build `{param_name: value} -> (args, kwargs)` for one function.   |
|--------------------------------------------------------------------------------------|-------------------------------------------------------------------|

### cw.ingress.mk_ingress(func, `/`, `*`, codecs=None)

Build `{param_name: value} -> (args, kwargs)` for one function.

* **Parameters:**
  * **func** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – The command. Inspected once, here, not on every call.
  * **codecs** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]) – Optional per-parameter post-parse decoders, keyed by parameter name.
    [`cw.cli`](_autosummary/cw.cli.html.md#module-cw.cli) fills this from each [`cw.grammar.ArgSpec`](_autosummary/cw.grammar.html.md#cw.grammar.ArgSpec)’s `codec`, so
    that the promotion of a bare callable to a [`cw.Codec`](_autosummary/cw.html.md#cw.Codec) happens in exactly
    one place. This is the “ingress site” of the two conversion sites – the other
    is argparse’s `type=`, and which one a conversion runs at is decided per
    parameter by which key you wrote.
* **Returns:**
  a callable taking one mapping and returning `(args, kwargs)`.
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]], [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]

Four rules, each of which is observable, and three of which are argh’s:

A `*args` parameter re-expands by extension rather than being passed as a tuple,
which is why `def estimate(*agents)` needs no configuration at all:

```pycon
>>> mk_ingress(lambda *agents: None)({'agents': ['a', 'b']})
(('a', 'b'), {})
```

A parameter absent from the mapping falls back to the function’s own default. That is
what makes `cw.HIDE` work: the argument is gone from the command line, and the
function still receives the value it was partial-ed with.

```pycon
>>> def packages(project=None, *, config_type='setup.cfg'): ...
>>> mk_ingress(packages)({'project': 'p'})
(('p',), {'config_type': 'setup.cfg'})
```

A parameter that is neither supplied nor defaulted is an error naming the likely
cause, rather than a [`TypeError`](https://docs.python.org/3/builtins/exceptions.html#TypeError) from deep inside the call:

```pycon
>>> mk_ingress(lambda pool: None)({})
Traceback (most recent call last):
  ...
cw.ingress.IngressError: <lambda>: no value for parameter 'pool', and it has no
default. Was it hidden with cw.HIDE?
```

Leftover keys go to `**kwargs` when the function takes it, and are dropped when it
does not – and under `cw.ARGH` nothing ever creates such a key, because argh
contributes no command-line argument for `**kwargs` at all:

```pycon
>>> mk_ingress(lambda a, **rest: None)({'a': 1, 'extra': 2})
((1,), {'extra': 2})
>>> mk_ingress(lambda a: None)({'a': 1, 'extra': 2})
((1,), {})
```


# _autosummary/cw.resolution.html.md

# cw.resolution

Function resolution utilities for CLI parameterization.

This module provides utilities to resolve function specifications from various formats
(JSON, AST expressions, dot paths) into callable functions with optional parameter binding.

Key functions:

- resolve_to_function: Main resolution function supporting multiple spec formats
- resolve_func_from_dot_path: Import and resolve functions from dot notation paths
- parse_json_spec: Parse JSON-formatted function specifications
- parse_ast_spec: Parse AST-formatted function call specifications

Example usage:

The main function is `resolve_to_function`, which can be used to resolve a function
from a string specification or directly from a callable.

```pycon
>>> def func(apple, banana, carrot):
...     return f"{apple=}, {banana=}, {carrot=}"
>>>
>>> from cw.resolution import parse_ast_spec
>>> function_store = {'a': lambda: 1, 'b': lambda: 2}
>>>
>>> wrapped_func = resource_inputs(
...     func,
...     resource=dict(
...         apple=None,  # Use default resolve_to_function
...         carrot=dict(
...             func_key_and_kwargs=parse_ast_spec,
...             get_func=function_store.get
...         )
...     )
... )
>>>
```

Now apple will be resolved via resolve_to_function
carrot will be resolved via resolve_to_function with custom params
banana remains unchanged (passed through as-is)

```pycon
>>> # apple='builtins.len' -> resolve_to_function('builtins.len') -> len function
>>> # banana='test' -> unchanged (no resource specified)
>>> # carrot='a()' -> parsed as AST, resolved via function_store
>>> result = wrapped_func('builtins.len', 'test', 'a()')
>>> 'apple=<built-in function len>' in result
True
>>> "banana='test'" in result
True
>>> 'carrot=<function' in result and 'lambda' in result
True
```

An example of using the resolve_to_function function directly:

```pycon
>>> import json
>>> # JSON format
>>> json_spec = '{"func": "len", "params": {}}'
>>> func = resolve_to_function(json_spec, parse_json_spec)
>>> func([1, 2, 3])
3
```

```pycon
>>> # Dot path format
>>> func = resolve_to_function("builtins.len")
>>> func([1, 2, 3])
3
```

### Functions

| [`parse_ast_spec`](_autosummary/cw.resolution.html.md#cw.resolution.parse_ast_spec)(func_spec)                  | Parse AST-formatted function call specification.                                                                                |
|---------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`parse_json_spec`](_autosummary/cw.resolution.html.md#cw.resolution.parse_json_spec)(func_spec)                 | Parse JSON-formatted function specification.                                                                                    |
| [`parse_spec_with_dot_path`](_autosummary/cw.resolution.html.md#cw.resolution.parse_spec_with_dot_path)(func_spec)        | Default parser for simple dot-path function specifications.                                                                     |
| [`resolve_func_from_dot_path`](_autosummary/cw.resolution.html.md#cw.resolution.resolve_func_from_dot_path)(dot_path)       | Resolve a function from a dot-separated import path.                                                                            |
| [`resolve_object`](_autosummary/cw.resolution.html.md#cw.resolution.resolve_object)(obj, \*, object_map[, ...]) | Resolves an object by either returning it directly if it's of the correct type, or looking it up in a mapping if it's a string. |
| [`resolve_to_function`](_autosummary/cw.resolution.html.md#cw.resolution.resolve_to_function)(func_spec[, ...])      | Resolve various function specifications into callable functions.                                                                |
| [`resource_inputs`](_autosummary/cw.resolution.html.md#cw.resolution.resource_inputs)(func, resource, \*[, ...]) | Wrap a function to source specified inputs through configurable resolvers.                                                      |

### cw.resolution.parse_ast_spec(func_spec)

Parse AST-formatted function call specification.

Expected format: ‘function_name(arg1=value1, arg2=value2)’

* **Parameters:**
  **func_spec** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – String representing a function call with keyword arguments
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  Tuple of (function_name, parameters_dict)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If the expression is malformed or unsafe

### Examples

```pycon
>>> parse_ast_spec('len()')
('len', {})
```

```pycon
>>> parse_ast_spec('str.replace(old="a", new="b")')
('str.replace', {'old': 'a', 'new': 'b'})
```

```pycon
>>> parse_ast_spec('range(start=0, stop=10)')
('range', {'start': 0, 'stop': 10})
```

### cw.resolution.parse_json_spec(func_spec)

Parse JSON-formatted function specification.

Expected format: ‘{“func”: “function_name”, “params”: {“key”: “value”}}’

* **Parameters:**
  **func_spec** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – JSON string with func and params keys
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  Tuple of (function_name, parameters_dict)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If JSON is malformed or missing required keys

### Examples

```pycon
>>> parse_json_spec('{"func": "len", "params": {}}')
('len', {})
```

```pycon
>>> parse_json_spec('{"func": "str.replace", "params": {"old": "a", "new": "b"}}')
('str.replace', {'old': 'a', 'new': 'b'})
```

### cw.resolution.parse_spec_with_dot_path(func_spec)

Default parser for simple dot-path function specifications.

Validates that func_spec is a dot path (`'pkg.mod.name'`) or a colon reference
(`'pkg.mod:name'`) – word characters and dots, with at most one colon – then
returns it as-is with empty kwargs.

* **Parameters:**
  **func_spec** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Function specification string
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  Tuple of (function_key, kwargs_dict)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If func_spec contains invalid characters

### Examples

```pycon
>>> parse_spec_with_dot_path('os.path.join')
('os.path.join', {})
```

```pycon
>>> parse_spec_with_dot_path('len')
('len', {})
```

```pycon
>>> parse_spec_with_dot_path('os.path:join')
('os.path:join', {})
```

### cw.resolution.resolve_func_from_dot_path(dot_path)

Resolve a function from a dot-separated import path.

Both spellings of a reference are accepted: the dot path this function is named
after, and the `'pkg.mod:name'` colon form the rest of cw documents (see
[`cw.commands.import_object()`](_autosummary/cw.commands.html.md#cw.commands.import_object)). The colon form is the unambiguous one – it
says where the module ends and the attribute path begins.

* **Parameters:**
  **dot_path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – String like ‘os.path.join’, ‘builtins.len’, ‘str.upper’, or the
  colon form ‘os.path:join’ / ‘json:JSONDecoder.decode’
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)
* **Returns:**
  The resolved callable function
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If the path cannot be resolved to a callable

### Examples

```pycon
>>> import os.path
>>> join_func = resolve_func_from_dot_path('os.path.join')
>>> join_func('a', 'b') == os.path.join('a', 'b')   # a separator, whichever OS
True
```

```pycon
>>> len_func = resolve_func_from_dot_path('builtins.len')
>>> len_func([1, 2, 3])
3
```

```pycon
>>> upper_func = resolve_func_from_dot_path('str.upper')
>>> upper_func('hello')
'HELLO'
```

The colon form resolves to the very same object:

```pycon
>>> resolve_func_from_dot_path('os.path:join') is os.path.join
True
>>> resolve_func_from_dot_path('json:JSONDecoder.decode')
<function JSONDecoder.decode at ...>
```

### cw.resolution.resolve_object(obj, `*`, object_map, expected_type=None, error_message=None)

Resolves an object by either returning it directly if it’s of the correct type,
or looking it up in a mapping if it’s a string.

* **Parameters:**
  * **obj** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), `T`]) – The object to resolve. Can be a string (to be looked up in object_map)
    or the object itself (if it’s already of type T).
  * **object_map** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), `T`]) – A dictionary mapping strings to objects of type T.
  * **expected_type** ([`type`](https://docs.python.org/3/builtins/functions.html#type)) – (Optional) The expected type of the resolved object.
    If provided, raises a TypeError if the resolved object
    is not of this type.
  * **error_message** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – (Optional) A custom error message to use if a ValueError
    or TypeError is raised. If None, a default message is used.
* **Return type:**
  `T`
* **Returns:**
  The resolved object of type T.
* **Raises:**
  * [**TypeError**](https://docs.python.org/3/builtins/exceptions.html#TypeError) – If obj is not a string or of the expected type, or if the
        resolved object from the map is not of the expected type
        (when expected_type is provided).
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If obj is a string but is not found in object_map.

### cw.resolution.resolve_to_function(func_spec, func_key_and_kwargs=<function parse_ast_spec>, get_func=<function resolve_func_from_dot_path>)

Resolve various function specifications into callable functions.

This is the main entry point for function resolution. It handles:

- Direct callable objects (returned as-is)
- String specifications parsed via func_key_and_kwargs
- Function lookup via get_func
- Parameter binding via functools.partial

* **Parameters:**
  * **func_spec** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable), `FuncSpec`]) – Function specification (callable, string, etc.)
  * **func_key_and_kwargs** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`FuncSpec`], [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[`FuncKey`, [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]) – Parser function to extract key and params from spec.
    By default, will parse dot-path function names and call expressions.
  * **get_func** ([`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[`FuncKey`, [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)] | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`FuncKey`], [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)]) – Function or mapping to resolve function keys to callables
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)
* **Returns:**
  Resolved callable function, potentially with bound parameters
* **Raises:**
  * [**TypeError**](https://docs.python.org/3/builtins/exceptions.html#TypeError) – If func_spec type is unsupported or resolved function not callable
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If function resolution fails

### Examples

```pycon
>>> # Direct callable
>>> resolve_to_function(len)
<built-in function len>
```

```pycon
>>> # Simple string (dot path)
>>> length_func = resolve_to_function('builtins.len')
>>> length_func([1, 2, 3])
3
```

```pycon
>>> # JSON format
>>> json_func = resolve_to_function(
...     '{"func": "builtins.len", "params": {}}',
...     parse_json_spec
... )
>>> json_func([1, 2, 3])
3
```

```pycon
>>> # AST format
>>> ast_func = resolve_to_function('str.upper()', parse_ast_spec)
>>> ast_func('hello')
'HELLO'
```

```pycon
>>> # Colon reference -- the spelling the rest of cw documents
>>> import os.path
>>> resolve_to_function('os.path:join') is os.path.join
True
```

### cw.resolution.resource_inputs(func, resource, \*, default_ingress=<function resolve_to_function>)

Wrap a function to source specified inputs through configurable resolvers.

This decorator transforms specified function arguments using resolver functions,
making it particularly useful for CLI contexts where string inputs need to be
resolved to actual objects/functions.

* **Parameters:**
  * **func** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – The function to wrap
  * **resource** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`None`](https://docs.python.org/3/builtins/constants.html#None) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – 

    Dict mapping parameter names to resource specifications:
    - None: use default_ingress (resolve_to_function by default)
    - Callable: use the callable directly as resolver
    - Dict: use as kwargs for partial(default_ingress, \*\*dict)
  * **default_ingress** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – Default resolver function (default: resolve_to_function)
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)
* **Returns:**
  Wrapped function with resource resolution applied to specified parameters

### Examples

```pycon
>>> def func(apple, banana, carrot):
...     return f"{apple=}, {banana=}, {carrot=}"
>>>
>>> from cw.resolution import parse_ast_spec
>>> function_store = {'a': lambda: 1, 'b': lambda: 2}
>>>
>>> wrapped_func = resource_inputs(
...     func,
...     resource=dict(
...         apple=None,  # Use default resolve_to_function
...         carrot=dict(
...             func_key_and_kwargs=parse_ast_spec,
...             get_func=function_store.get
...         )
...     )
... )
>>>
```

Now apple will be resolved via resolve_to_function
carrot will be resolved via resolve_to_function with custom params
banana remains unchanged (passed through as-is)

```pycon
>>> # apple='builtins.len' -> resolve_to_function('builtins.len') -> len function
>>> # banana='test' -> unchanged (no resource specified)
>>> # carrot='a()' -> parsed as AST, resolved via function_store
>>> result = wrapped_func('builtins.len', 'test', 'a()')
>>> 'apple=<built-in function len>' in result
True
>>> "banana='test'" in result
True
>>> 'carrot=<function' in result and 'lambda' in result
True
```


# _autosummary/cw.testing.html.md

# cw.testing

Record a CLI’s behaviour before a migration and assert it after.

This file is **standalone** (D4). Its module-level imports are `argparse`,
`contextlib`, `difflib`, `json`, `os`, `re`, `shlex`, `subprocess` and
`sys` – stdlib, all of it, and no `cw` anywhere. That is not tidiness; it is the whole point. The fleet has 22 repos whose
CLI is being deleted and 35 that are argparse-only and will never depend on `cw`, and all
of them want the same thing: *proof that the command line did not change*. Copy this one
file into such a repo and it works.

Three entry points, in the order you meet them:

`characterize(prog, cases)`
: Run a **real console script** as a subprocess against a list of `argv` vectors and
  record what a shell would see. Do this **before** you touch anything.

`replay(golden)` / `assert_replay(golden)`
: Run it again and diff. Do this **after**.

`parity()`
: cw’s own gate: replay the committed argh-recorded goldens for the seven hard-case
  shapes through cw. This one – and only this one – imports `cw`, lazily, inside the
  function, so the standalone guarantee above survives.

## The golden format: one format, three tiers

|   tier | content                                            | treatment     |
|--------|----------------------------------------------------|---------------|
|      1 | `argv`, `returncode`, full `stdout`, full `stderr` | **asserted**  |
|      2 | the normalised `usage:` line                       | **asserted**  |
|      3 | the full `--help` body                             | snapshot only |

Tier 3’s body is not asserted by default because `--help` wraps to `COLUMNS` and
because CPython itself rewrites it between versions (3.13 renders `-i, --ignore VALUE`
where 3.12 rendered `-i VALUE, --ignore VALUE`), so a committed golden replayed across a
matrix would fail for reasons nobody caused. Tier 2 does most of the work tier 3 looks like
it would: argparse’s `usage:` line names **every** option a parser has, so a lost flag, a
lost short flag or a changed `nargs` all show up there, whitespace-collapsed and
width-independent.

**What tier 2 cannot see, and what to do about it.** A change of *formatter* – which is
exactly what swapping one dispatcher for another can do – moves the help column and the
description block and touches neither the `usage:` line nor any exit code. So
[`replay()`](_autosummary/cw.testing.html.md#cw.testing.replay) compares the tier-3 body anyway, through `normalise_help()`, and reports
a case whose body moved as the non-fatal status `help-differs` rather than calling it
`identical`. `replay(..., strict_help=True)` (`--strict-help` on the command line)
makes it fatal, which is the right setting for a migration that promised `--help` would
not move; [`diff_help()`](_autosummary/cw.testing.html.md#cw.testing.diff_help) prints the unnormalised difference for a human to read.

## Windows (ADR: option A, “normalise”)

Recorded text is stored newline-normalised (`\r\n` and `\r` both become `\n`) and
every comparison normalises both sides, so a golden recorded on a Mac asserts cleanly on a
Windows runner. The subprocess environment pins `COLUMNS`, `PYTHONUTF8`,
`PYTHONIOENCODING`, `PYTHONHASHSEED` and `TERM`, and `stdin` is pinned closed, so
the bytes are reproducible rather than merely comparable. [`read_cases()`](_autosummary/cw.testing.html.md#cw.testing.read_cases) reads a JSON-list form as well as a `shlex`
line, because `shlex` is POSIX-only and a Windows user must never need it. The `.exe`
a console script is installed as on Windows is scrubbed out of recorded text by
[`scrub_exe_suffix()`](_autosummary/cw.testing.html.md#cw.testing.scrub_exe_suffix), because `argparse` takes its `prog` from
`basename(sys.argv[0])` and would otherwise report `usage: opsward.EXE` on the runner
and `usage: opsward` everywhere else. What *cannot* be scrubbed automatically – because
only the caller knows what belongs in its place – is an absolute path under the recording
user’s home directory, which `argparse` renders into `--help` whenever a default was
computed from `$HOME`; [`characterize()`](_autosummary/cw.testing.html.md#cw.testing.characterize) warns about it at record time instead, via
[`local_path_hits()`](_autosummary/cw.testing.html.md#cw.testing.local_path_hits), since a golden is meant to be committed.

And [`parity()`](_autosummary/cw.testing.html.md#cw.testing.parity) spawns no subprocess at all –
it runs in-process against shipped fixtures – so the console-script shim and the cp1252
console never enter the picture there either.

```pycon
>>> normalise_text('a\r\nb\r\n')
'a\nb\n'
>>> normalise_usage('usage: prog [-h]\n            [--wrapped]\n\nSome description.')
'usage: prog [-h] [--wrapped]'
```

### Module Attributes

| [`GOLDEN_VERSION`](_autosummary/cw.testing.html.md#cw.testing.GOLDEN_VERSION)   | Bumped when the golden JSON schema changes incompatibly.       |
|-------------------------------------------------------------------|----------------------------------------------------------------|
| [`RECORDING_ENV`](_autosummary/cw.testing.html.md#cw.testing.RECORDING_ENV)    | The environment pinned around every recorded and replayed run. |

### Functions

| [`assert_replay`](_autosummary/cw.testing.html.md#cw.testing.assert_replay)(golden, \*\*kwargs)                | [`replay()`](_autosummary/cw.testing.html.md#cw.testing.replay), raising [`AssertionError`](https://docs.python.org/3/builtins/exceptions.html#AssertionError) with a readable diff on any failure.   |
|---------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`capture`](_autosummary/cw.testing.html.md#cw.testing.capture)(call)                                    | Run `call()` with file descriptors 1 and 2 captured; report what a shell would see.                                                                                                             |
| [`characterize`](_autosummary/cw.testing.html.md#cw.testing.characterize)(prog, cases, \*[, out_path, ...])   | Record a real console script's behaviour against `cases`, as a golden.                                                                                                                          |
| [`compare_case`](_autosummary/cw.testing.html.md#cw.testing.compare_case)(recorded, fresh, \*[, strict_help]) | The empty string if `fresh` matches `recorded`, else a readable diff.                                                                                                                           |
| [`diff_help`](_autosummary/cw.testing.html.md#cw.testing.diff_help)(golden, \*[, prog, timeout, env, cwd]) | The advisory tier-3 diff: how every `--help` body changed.                                                                                                                                      |
| [`load_golden`](_autosummary/cw.testing.html.md#cw.testing.load_golden)(golden)                              | A golden, from a dict or the path of one, validated enough to fail usefully.                                                                                                                    |
| [`local_path_hits`](_autosummary/cw.testing.html.md#cw.testing.local_path_hits)(text, \*[, home])                | Which markers of the recording machine's filesystem does `text` carry?                                                                                                                          |
| [`main`](_autosummary/cw.testing.html.md#cw.testing.main)([argv])                                     | `python -m cw.testing`.                                                                                                                                                                         |
| [`normalise_text`](_autosummary/cw.testing.html.md#cw.testing.normalise_text)(text)                             | Newline-normalise `text` so a Mac recording asserts on a Windows runner.                                                                                                                        |
| [`normalise_usage`](_autosummary/cw.testing.html.md#cw.testing.normalise_usage)(text)                            | The `usage:` block of `text`, whitespace-collapsed and width-independent.                                                                                                                       |
| [`parity`](_autosummary/cw.testing.html.md#cw.testing.parity)([goldens_dir, out, verbose])              | Replay the committed argh-recorded goldens through cw.                                                                                                                                          |
| [`pinned_env`](_autosummary/cw.testing.html.md#cw.testing.pinned_env)([env])                                | Context manager applying [`RECORDING_ENV`](_autosummary/cw.testing.html.md#cw.testing.RECORDING_ENV) to the **current** process.                                                                             |
| [`read_cases`](_autosummary/cw.testing.html.md#cw.testing.read_cases)(path)                                 | The `argv` vectors in a cases file, one per line.                                                                                                                                               |
| [`replay`](_autosummary/cw.testing.html.md#cw.testing.replay)(golden, \*[, prog, env, cwd, ...])        | Re-run a golden's cases and report, per case, whether the behaviour survived.                                                                                                                   |
| [`scrub_addresses`](_autosummary/cw.testing.html.md#cw.testing.scrub_addresses)(text)                            | Replace object-repr memory addresses with a placeholder.                                                                                                                                        |
| [`scrub_exe_suffix`](_autosummary/cw.testing.html.md#cw.testing.scrub_exe_suffix)(text, program)                  | Strip Windows' `.exe` off the program name a CLI prints about itself.                                                                                                                           |

### cw.testing.GOLDEN_VERSION *= 1*

Bumped when the golden JSON schema changes incompatibly. A golden that does not carry
this key is not a golden, and saying so beats a [`KeyError`](https://docs.python.org/3/builtins/exceptions.html#KeyError) three frames later.

### cw.testing.RECORDING_ENV *= {'COLUMNS': '100', 'CW_OBSERVER': ':', 'NO_COLOR': '1', 'PYTHONHASHSEED': '0', 'PYTHONIOENCODING': 'utf-8', 'PYTHONUTF8': '1', 'TERM': 'dumb'}*

The environment pinned around every recorded and replayed run. Everything here exists to
remove a source of variation between two machines, not to make the CLI behave specially.

### cw.testing.assert_replay(golden, \*\*kwargs)

[`replay()`](_autosummary/cw.testing.html.md#cw.testing.replay), raising [`AssertionError`](https://docs.python.org/3/builtins/exceptions.html#AssertionError) with a readable diff on any failure.

`expected-diff` cases are reported in the message when something *else* failed, so a
reader can see what was intended alongside what was not, but they never cause a raise.
An `unexpected-match` does: it means the migration note is wrong.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### cw.testing.capture(call)

Run `call()` with file descriptors 1 and 2 captured; report what a shell would see.

Capture is at the **file-descriptor** level, and `sys.stdout` / `sys.stderr` are
then re-pointed at those same descriptors. Both halves are load-bearing, for opposite
reasons:

* the descriptor half, because argh binds `output_file=sys.stdout` at import
  (`dispatching.py:77`) and writes through that original object forever after – a
  `redirect_stdout` around it captures nothing at all; and
* the `sys` half, because a *caller* may already have rebound `sys.stdout` to
  something that is not descriptor 1. pytest does exactly this, and without the second
  half every command’s output would land in pytest’s buffer and the recording would
  come back empty.

Using one mechanism for both sides of a diff is what makes the diff mean something, so
it has to be the mechanism that works in every process either side might run in.

`call` takes no arguments and returns an exit code, or raises [`SystemExit`](https://docs.python.org/3/builtins/exceptions.html#SystemExit). An
exception that escapes is reported as `returncode` 1 with its `Type: message` line
on stderr – what the interpreter shows, minus a traceback whose file paths would differ
on every machine.

The example writes to the descriptor rather than through `print` for a reason worth
knowing: `doctest` rebinds `sys.stdout` to collect a doctest’s own output, so a
`print` here would be intercepted by `doctest` and never reach the descriptor at
all. Real CLIs write to `sys.stdout`, which *is* the descriptor – which is why this
mechanism works where it matters and looks awkward only here.

```pycon
>>> capture(lambda: os.write(1, b'hi\n') and 0)
{'returncode': 0, 'stdout': 'hi\n', 'stderr': ''}
>>> capture(lambda: sys.exit('bye'))
{'returncode': 1, 'stdout': '', 'stderr': 'bye\n'}
>>> capture(lambda: 1 // 0)['stderr']
'ZeroDivisionError: integer division or modulo by zero\n'
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### cw.testing.characterize(prog, cases, `*`, out_path=None, env=None, cwd=None, timeout=30, note=None, warn_on_local_paths=True)

Record a real console script’s behaviour against `cases`, as a golden.

* **Parameters:**
  * **prog** – The command, as a list (`['python', '-m', 'priv']`) or a POSIX string.
    The list form is the cross-platform one.
  * **cases** – `argv` vectors – a list of lists, a list of `shlex` strings, or the
    path of a cases file readable by [`read_cases()`](_autosummary/cw.testing.html.md#cw.testing.read_cases).
  * **out_path** – Where to write the golden JSON. `None` returns it without writing.
  * **env** – Extra environment for the subprocess, over [`RECORDING_ENV`](_autosummary/cw.testing.html.md#cw.testing.RECORDING_ENV).
  * **cwd** – Working directory for the subprocess.
  * **timeout** – Seconds one case may take.
  * **note** – Free text stored in the golden – the commit you recorded at, say.
  * **warn_on_local_paths** – Warn when a recorded body carries a path from this machine
    (see [`local_path_hits()`](_autosummary/cw.testing.html.md#cw.testing.local_path_hits)). Nothing is rewritten either way – the warning
    exists because the golden is about to be committed and this is the last moment
    anybody looks at it.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
* **Returns:**
  The golden, as a plain dict. JSON-serialisable, with sorted keys when written, so
  re-recording an unchanged CLI produces a byte-identical file.

Do this **before** the migration, and commit the result. That is the entire method:
everything else in this module compares against what you recorded here.

### cw.testing.compare_case(recorded, fresh, `*`, strict_help=False)

The empty string if `fresh` matches `recorded`, else a readable diff.

Which fields are compared is the tier rule and nothing else: tier 1 asserts the
return code and both streams in full, tier 3 asserts the return code and the normalised
`usage:` line and leaves the `--help` body to [`diff_help()`](_autosummary/cw.testing.html.md#cw.testing.diff_help).

`strict_help=True` adds the `--help` body to a tier-3 case, compared through
`normalise_help()` so that the terminal width cannot decide the verdict. Use it when
the *rendering* is part of what the migration promised not to change – swapping argh’s
formatter for argparse’s stock one is invisible to the tier-3 fields, because it moves
only the help column and the description block.

```pycon
>>> a = {'tier': 1, 'returncode': 0, 'stdout': 'hi\n', 'stderr': '', 'usage': ''}
>>> compare_case(a, dict(a))
''
>>> print(compare_case(a, dict(a, stdout='ho\n')))
stdout:
  - hi
  + ho
```

A golden recorded under one CPython replays under another: only argparse’s own
version-dependent rendering is forgiven, and it is forgiven on both sides (see
`canonical_argparse_text()`).

```pycon
>>> quoted = "err: invalid choice: 'q' (choose from 'a', 'b')"
>>> bare = "err: invalid choice: 'q' (choose from a, b)"
>>> compare_case({'tier': 3, 'returncode': 2, 'usage': quoted},
...              {'tier': 3, 'returncode': 2, 'usage': bare})
''
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.testing.diff_help(golden, `*`, prog=None, timeout=30, env=None, cwd=None)

The advisory tier-3 diff: how every `--help` body changed. Never asserted.

`--help` output is the right thing for a human to review after a migration and the
wrong thing for a machine to assert: it wraps to `COLUMNS` and it changes for reasons
nobody minds. This returns it as text for a review queue, and returns `''` when
nothing moved.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.testing.load_golden(golden)

A golden, from a dict or the path of one, validated enough to fail usefully.

```pycon
>>> load_golden({'cw_golden': 1, 'cases': []})['cases']
[]
>>> load_golden({'cases': []})
Traceback (most recent call last):
  ...
ValueError: not a cw golden (no 'cw_golden' key): a dict
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### cw.testing.local_path_hits(text, `*`, home='~')

Which markers of the recording machine’s filesystem does `text` carry?

The third field with [`scrub_addresses()`](_autosummary/cw.testing.html.md#cw.testing.scrub_addresses)’s problem. `argparse` renders parameter
defaults into `--help`, defaults are routinely computed from `$HOME`, and a golden
is documented to be **committed** – so a recorded body routinely carries an absolute
path under the recording user’s home directory, into a public repo. Unlike an address
it cannot simply be scrubbed: what to put in its place is the caller’s decision, not
this module’s. So this reports, and [`characterize()`](_autosummary/cw.testing.html.md#cw.testing.characterize) warns.

* **Parameters:**
  * **text** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A recorded `stdout` or `stderr` body.
  * **home** – The home directory to look for, `~` expanded. Defaults to the running
    user’s; pass `None` to look only for the generic `HOME_ROOTS`.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)
* **Returns:**
  The offending substrings, most specific first, without duplicates. Empty when the
  text is clean – so it reads as a predicate too.

```pycon
>>> local_path_hits('usage: x [-h]', home=None)
[]
>>> local_path_hits('  --rootdir ROOTDIR   (default: /home/ada/.config/x)', home=None)
['/home/']
>>> local_path_hits(r'default: C:\Users\ada\AppData', home=None)
['C:\\Users']
>>> local_path_hits('default: /opt/ada/.config/x', home='/opt/ada')
['/opt/ada']
```

### cw.testing.main(argv=None)

`python -m cw.testing`. Returns an exit code; the module raises it as SystemExit.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### cw.testing.normalise_text(text)

Newline-normalise `text` so a Mac recording asserts on a Windows runner.

This is the whole of the Windows decision (option A) as it applies to tier 1.

```pycon
>>> normalise_text('one\r\ntwo\rthree\n')
'one\ntwo\nthree\n'
>>> normalise_text(None) is None
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.testing.normalise_usage(text)

The `usage:` block of `text`, whitespace-collapsed and width-independent.

`argparse` wraps the usage block to the terminal width, so the same parser prints it
over two lines at `COLUMNS=100` and five at `COLUMNS=50`. Collapsing every run of
whitespace to one space makes the two equal while keeping what actually matters: which
options exist, in which order, with which metavars.

```pycon
>>> normalise_usage('usage: prog [-h] [-v]\n\npositional arguments:\n  x')
'usage: prog [-h] [-v]'
>>> normalise_usage('usage: prog\n       [--a]\n       [--b] x')
'usage: prog [--a] [--b] x'
```

Text with no usage block at all – a command that just printed its result – normalises
to the empty string rather than raising, because “this case shows no usage line” is a
fact worth asserting too:

```pycon
>>> normalise_usage('hello world\n')
''
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.testing.parity(goldens_dir=None, `*`, out=None, verbose=False)

Replay the committed argh-recorded goldens through cw. Exit code, not an exception.

This is the definition of v1: it prints `N shapes / M cases: identical` and returns
`0`. What it asserts, per case, with **every seam on its default**
(`convention=cw.ARGH`, `decode=cw.argh_decode`, `egress=cw.argh_egress`): exit
code, stdout, stderr, and the normalised `usage:` line, byte-identical to what argh
0.31.3 produced. The `--help` bodies are recorded and not asserted (tier 3).

It is deliberately **self-contained**. The goldens were recorded from real argh against
the seven hard-case *shapes* in `cw.tests.fixtures`, not against the seven fleet
repos – so this needs stdlib plus cw, installs no fleet package, pulls no argh, and
runs on Windows. The seven real repos are gated separately, by [`replay()`](_autosummary/cw.testing.html.md#cw.testing.replay) in each
repo’s own CI, which is what a migration test is for.

* **Parameters:**
  * **goldens_dir** – Where the goldens are. `None` is the copy shipped inside `cw`.
  * **out** – Where the report goes. `None` is [`sys.stdout`](https://docs.python.org/3/library/sys.html#sys.stdout), resolved now.
  * **verbose** – Also print a line per shape that passed.
* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)
* **Returns:**
  `0` when every case is identical, `1` otherwise.

### cw.testing.pinned_env(env=None)

Context manager applying [`RECORDING_ENV`](_autosummary/cw.testing.html.md#cw.testing.RECORDING_ENV) to the **current** process.

[`characterize()`](_autosummary/cw.testing.html.md#cw.testing.characterize) hands the pins to a subprocess, where they belong. [`parity()`](_autosummary/cw.testing.html.md#cw.testing.parity)
runs in-process and needs the same pins applied here instead – `COLUMNS` above all,
since that is what `argparse` wraps to.

* **Parameters:**
  **env** – Extra pins, applied over [`RECORDING_ENV`](_autosummary/cw.testing.html.md#cw.testing.RECORDING_ENV).
* **Yields:**
  The mapping that was applied, which is what `as` gives you.

```pycon
>>> with pinned_env():
...     os.environ['COLUMNS']
'100'
>>> with pinned_env({'COLUMNS': '80'}) as pins:
...     (os.environ['COLUMNS'], pins['COLUMNS'])
('80', '80')
```

The name is lowercase because it reads as a statement rather than as a type, and it is
a function rather than a class because there is no object here worth having – the
house rule is functional over OOP, and `contextlib` is where the state machine goes.
Restoration is in a `finally`, so an exception inside the block does not leak the
pins into the rest of the process:

```pycon
>>> before = os.environ.get('COLUMNS')
>>> try:
...     with pinned_env():
...         raise RuntimeError('boom')
... except RuntimeError:
...     pass
>>> os.environ.get('COLUMNS') == before
True
```

### cw.testing.read_cases(path)

The `argv` vectors in a cases file, one per line.

Each line is either a JSON list – `["a", "b c"]` – or a POSIX `shlex` line.
Blank lines and `#` comments are skipped, and a line of `[]` (or nothing but
whitespace before a comment) is *not* a way to spell the empty argv: use `[]`
explicitly.

Both spellings exist for one reason: `shlex` is POSIX-only, so a Windows user writing
a corpus must have a form that never reaches it.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### cw.testing.replay(golden, `*`, prog=None, env=None, cwd=None, expect_diff=(), timeout=30, strict_help=False)

Re-run a golden’s cases and report, per case, whether the behaviour survived.

* **Parameters:**
  * **golden** – A golden dict, or the path of one.
  * **prog** – The command to run now. `None` reuses the golden’s own `prog`, which is
    what you want after an in-place migration and not what you want when the entry
    point moved.
  * **env** – As [`characterize()`](_autosummary/cw.testing.html.md#cw.testing.characterize).
  * **cwd** – As [`characterize()`](_autosummary/cw.testing.html.md#cw.testing.characterize).
  * **timeout** – As [`characterize()`](_autosummary/cw.testing.html.md#cw.testing.characterize).
  * **expect_diff** – `argv` vectors whose behaviour you **intend** to have changed. They
    are reported as `expected-diff`, never as a failure – and an `expect_diff`
    entry that turns out identical is reported as `unexpected-match`, because a
    migration note claiming a break that did not happen is also wrong.
  * **strict_help** – Also assert each tier-3 case’s `--help` **body**, through
    `normalise_help()`. Off by default, because a wider `--help` is usually
    not what a migration promised; on, because a *formatter* change is not visible
    in any of the fields tier 3 asserts. When it is off, a body that moved is still
    reported – as the non-fatal status `help-differs` – so that a migration is
    never told “identical” about output that visibly changed.
* **Returns:**
  `argv`, `status` and `diff`.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

Statuses are `identical`, `differs`, `help-differs`, `expected-diff` and
`unexpected-match`. [`assert_replay()`](_autosummary/cw.testing.html.md#cw.testing.assert_replay) is the version that raises, and it raises
on `differs` and `unexpected-match` only.

### cw.testing.scrub_addresses(text)

Replace object-repr memory addresses with a placeholder.

The one **content** normalisation in this module, and it exists because a golden that
records `<list_iterator object at 0x1017642e0>` asserts the heap layout of the machine
that recorded it. It is applied at record time as well as at replay time, so the
committed golden shows what is actually being asserted rather than hiding it in the
comparator.

```pycon
>>> scrub_addresses('<map object at 0x104f2b910>')
'<map object at 0xADDR>'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### cw.testing.scrub_exe_suffix(text, program)

Strip Windows’ `.exe` off the program name a CLI prints about itself.

`argparse` derives `prog` from `os.path.basename(sys.argv[0])`, and on Windows a
console script is installed as `opsward.exe`. So the *same* CLI, at the same commit,
reports `usage: opsward ...` on a Mac and `usage: opsward.EXE ...` on a Windows
runner – and every case that prints a usage line or an error prefix differs. That is a
fact about packaging, not about the command line, and this module promises that “a
golden recorded on a Mac asserts cleanly on a Windows runner”.

Only the *program’s own* stem is rewritten, so a CLI that talks about some other
`.exe` is left alone. The match is case-insensitive because the shim’s extension is
reported as `.EXE` on some Windows configurations and `.exe` on others – which
would otherwise make two Windows runners disagree with each other.

`program` is the **whole command**, not just its first word, because the console
script is not always the first word: a caller may pass `['python', 'toy.exe']` as
readily as `['opsward.exe']`, and `argparse` names whichever of them landed in
`sys.argv[0]`. Every part is considered; a part that is not the program yields a stem
that appears nowhere in the text, so considering it costs nothing.

Both path separators are handled, and the replacement is a function rather than a
template string, because a Windows path reaches this on a POSIX host – through a
golden’s recorded `prog` – where `os.path.basename` does not split on a backslash
and `re.sub` would read the remaining `\p` as a bad escape.

```pycon
>>> scrub_exe_suffix('usage: opsward.EXE [-h]', r'C:\Scripts\opsward.exe')
'usage: opsward [-h]'
>>> scrub_exe_suffix('usage: toy.EXE [-h]', ['/usr/bin/python', '/tmp/toy.exe'])
'usage: toy [-h]'
>>> scrub_exe_suffix('usage: opsward [-h]', '/usr/local/bin/opsward')
'usage: opsward [-h]'
>>> scrub_exe_suffix('run setup.exe first', '/usr/local/bin/opsward')
'run setup.exe first'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# ai-agents.html.md

# For AI agents

`cw` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Instruction files

Files agents read before working in this repository.

- [`.claude/CLAUDE.md`](https://github.com/i2mint/cw/tree/HEAD/.claude/CLAUDE.md): read by Claude Code

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://i2mint.github.io/cw/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`cw.md`](https://i2mint.github.io/cw/cw.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://i2mint.github.io/cw/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-31 19:41 UTC** from commit 4d8b8dc on branch master, for **cw 0.1.21** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 4d8b8dc476f42c4dd84076f2499b9af64eff34ba |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/cw             |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/cw                                                                     |
| Run          | 53026971242                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 4d8b8dc476f42c4dd84076f2499b9af64eff34ba (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.36  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #803878                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.1.21, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/cw && cd cw
git checkout 4d8b8dc476f42c4dd84076f2499b9af64eff34ba
pip install "epythet==0.2.36"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


