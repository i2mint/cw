# ADR-0009: An observer belongs to the person who runs the command

- **Status:** accepted
- **Date:** 2026-12-31

## Context

Somebody who has many CLIs wants to know which commands get used: which to keep solid, which to drop, whether a new one was ever tried. Every CLI built on cw goes through `cw.run`, so it can be answered in one place. Without that, each CLI wraps its own `main`, and each wrapper is one more thing that can break the command.

[ADR-0001](0001-the-v1-seam-table.md) allows cw three seams and says that the list of what is not a seam is as binding as the list of what is.

## Decision

1. **The environment variable `CW_OBSERVER` names a function, `package.module:function`.** After a command has ended, `run` calls it with one mapping: `prog` (the program), `command` (its own words, `"db migrate"`, or `""` when the parser is itself the command) and `code` (the exit code, or `None` when an exception went through). One mapping, so that a later key breaks no observer.
2. **It is not a fourth seam.** The three seams are what a CLI's author decides about its grammar and its output. This one is decided by whoever runs the command, like `CW_QUIET` and like shell completion, so there is no `observer=` keyword.
3. **It is handed names, never values.** `command` is the way through the parsers, by the names they are registered under. `prog` is what the CLI's author gave; without one, the module run with `-m` or the script's bare name, never the path typed. A help page, a usage error and a bare group are not commands that ran, and are not told. Nor is a command that another cw command calls in the same thread or task: the person ran the outer one. One it starts in a thread of its own is told.
4. **What it raises changes nothing.** It is called last, after the command's output is flushed, and anything it raises but Ctrl-C is dropped. A missing module is treated the same way. While it runs the variable names nobody (`:`), for this process and the ones it starts, so an observer that runs a cw command does not call itself. One that starts it with an environment of its own must pass `CW_OBSERVER=:` on, or, named in the file, it is told of that one too and never ends. A command that begins in another thread meanwhile is not told, nor is any in a process that another thread forks meanwhile.
5. **Unset, it costs a few microseconds**: two environment lookups and one look for the file of point 6. cw records nothing and names no recorder.
6. **A file can say it too** (added the same day): `cw/observers` in the person's configuration folder (`$XDG_CONFIG_HOME`, or `~/.config`), one line per program, `notes  package.module:function`, with `*` for every program that has no line. A variable has to be put in a shell's own settings, reaches only what that shell starts, and is the same for every program. The variable goes before the file: set, it is the observer of every program, and set to `:`, or empty where the system keeps an empty variable (Windows does not), there is none. A program that has no line is still the one the person ran, so a listed one that it calls in the same thread is not told. What follows the function on a line is ignored, so that a later cw can give it a meaning without an older one, reading the same file, going silent; of two lines for one program the last holds, and somebody who wants two observers names a function that calls both. A program whose name holds a space (`python -m notes`, given as its `prog`) is reached by `*` alone.
7. **The file does not keep a command from running.** It is read before the command, so what is not a regular file of at most 64 KB says nothing: a pipe would be waited for, and a link to the standard input would eat it. Without a home folder there is no file: a relative path would let whoever wrote the current folder choose the code that runs.

## Consequences

- An observer that is misspelled does nothing and says nothing. That is the price of point 4, so a recorder should offer its own check.
- The observer runs in the command's process, so its time is added to the command's. Keeping it small is the observer's job.
- It is code in the command's own process. One that hangs or calls `os._exit` still harms the command, and one that looks can find `sys.argv` and an exception on its way through. It is the person's own code, chosen by them; cw only promises not to hand these over.
- With `standalone=False` it is told when the function returns, so a generator is told before its body has run.
- The variable names code to import. Whoever can set a process's environment can already run code in it (`PYTHONPATH`, `PYTHONSTARTUP`), so this opens nothing new. The same holds for the file, which is in the folder where that person's shell and editor are configured.
- A home folder on a network disk that hangs holds every cw command while the file is looked for, also one that would not have touched the home folder. `CW_OBSERVER=:` avoids the look.

## Alternatives considered

- **An `observer=` keyword on `run` and `dispatch`.** Every CLI would have to pass it, which is the wrapping this avoids.
- **An entry-point group.** Installing a package would switch it on everywhere, and looking the group up costs every command several milliseconds.
- **Recording in cw itself.** Where and what to record is no business of a command-line library.
