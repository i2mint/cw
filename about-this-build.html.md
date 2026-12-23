# About this build

This documentation was built on **2026-12-23 15:01 UTC** from commit 855c26f on branch master, for **cw 0.1.19** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 855c26fc6f6df47d32a6828ff618b0b9bb4c49c2 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/cw             |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/cw                                                                     |
| Run          | 51362345919                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 855c26fc6f6df47d32a6828ff618b0b9bb4c49c2 (in the history of the built commit) |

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

Latest release: 0.1.19, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/cw && cd cw
git checkout 855c26fc6f6df47d32a6828ff618b0b9bb4c49c2
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
