# About this build

This documentation was built on **2026-12-21 09:27 UTC** from commit 07c8450 on branch master, for **cw 0.1.18** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.18) is behind the latest release on PyPI (0.1.19): `pip install cw` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 07c8450b27d9e197888abb57bf35cd11bdbb7285 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/cw             |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/cw                                                                     |
| Run          | 50769515954                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 07c8450b27d9e197888abb57bf35cd11bdbb7285 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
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

Latest release: 0.1.19, newer than the documented version (0.1.18).

## Reproduce

```bash
git clone https://github.com/i2mint/cw && cd cw
git checkout 07c8450b27d9e197888abb57bf35cd11bdbb7285
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
