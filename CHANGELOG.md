# Changelog

## Unreleased

Contributor-facing fixes; the published package is unchanged.

- The gate-files architecture test considers only files git would track (`git ls-files --cached
  --others --exclude-standard`), so `dist/.gitignore` from `uv build` or a `.gitignore` in another
  ignored directory no longer fails the pre-push hook. A tracked or not-ignored stray gate file still
  fails. A listed directory entry (nested repository, submodule, link to a directory) fails it too,
  and so do `.ignore`, `pytest.toml`, `.pytest.toml` and `.pytest.ini`, which ruff, jscpd and pytest
  read. Plant copies are git repositories.
- `tools.process.run_tool` removes `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`,
  `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_COMMON_DIR`, `GIT_PREFIX`,
  `GIT_NAMESPACE`, `GIT_CEILING_DIRECTORIES` and every `GIT_CONFIG*` variable from the environment of
  every child process, so tests run from a hook (a push from a linked worktree) no longer act on the
  pushing repository's config. A regression test runs one test of each affected suite with `GIT_DIR`
  and `GIT_WORK_TREE` pointing at a decoy repository and checks the decoy is unchanged.

## 1.0.0 - 2026-12-13

First release of py-metz, Sandi Metz's rules for Python, with the semantics of eslint-plugin-metz.

- `py-metz lint` checks counted lines (module 100, function body 5; test modules 150 and test
  functions 10), parameters (4, counting option-bag fields, rest parameters and type-parameter
  bounds) and reasoned waivers. It also reports `unused-waiver`, `unformatted` (the file is not
  `ruff format` output), `parse-error` and `unreadable`.
- `py-metz directives` rejects every suppression comment except the reasoned waiver: `noqa`,
  `type: ignore`, pyright, basedpyright, ruff, pylint, fmt, yapf, mypy, flake8, isort, pragma,
  coverage, pyre, ty, pyrefly, pytype, bandit and jscpd forms, including a jscpd marker inside a
  string literal.
- `py-metz --version`. Exit status 0 means no findings, 1 at least one finding, 2 a usage,
  configuration, path or formatter error.
- Output is one `{path}:{line}:{column} {rule} {message}` line per finding; control and
  bidirectional characters in names are escaped.
- Configuration: `[tool.py-metz] test-files` in `pyproject.toml` selects the modules that get the
  test limits.
- ruff (`>=0.17.7,<0.18`) is the one runtime dependency. py-metz finds it in its interpreter's
  scripts directory, the user scheme scripts directory (`pip install --user`) or on `PATH`.
- A documented pre-commit hook checks the staged text, and file names with spaces work.
- Requires CPython 3.13 on Linux or macOS. MIT licence.
