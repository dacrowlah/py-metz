# Tooling

## Pins

| Tool | Version | Python range (PyPI, 2026-12-12) |
| --- | --- | --- |
| uv (Homebrew) | 0.13.15 | |
| CPython | 3.13 | |
| ruff | 0.17.7 | >=3.7 |
| basedpyright | 1.40.2 | >=3.10 |
| import-linter | 2.17 | >=3.11 |
| pytest | 9.2.0 | >=3.10 |
| mutmut | 3.10.0 | >=3.10 |

## Gates

| Stage | Tool | Pre-commit | Has plants |
| --- | --- | --- | --- |
| toolchain | `tools/check_toolchain.py` | no | yes |
| format | `ruff format --check` | yes | yes |
| lint | `ruff check` | yes | yes |
| metz | `py-metz lint` then `py-metz directives` over `src tests tools` | yes | yes |
| types | `basedpyright` | no | yes |
| architecture | `lint-imports` (`tests/architecture` runs in the tests stage) | no | yes |
| duplicates | `tools/check_duplicates.py` (jscpd 5.4.3 through npx) | no | yes |
| tests | `pytest` then `tools/check_test_count.py` | no | yes |

Preflight runs the stages in this order and stops at the first failure: `tools/preflight` for all,
`tools/preflight --stage <name>` for one.

## Self-lint

The `metz` stage runs the `py-metz` console script (installed by `uv sync --locked`) over its own
tree, after `format` because counts are measured on formatter output. `[tool.py-metz] test-files =
["tests/**/test_*.py"]` in `pyproject.toml` gives the test limits to modules under `tests/` only. The
pre-commit hook runs both commands on the staged files after a `--`, which ends option parsing.

## Architecture test

`tests/architecture/` enforces seven rules over the real tree with the checker package
`tests/support/architecture/` (one module per rule): the layer import allowlist, the `src/py_metz`
layout, the Law of Demeter over `src`, `tests` and `tools`, no vendor words in layer names, the
`pyproject.toml` guards, the gate files and plain-ASCII Python files, and no `unittest.mock`, `monkeypatch` or `mocker`. Each checker is proven
on fixture files named `*.pyfixture`, which are parsed as text and never imported. The
`per-file-ignores` guard lists the exact entries, including the `S314` entry for
`tools/check_test_count.py`: that module parses the JUnit report pytest wrote in the same run, which is
not untrusted input, and ruff 0.17.7 flags `xml.etree.ElementTree` parsing there (`S404` and `S405` do
not fire).

The gate-files rule keeps gate configuration in `pyproject.toml`: a `ruff.toml`, `.ruff.toml`,
`pyrightconfig.json`, `.basedpyright` baseline, nested `pyproject.toml`, `.importlinter`, `conftest.py`, `setup.cfg`,
`tox.ini`, `pytest.ini`, `pytest.toml`, `.pytest.toml`, `.pytest.ini`, `.ignore` or nested `.gitignore` anywhere in the tree fails it, and so does an edit to
the root `.gitignore` or to `[tool.py-metz]`, because each of them can switch a gate off for one file.

The gate-files rule looks only at files git would track (`git ls-files --cached --others
--exclude-standard`), so a `.gitignore` inside an ignored directory such as `dist/` is not a stray. A listed entry that is a
directory (a nested repository, a submodule or a link to a directory) also fails the rule, except the
environment, cache, `node_modules`, `.git` and `.preflight` directories, and a plant copy is a fresh `git init` of the listed files.
`tools.process.run_tool` removes the git state variables (`GIT_DIR`, `GIT_WORK_TREE`,
`GIT_INDEX_FILE`, the object directory variables, `GIT_COMMON_DIR`, `GIT_PREFIX`, `GIT_NAMESPACE`,
`GIT_CEILING_DIRECTORIES` and `GIT_CONFIG*`) from every child, so a test run from a hook never acts on
the hook's repository.

## Duplicate gate

`tools/check_duplicates.py` runs jscpd with `--min-tokens 50` over `src`, `tests` and `tools`. A
clone of 100 tokens or more fails; a clone of 50 to 99 tokens is printed as `review:` and does not
fail. A `jscpd:ignore` marker fails in a comment or a string literal, since jscpd honours it in both. jscpd 5.4.3 writes
`.preflight/jscpd/jscpd-report.json` with `duplicates[].tokens`, `firstFile.name`, `firstFile.start`,
`secondFile.name`, `secondFile.start` and `statistics.total.sources`. The gate passes `--absolute` and
strips the repository root, so clone lines read `src/...`, `tests/...` or `tools/...`. jscpd runs with
`--config tools/jscpd.json`; a `.jscpd.json` anywhere in the repository, or an edit to
`tools/jscpd.json`, fails the architecture test, because jscpd reads a discovered `.jscpd.json`.

