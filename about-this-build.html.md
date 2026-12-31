# About this build

This documentation was built on **2026-12-31 15:31 UTC** from commit b34ffde on branch master, for **cw 0.1.20** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.20) is behind the latest release on PyPI (0.1.21): `pip install cw` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | b34ffde5f98cb188dffcc6e7bd4c1f4d92ba986a |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/cw             |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/cw                                                                     |
| Run          | 52990819031                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | b34ffde5f98cb188dffcc6e7bd4c1f4d92ba986a (in the history of the built commit) |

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

Latest release: 0.1.21, newer than the documented version (0.1.20).

## Reproduce

```bash
git clone https://github.com/i2mint/cw && cd cw
git checkout b34ffde5f98cb188dffcc6e7bd4c1f4d92ba986a
pip install "epythet==0.2.36"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
