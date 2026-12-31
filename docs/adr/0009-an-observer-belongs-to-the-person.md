# ADR-0009: An observer belongs to the person who runs the command

- **Status:** accepted
- **Date:** 2026-12-31

## Context

Somebody who has many CLIs wants to know which commands get used: which to keep solid, which to drop, whether a new one was ever tried. Every CLI built on cw goes through `cw.run`, so it can be answered in one place. Without that, each CLI wraps its own `main`, and each wrapper is one more thing that can break the command.

[ADR-0001](0001-the-v1-seam-table.md) allows cw three seams and says that the list of what is not a seam is as binding as the list of what is.

## Decision

1. **The environment variable `CW_OBSERVER` names a function, `package.module:function`.** After a command has ended, `run` calls it with three positional arguments: the program (the root parser's `prog`), the command's own words (`"db migrate"`, `""` when the parser is itself the command), and the exit code, or `None` when an exception went through.
2. **It is not a fourth seam.** The three seams are what a CLI's author decides about its grammar and its output. This one is decided by whoever runs the command, like `CW_QUIET` and like shell completion, so there is no `observer=` keyword.
3. **It is told names, never values.** Both words come from the parser, not from `argv`. A help page, a usage error and a bare group are not commands that ran, and are not told.
4. **It cannot change the command.** It is called last. What it raises is dropped, `SystemExit` included, and a missing module is treated the same way. Ctrl-C still ends the program.
5. **Unset, it costs one environment lookup.** cw records nothing and names no recorder.

## Consequences

- An observer that is misspelled does nothing and says nothing. That is the price of point 4, so a recorder should offer its own check.
- The observer runs in the command's process, so its time is added to the command's. Keeping it small is the observer's job.
- The variable names code to import. Whoever can set a process's environment can already run code in it (`PYTHONPATH`, `PYTHONSTARTUP`), so this opens nothing new.

## Alternatives considered

- **An `observer=` keyword on `run` and `dispatch`.** Every CLI would have to pass it, which is the wrapping this avoids.
- **An entry-point group.** Installing a package would switch it on everywhere, and looking the group up costs every command several milliseconds.
- **Recording in cw itself.** Where and what to record is no business of a command-line library.
