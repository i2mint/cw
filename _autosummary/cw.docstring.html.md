# cw.docstring

Per-parameter help from a Google-style `Args:` docstring section.

[`split_args_section()`](#cw.docstring.split_args_section) cuts a docstring into the description (without the `Args:`
block) and `{parameter: text}`; [`documented_help()`](#cw.docstring.documented_help) turns one entry into the help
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

| [`ARGS_HEADERS`](#cw.docstring.ARGS_HEADERS)   | Section headers that open a parameter list.                                 |
|-----------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`NOT_SET`](#cw.docstring.NOT_SET)        | What the help column says for a parameter whose default is `None` or empty. |

### Functions

| [`documented_help`](#cw.docstring.documented_help)(text[, default, flag])   | The help-column string for one documented parameter.            |
|-------------------------------------------------------------------------------------------|-----------------------------------------------------------------|
| [`split_args_section`](#cw.docstring.split_args_section)(doc)                  | `(description without the Args block, {parameter: help text})`. |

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
