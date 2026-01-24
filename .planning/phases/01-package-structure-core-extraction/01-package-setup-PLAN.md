---
wave: 1
depends_on: []
files_modified:
  - src/c1v_id/__init__.py
  - src/c1v_id/py.typed
  - pyproject.toml
  - LICENSE
autonomous: true
agent: general-purpose
---

# Plan: Package Setup

## Objective
Create the src layout package structure with pyproject.toml, MIT LICENSE, and py.typed marker. This establishes the foundation for the c1v-id PyPI package.

## Requirements Addressed
- PKG-02: Package uses src layout with pyproject.toml
- PKG-04: Package has minimal dependencies (pandas, rapidfuzz, pyyaml)
- PKG-05: Package includes py.typed marker for type hints
- PKG-06: Package licensed under MIT

## Tasks

<task id="1">
<title>Create src/c1v_id directory structure</title>
<action>
Create the following directory structure:
```
/Users/davidancor/coding/c1v-identity/src/c1v_id/
├── __init__.py
└── py.typed
```

The `__init__.py` should be a placeholder that will later export the public API:
```python
"""
c1v-id: Identity resolution for AI applications.

Resolve duplicate records into unified golden records in 10 lines of Python.
"""

__version__ = "0.1.0"

# Public API will be exported here after core modules are extracted
```

The `py.typed` file should be empty (marker file for PEP 561).
</action>
<verification>
- Directory exists: `ls -la /Users/davidancor/coding/c1v-identity/src/c1v_id/`
- __init__.py contains __version__
- py.typed exists and is empty
</verification>
</task>

<task id="2">
<title>Create pyproject.toml with package metadata</title>
<action>
Create `/Users/davidancor/coding/c1v-identity/pyproject.toml` with the following content:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "c1v-id"
version = "0.1.0"
description = "Identity resolution for AI applications - resolve duplicates in 10 lines of Python"
readme = "README.md"
license = "MIT"
requires-python = ">=3.10"
authors = [
    { name = "David Ancor" }
]
keywords = [
    "identity-resolution",
    "entity-matching",
    "record-linkage",
    "deduplication",
    "golden-record",
    "ai",
    "langchain",
    "mcp"
]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Topic :: Scientific/Engineering :: Artificial Intelligence",
    "Typing :: Typed",
]
dependencies = [
    "pandas>=2.0.0",
    "rapidfuzz>=3.0.0",
    "pyyaml>=6.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
    "mypy>=1.0.0",
    "ruff>=0.1.0",
]

[project.urls]
Homepage = "https://github.com/davidancor/c1v-id"
Documentation = "https://github.com/davidancor/c1v-id#readme"
Repository = "https://github.com/davidancor/c1v-id"
Issues = "https://github.com/davidancor/c1v-id/issues"

[tool.hatch.build.targets.sdist]
include = [
    "/src",
]

[tool.hatch.build.targets.wheel]
packages = ["src/c1v_id"]

[tool.mypy]
python_version = "3.10"
strict = true
warn_return_any = true
warn_unused_configs = true

[tool.ruff]
target-version = "py310"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```
</action>
<verification>
- File exists: `cat /Users/davidancor/coding/c1v-identity/pyproject.toml`
- Contains name = "c1v-id"
- Contains dependencies: pandas, rapidfuzz, pyyaml
- Contains requires-python = ">=3.10"
- Hatch build backend configured
</verification>
</task>

<task id="3">
<title>Create MIT LICENSE file</title>
<action>
Create `/Users/davidancor/coding/c1v-identity/LICENSE` with MIT license text:

```
MIT License

Copyright (c) 2024 David Ancor

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
</action>
<verification>
- File exists: `cat /Users/davidancor/coding/c1v-identity/LICENSE`
- Contains "MIT License"
- Contains copyright holder name
</verification>
</task>

<task id="4">
<title>Verify package can be installed locally</title>
<action>
Run the following commands to verify the package structure is valid:

```bash
cd /Users/davidancor/coding/c1v-identity
pip install -e . --dry-run
```

If dry-run succeeds, the package structure is correct. The actual installation will be tested in the validation plan after core modules are extracted.
</action>
<verification>
- `pip install -e . --dry-run` completes without errors
- No missing file warnings
</verification>
</task>

## must_haves
- [ ] src/c1v_id/__init__.py exists with __version__ = "0.1.0"
- [ ] src/c1v_id/py.typed exists (empty marker file)
- [ ] pyproject.toml exists with correct metadata and minimal deps (pandas, rapidfuzz, pyyaml)
- [ ] LICENSE file exists with MIT license
- [ ] Package structure validates with pip install --dry-run
