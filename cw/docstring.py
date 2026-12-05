"""Per-parameter help from a Google-style ``Args:`` docstring section.

:func:`split_args_section` cuts a docstring into the description (without the ``Args:``
block) and ``{parameter: text}``; :func:`documented_help` turns one entry into the help
string cw puts in the help column when ``Convention.help_from_docstring`` is on.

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
'Copy a thing.\\n\\nReturns:\\n    nothing.'
>>> params
{'src': 'where from, over two lines.', 'dest': 'where to.'}
"""

import re
from typing import Any, Dict, Optional, Tuple

from cw.base import MISSING, DocumentedHelp

#: Section headers that open a parameter list.
ARGS_HEADERS = ("Args", "Arguments", "Parameters")

#: What the help column says for a parameter whose default is ``None`` or empty.
NOT_SET = "(not set)"

_HEADER = re.compile(r"^(?P<indent>\s*)(?P<name>[A-Z][A-Za-z ]*):\s*$")
#: ``name (type): text``; the type may nest parentheses one level (``tuple(int, int)``).
_ENTRY = re.compile(
    r"^(?P<name>\*{0,2}\w+)\s*(\((?:[^()]|\([^()]*\))*\))?\s*:\s*(?P<text>(?!//).*)$"
)
#: An entry that already says what the default is ("Defaults to 3.") gets no suffix.
_STATES_DEFAULT = re.compile(r"\bdefaults?\b\s*(to\b|is\b|:|=)", re.IGNORECASE)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def split_args_section(doc: Optional[str]) -> Tuple[Optional[str], Dict[str, str]]:
    """``(description without the Args block, {parameter: help text})``.

    A docstring with no ``Args:`` section comes back unchanged with no entries.

    >>> split_args_section('Just a summary.')
    ('Just a summary.', {})
    >>> split_args_section(None)
    (None, {})
    """
    if not doc:
        return doc, {}
    lines = doc.splitlines()
    for start, line in enumerate(lines):
        match = _HEADER.match(line)
        if match and match["name"] in ARGS_HEADERS and not match["indent"]:
            break
    else:
        return doc, {}
    header_indent = _indent(lines[start])
    end = start + 1
    entries: Dict[str, str] = {}
    current: Optional[str] = None
    entry_indent: Optional[int] = None
    while end < len(lines):
        line = lines[end]
        if line.strip():
            if _indent(line) <= header_indent:
                break
            if entry_indent is None:
                entry_indent = _indent(line)
            entry = (
                _ENTRY.match(line.strip()) if _indent(line) <= entry_indent else None
            )
            if entry:
                current = entry["name"].lstrip("*")
                entries[current] = entry["text"].strip()
            elif current is not None:
                entries[current] = f"{entries[current]} {line.strip()}".strip()
        end += 1
    # Drop the block, and the blank line that separated it from what came before.
    kept = lines[:start]
    while kept and not kept[-1].strip():
        kept.pop()
    rest = lines[end:]
    if kept and rest and rest[0].strip():
        kept.append("")
    description = "\n".join(kept + rest).strip("\n")
    return description, entries


def documented_help(text: str, default: Any = MISSING, *, flag: bool = False) -> str:
    """The help-column string for one documented parameter.

    The default is stated once, here: ``(default: X)`` for a real default and
    ``(not set)`` for ``None`` or an empty one, so the formatter's own
    ``(default: ...)`` suffix is not added a second time (:class:`~cw.base.DocumentedHelp`).
    A switch (``flag``) states no default at all.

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
    """
    text = text.replace("%", "%%")
    if flag or default is MISSING or _STATES_DEFAULT.search(text):
        return DocumentedHelp(text)
    if default is None or (
        isinstance(default, (str, tuple, list, dict, set, frozenset)) and not default
    ):
        return DocumentedHelp(f"{text} {NOT_SET}")
    return DocumentedHelp(f"{text} (default: %(default)s)")