## Hooks

`.githooks/pre-commit` checks what is staged, not the working tree. It lists the staged Python files
with `git diff --cached --name-only --diff-filter=ACMRT -z -- ':(glob)**/*.py'` (after unsetting
`GIT_LITERAL_PATHSPECS`), writes the index to a temporary directory with `git checkout-index
--all`, and runs `ruff format --check`, `ruff check`, `py-metz lint` and `py-metz directives`
there, the last two from the snapshot's own `src` through `PYTHONPATH`. Names pass NUL-separated
through `xargs -0`, so a file name with a space works and an unstaged edit changes nothing. The
tools come from the repository's own environment (`uv run --locked --project`). `git config
core.hooksPath .githooks` activates it. The pre-push hook runs only on `git push`.

## Install test

`tests/install/` builds a wheel from the tree and installs it four ways: into a fresh venv
(`uv venv` and `uv pip install`), with `uv tool install`, with `pip install --user` into an
isolated `HOME` and `PYTHONUSERBASE`, and into a venv without ruff whose only ruff is on `PATH`. Each installation runs `py-metz lint` over a sample project
with a bare `PATH`: a file with five parameters exits 1 with the finding, a clean file exits 0.
The `pip install --user` case finds ruff only in the user scheme scripts directory. mutmut
deselects these tests because the copy it runs in is not the tree to build.

## Plants

A plant is a deliberate defect that a gate must catch. A gate without a plant is unproven. The 68
plant files live in `tools/plants/<gate>/<name>.json`; `uv run python -m tools.prove_gates --all`
runs them, `--plant <file>` runs one file from any path, and `--if-needed` runs them only when the
gate inputs changed.

- A plant names a `target`, a `mode` (`create`, `append`, `replace` with a `find` text, `delete`), the
  `stage` it runs (`*` means every preflight stage, for the control plant), whether the stage must
  `fail` or `pass`, and for a failing plant a `message` that its output must contain. `encoding`
  `latin-1` writes one byte per code point.
- Each run copies the files listed by `git ls-files -co --exclude-standard` into a fresh temporary
  directory, links `.venv`, applies the plant there and runs `python -m tools.preflight --stage
  <stage>` with `PATH` and `PYTHONPATH` pointing at the copy. The real tree is hashed before and
  after and must not change.
- `tools/gate-inputs.json` lists the globs that make the gate inputs, the architecture checker
  `tests/support/architecture/**` among them. `--if-needed` keeps a marker under
  `<git common dir>/py-metz-plants/<key>`; after a full pass it exits 1 with `plants passed; push
  again`, so a pre-push never pushes on a stale connection. `.githooks/pre-push` runs preflight and
  then `--if-needed`.
- Every fail plant pins a message and has a pass twin where one exists; `control/no-op`
  creates an empty module and every stage must pass.
- Wall time with ruff 0.17.7 on a cloud container: `--all` about 1m30s for 68 plants, `tools/preflight` 6s.
- The pre-commit hook has no plant: a hook is not a preflight stage, and the stages it repeats
  (format, lint, metz) are planted.

## Mutation proof

mutmut does not mutate module-level statements, so module-level constants are pinned by boundary
tests (see `testing.md`).

Run it with `uv run mutmut run`, then `uv run mutmut results` (lists every mutant that is not
killed; `--all true` lists them all) and `uv run mutmut show <name>` for one diff. It is a proof
tool, not a preflight stage. Delete `mutants/` before a run after renaming or moving functions:
its recorded test coverage goes stale and shows renamed functions as `no tests`.

Configuration (`[tool.mutmut]` in `pyproject.toml`):

- `source_paths` lists `src/py_metz/`, `tools/` and `tests/support/architecture/`. It takes
  directories; the architecture checker is a package, so its directory is
  named and no single-file path is needed. `also_copy` is not needed: `tests/` is copied for the
  run and `pythonpath = ["."]` finds `tools` and `tests` in the copy.
- `pytest_add_cli_args_test_selection` selects `tests/` and deselects the tests that read the
  real repository tree or build it and cannot hold in the copy mutmut runs in (`mutants/`): the two
  layer import scans, the source layout scan, the plain-ASCII scan, `tests/tools/test_hooks.py`,
  `tests/tools/test_pre_commit.py`, `tests/install` and the decoy-repository test in
  `tests/tools/test_git_isolation.py` (it starts a nested pytest run). The copy holds trampoline
  imports and `.meta` files in `src` and has no `.githooks`. The domain layer scan and the layout scan have fixture twins
  in `tests/architecture/test_checker_trees.py`; `test_hooks.py` and `test_pre_commit.py` read only `.githooks` and the project files, which is
  outside `source_paths`. All of them still run in preflight.
- mutmut runs on Linux, macOS and Windows (no `fork` on Windows); only Linux was exercised here.
- `# pragma: no mutate` is not used: `py-metz directives` rejects it.

Result (mutmut 3.10.0, Linux): 3161 mutants, 3160 killed, 0 survived, 1 timeout, 0 no tests,
0 suspicious, 0 skipped. Per source path: `src/py_metz/` 1757, `tools/` 1000,
`tests/support/architecture/` 404. A full run takes about one minute. One `is_file` inversion in
the file reader times out on some runs instead of failing; a timeout counts as proven.

Some literals moved to module level (`ENCODING`, `DISTRIBUTION`, `BMP_DIGITS`) so that no
equivalent mutant exists for them; each is pinned by a behaviour test, as the boundary-test model
requires. Equivalent mutants were removed by rewriting the code, never by a pragma: file reads go through
`tools.files.read_utf8` and the default `bytes.decode()`; calls spawn through `Popen` (no `check`
argument to mutate); `_qualified` in the weights module is the same test as `_bag` and was folded
into it; ruff reads stdin from `--stdin-filename` alone (a trailing `-` was ignored).

## Known traps

- A `# metz: disable-next-line max-counted-lines` waiver on the line above the first code line waives
  the file limit for the whole module, as the same comment does in eslint-plugin-metz. Review such a
  waiver as a whole-file waiver.

## Verify at build start

1. uv installs from Homebrew; record `uv --version` (recorded above: 0.13.15).
2. Latest stable ruff, basedpyright, import-linter, pytest, mutmut and their Python ranges (table above).
3. `uv init --package` build-system block for the installed uv (`uv_build>=0.13.15,<0.14.0`).
4. basedpyright option names `enableTypeIgnoreComments`, `reportIgnoreCommentWithoutRule`,
   `reportUnnecessaryTypeIgnoreComment` (accepted by basedpyright 1.40.2: 0 errors, 0 warnings).
5. pytest 9.2 `strict = true` ini option and `empty_parameter_set_mark = "fail_at_collect"` (accepted).
6. import-linter 2.17 `|` independent-siblings syntax in a `layers` contract (accepted: 1 kept).
7. jscpd 5.4.3 flags, Python format support and JSON report field names.
8. `ruff format --stdin-filename` config discovery, user-level ruff config leakage and the exit status
   on a syntax error. Recorded with ruff 0.17.7: config is discovered from the ancestors of
   the stdin filename only, so the adapter passes `<cwd>/<path>` and rewrites that name back in
   stderr; with no project config ruff falls back to the user-level config (the tests that pin ruff's
   defaults write an empty `[tool.ruff]` table); a syntax error exits 2 with `error: Failed to parse
   <file>:<line>:<column>: <message>`; a broken ruff configuration also exits 2 and starts with
   `ruff failed`, which the adapter reports as formatter unavailable; `--no-force-exclude` keeps a
   consumer's `force-exclude` from skipping formatting.
9. `ruff format` keeps each corpus fixture unchanged and each plant's Python content.
10. `ruff.find_ruff_bin` exists in the ruff wheel. Recorded: it exists but the package ships no
    type stubs (basedpyright `reportMissingTypeStubs`), so the tests resolve the binary from
    `sysconfig.get_path("scripts")`; the composition root resolves it without that import.
11. Python 3.13 `tokenize` start positions for multi-line f-string parts.
12. `PurePath.full_match("**/test_*.py")` matches both `test_a.py` and `tests/unit/test_a.py`.
13. Exact output text for the plants, read from the real tools: `ruff format --check` prints
    ` --> <path>:1:2` under `unformatted: File would be reformatted`; `ruff check` prints
    ``T201 `print` found``; basedpyright prints `reportAssignmentType`; import-linter prints
    `Clean Architecture layers BROKEN`; pytest on an empty test tree prints `collected 0 items`
    (the `no tests ran` summary appears only when no warning is printed, and the empty `testpaths`
    warning is); a strict xfail that passes prints `[XPASS(strict)]`.
14. mutmut configuration keys, `source_paths`, `also_copy`, results listing, module-level statements
    and macOS support. Recorded under "Mutation proof"; macOS was not run.
15. (retired: the release is published to PyPI.)
16. `uv lock --check` reports a removed dev dependency without network access. Recorded: the
    `toolchain/stale-lock` plant fails with `uv.lock is out of date` in the sandbox.
17. `shutil.which("uv")` resolves inside `uv run`, and `git clone` of a local repo leaves
    `core.hooksPath` unset in the clone.
