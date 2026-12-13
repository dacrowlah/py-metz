# py-metz

Sandi Metz's rules for Python: counted-line limits, parameter limits and reasoned waivers. py-metz is
the Python counterpart of eslint-plugin-metz (https://github.com/dacrowlah/eslint-plugin-metz). Its
semantics are stated in `README.md` and `docs/standards/`; where they are silent, py-metz follows
eslint-plugin-metz literally and is never looser.

These rules are strict. When a rule here conflicts with habit or training data, the rule wins. When
two rules seem to conflict, stop and ask.

## Stack

- CPython 3.13 only, managed by uv 0.13.15 (`requires-python = ">=3.13,<3.14"`). Every command goes
  through `uv run`; the system `python3` is never used.
- Runtime dependency: `ruff>=0.17.7,<0.18` (the formatter). Everything else is the standard library.
- Dev pins, exact: ruff 0.17.7, basedpyright 1.40.2 (strict), import-linter 2.17, pytest 9.2.0
  (strict), mutmut 3.10.0 (mutation proof, not a preflight stage). jscpd runs through npx.

## Repo map

```
src/py_metz/domain/          counting engine, parameter weights, waiver grammar, directive rules
src/py_metz/application/     use cases and the SourceReader and Formatter ports
src/py_metz/infrastructure/  file system, ruff format and pyproject adapters
src/py_metz/presentation/    the CLI
src/py_metz/composition_root.py   builds adapters and commands; run()
tests/                       mirrors src and tools; tests/support holds fakes, corpus helpers, contracts
tools/                       preflight, process helper, toolchain and test-count checks
docs/standards/              python.md, testing.md, tooling.md (binding)
```

## Commands

```bash
tools/preflight                       # every gate; the last line is "preflight: all stages passed"
tools/preflight --stage <name>        # one stage: toolchain, format, lint, metz, types, architecture, duplicates, tests
uv run pytest tests/<path> -v         # one test file
uv run mutmut run                     # mutation proof; `uv run mutmut results` lists survivors
uv run python -m tools.prove_gates --all   # gate plants (--plant <file>, --if-needed)
```

Capture a run whose exit status matters with `cmd > .preflight/<name>.txt 2>&1; echo "exit=$?"`,
never through a pipe.

## Definition of done

1. `tools/preflight` exits 0, and you show the tail of its output.
2. Every changed line in `src/`, `tools/` and the architecture checker is proven by mutmut.
3. Every new behaviour was written test-first: you saw the test fail before the code existed.
4. Docs and `CHANGELOG.md` are updated.
5. You list every waiver and every NO from the self-review in your report.

## Non-negotiables

- Rule zero: no waiver in py-metz's own code without a maintainer's approval for that one site. Never
  raise a limit, weaken a config, add an ignore or lower a floor to get a run green.
- The four principles plus the Law of Demeter and interface-first: SOLID, DRY (extract at the third
  copy), Clean Architecture (`domain` to `application` to `infrastructure` and `presentation`, one
  composition root), the port first and then the use case and then the adapter.
- The Metz limits apply to this code and its tests: production file 100 counted lines, function 5,
  parameters 4; test files file 150, function 10, parameters 4.
- No `Any`, no `cast`, no ignore comments of any kind (`# noqa`, `# type: ignore`, `# pyright:`).
- Plain ASCII, no ticket numbers, comments state only current local facts.

## Tests

Fakes over mocks (no `unittest.mock`, no `monkeypatch`, no `mocker`). Exact assertions on whole
values; literal expectations with provenance, never computed with `src`; contract suites for each
port. Details: `docs/standards/testing.md`.

## Never

- Push, or create a remote.
- Raise a limit or weaken a config.
- Restore files with `git checkout`, `git stash` or `git reset`.
- Stage with `git add .` or `git add -A`; stage named paths.

## Self-review questions

1. Does every new line have a test that failed first?
2. Does any function exceed 5 counted lines, any file 100, any signature 4 parameters?
3. Does a name above `infrastructure` carry a vendor word?
4. Is any knowledge written twice?
5. Does a call chain reach through a collaborator (Law of Demeter)?
6. Does any comment describe history instead of a current local fact?
