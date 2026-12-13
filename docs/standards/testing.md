# Testing standard

- Interface-first order: the port, then a test against it with a fake, then the use case, then the
  real adapter.
- Fakes live in `tests/support/fakes.py`; contract suites in `tests/support/contracts/` run against
  the fake and the real adapter alike.
- Golden corpus: fixtures are `*.pyfixture` files, formatted as `ruff format` leaves them,
  never collected or linted; expected values are literals with their provenance.
- Test limits: file 150 counted lines, function 10, parameters 4.
- No mocks and no monkeypatch: no `unittest.mock`, no `mocker`, no `monkeypatch`. ruff bans
  `unittest.mock`.
- File-system adapters are tested against `tmp_path`.
- Child processes in tests start through `tools.process.run_tool`.
- Test-count floor: `tools/test-floor.json` holds the lowest passing count. `tools/check_test_count`
  fails a run below it or with failures, and `--raise-floor` lifts it. Every skipped test is listed in
  `tools/test-skips.json` with a reason of at least 20 letters or digits.
- Boundary tests: mutmut does not mutate module-level statements, so these module-level constants are
  pinned by tests: the limits 5/6, 100/101, 10/11 and 150/151, a waiver reason of 19 and 20 letters or
  digits, each closer, each alternative of the forbidden-directive pattern, and each finding message,
  written in full in at least one test.
- Every directory holding `.py` files under `tests/` and `tools/` has an `__init__.py`.
