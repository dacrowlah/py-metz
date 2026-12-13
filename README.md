# py-metz

Sandi Metz's rules for Python. py-metz is a linter that enforces counted-line limits, a parameter
limit and reasoned waivers on Python code. It is modelled on
[eslint-plugin-metz](https://github.com/dacrowlah/eslint-plugin-metz), the same rules for
TypeScript, and follows that plugin's semantics wherever Python leaves a choice open.

The limits are fixed and not configurable:

| Rule | Limit |
| --- | --- |
| Lines in a module | 100 |
| Lines in a function body | 5 |
| Parameters of a function | 4 |
| Lines in a test module (see Configuration) | 150 |
| Lines in a test function | 10 |
| Parameters of a test function | 4 |

py-metz needs CPython 3.13 on Linux or macOS; Windows is not supported. It measures `ruff format`
output, so ruff is its one runtime dependency.

## Install

```bash
pip install py-metz               # into the current environment
uv add --dev py-metz              # as a development dependency of a uv project
uv tool install py-metz           # as a standalone tool
```

py-metz runs `ruff format` in memory to put every file in one canonical layout before it counts
lines. It finds the `ruff` executable in this order: the scripts directory of its own interpreter,
the scripts directory of the user scheme (where `pip install --user` puts scripts), then the absolute
entries of `PATH` (empty and relative entries are skipped). If no ruff is found, or ruff fails to start, py-metz exits with
status 2.

## Usage

```bash
py-metz lint <path>...        # counted lines, parameters, waivers, formatting
py-metz directives <path>...  # forbidden suppression comments
py-metz --version
```

Each path is a Python file or a directory searched for `*.py` files. A `--` before the paths ends
option parsing, so a file named `-x.py` can be checked. A directory walk skips
directories whose names start with a dot, `__pycache__` and `node_modules`; pass the files you want
checked when a virtual environment such as `venv/` sits in the tree. Both commands print one line
per finding and then a summary:

```
src/app.py:12:1 max-counted-lines build has 7 counted lines (max 5). Extract smaller, well-named functions.
1 problem(s)
```

The line is `{path}:{line}:{column} {rule} {message}` with a 1-based line and column. The summary is
`{n} problem(s)` for `lint` and `{n} forbidden directive(s)` for `directives`. A clean run prints
nothing. Names in the output escape control and bidirectional characters, so a hostile file name
cannot forge a line.

Run `ruff format` before `py-metz lint`: a file whose text differs from `ruff format` output is
reported as `unformatted` and is not counted.

### Exit codes

| Code | Meaning |
| --- | --- |
| 0 | no findings |
| 1 | at least one finding |
| 2 | usage error, missing path (a path outside the current directory counts as missing), a named file that is not `.py`, no Python files found, bad configuration (`lint` only), an unreadable directory, or ruff unavailable |

## Rules

### max-counted-lines

A counted line is a physical line of `ruff format` output that holds at least one countable token.

- A token is countable unless it is a comment, a newline, an indent, a dedent or the end marker, or
  one of the closers `)` `]` `}` `;` `,`. A line holding only a closer does not count. The colon is
  not a closer, so a `):` line counts.
- A multi-line string counts each of its non-blank lines. A line is blank when it holds only
  whitespace as JavaScript's `String.prototype.trim` defines it (space, tab, the line terminators,
  no-break spaces, the Unicode space separators and U+FEFF); a line of other control characters
  counts.
- Docstring lines and import statements never count.
- The module count includes every counted line, so `def` headers, decorators, class headers and
  compound-statement headers count toward the 100.
- A function's count covers its body only, from the tokens after the colon of its header to its
  end. Its own header and decorators are outside the body; a nested `def`'s header and decorators
  are inside it and count. Compound-statement headers (`if`, `for`, `while`, `with`, `try`, `except`,
  `else`, `match`, `case`, `class`) count.
- A lambda is measured as a function named `(lambda)`, over its body expression.

A function finding sits on the `def` line (the `async` keyword for `async def`), whatever its
decorators. A lambda finding sits at the `lambda` keyword. A module finding sits on the first code
line, column 1. Columns are character columns, 1-based.

### max-params

Every parameter counts one, with these exceptions and additions:

- The first positional parameter is free when it is named `self` or `cls`, the `def` sits directly
  in a class body and the function is not a `staticmethod`. A decorator counts as `staticmethod` when
  its last name is `staticmethod` (`builtins.staticmethod` too) or a name the module binds to it
  (`sm = staticmethod`, `from builtins import staticmethod as sm`).
- Positional-only and keyword-only parameters count.
- A parameter annotated with a type whose name ends in `Props`, `Options`, `Opts`, `Params` or
  `Args` counts one per field of that type, when the type is declared at module level in the same
  file as a dataclass, `TypedDict` or `NamedTuple` with no other base class and a body of annotated
  fields, a docstring, `pass` and methods. Any other bag-suffixed name, including a qualified one
  such as `mod.RenderOptions`, an imported one, one with another base class (a `TypedDict` that
  inherits from another) or one declared with class keywords, cannot be counted: py-metz reports it
  as uncountable, and the parameter weighs 1. A subscripted bag (`RenderOptions[int]`) weighs as its
  base name.
- A bag weighs its field count, with a minimum of 1. `ClassVar` fields and `KW_ONLY` are not fields.
- A type parameter weighs as its bound (a PEP 695 bound or a module-level `TypeVar(..., bound=...)`),
  and 1 when it has none. A constrained parameter weighs its widest constraint.
- An unannotated `*args` or `**kwargs` counts 1. `*args: *tuple[A, B, C]` and
  `*args: Unpack[tuple[A, B, C]]` count one per element, with `Annotated[...]` wrappers and a trailing
  comma in the slice unwrapped; `*args: *tuple[X, ...]` counts 1. `**kwargs: Unpack[T]` counts one per
  field of `T` when `T` is a `TypedDict` declared in the same file, and is uncountable otherwise. A
  quoted annotation (`**kwargs: "Unpack[T]"`) weighs like the unquoted one.
- A type parameter's bound is read from a PEP 695 bound or from `TypeVar` called as `TypeVar`,
  `typing.TypeVar` or `typing_extensions.TypeVar`.
- Every lambda is checked under the name `(lambda)`.

### Other findings

| Rule | Reported when |
| --- | --- |
| `unused-waiver` | a waiver covers no finding |
| `unformatted` | the file is not `ruff format` output |
| `parse-error` | the file is not valid Python 3.13, or is nested too deeply to measure |
| `unreadable` | the file cannot be read or is not UTF-8 |

A byte-order mark and CRLF line endings do not change a file's findings. Compiler warnings such as
an invalid escape sequence are not printed and never make a file a `parse-error`, whatever the
`PYTHONWARNINGS` setting.

## Waivers

A finding is waived by one comment on the line above the code it covers:

```python
# metz: disable-next-line max-params -- WAIVER: callback signature is fixed by the vendor SDK
def on_event(a: int, b: int, c: int, d: int, e: int) -> None: ...
```

- Waivable rules are `max-counted-lines` and `max-params`. One waiver may name several rules,
  separated by commas.
- The reason after `WAIVER:` needs at least 20 letters or digits.
- The `--` needs whitespace before it and whitespace or the end of the comment after it, with
  whitespace in the same JavaScript sense as for blank string lines.
  `max-params--WAIVER:` or a `---` separator is a malformed waiver.
- A waiver for a function goes directly above its `def` line, after any decorators. A waiver above
  the decorators covers nothing.
- A waiver that covers nothing is reported as `unused-waiver`.
- A waiver above the first code line of a module waives the module limit for the whole module.
  Review it as a whole-file waiver.

## The directive checker

`py-metz directives` fails on every suppression comment other than the waiver above, whatever the
spacing and letter case:

- `# noqa` in any spelling (`# noqa: F401`, `#noqa_x`), `# type: ignore` (bare or coded), `# nosec`,
  and the coverage pragmas `# pragma no cover` and `# pragma no branch` with or without the colon,
  each starting at a `#` anywhere in the comment (`# why # noqa`);
- `pyre-ignore` and `pyre-fixme` anywhere in a comment;
- the word `pyright:`, `basedpyright:`, `ruff:`, `pylint:`, `fmt:`, `yapf:`, `mypy:`, `flake8:`,
  `isort:`, `pragma:`, `jscpd:`, `ty:`, `pyrefly:` or `pytype:` anywhere in a comment, also after
  other text (`# keep pylint: disable=x`). Prose such as `# run ruff: it checks style` is rejected
  too: reword it;
- a `jscpd:ignore` marker in a comment or inside a string literal, because jscpd honours it in both.

A malformed waiver is reported too. A byte-order mark between the parts of a form does not hide it.
Findings of other tools have no waiver: fix the code. The `directives` summary counts `unreadable`
and `parse-error` findings with the forbidden directives.

## Configuration

py-metz reads `[tool.py-metz]` from `pyproject.toml` in the directory it runs in:

```toml
[tool.py-metz]
test-files = ["tests/**/test_*.py"]
```

`test-files` is a list of glob patterns. A module that matches one gets the test limits (150, 10, 4)
instead of the production limits. The default is `["**/test_*.py"]`. It is the only option; an
unknown key is a configuration error and exits with status 2. ruff formats each file with the
`[tool.ruff]` configuration found from the file's directory.

## pre-commit

A Git hook that checks what is staged, not the working tree:

```sh
#!/bin/sh
set -euf
unset GIT_LITERAL_PATHSPECS
root=$(git rev-parse --show-toplevel)
work=$(cd "$(mktemp -d)" && pwd)
names="$work/names"
snapshot="$work/snapshot"
mkdir "$snapshot"
trap 'rm -rf "$work"' EXIT
git diff --cached --name-only --diff-filter=ACMRT -z -- ':(glob)**/*.py' > "$names"
[ -s "$names" ] || exit 0
git checkout-index --all --prefix="$snapshot/"
cd "$snapshot"
xargs -0 py-metz lint -- < "$names" || exit 1
xargs -0 py-metz directives -- < "$names" || exit 1
# with uv: xargs -0 uv run --project "$root" py-metz lint -- < "$names" || exit 1
```

The shell hook expects `py-metz` on `PATH`. In a uv project, run the tools through `uv run --project "$root"`, as the commented line shows: the snapshot directory is not a project, and `$root` names the real one. The framework snippet below also expects `py-metz` on `PATH`; use `entry: uv run py-metz lint` in a uv project.

With the [pre-commit](https://pre-commit.com) framework:

```yaml
repos:
  - repo: local
    hooks:
      - id: py-metz-lint
        name: py-metz lint
        entry: py-metz lint
        language: system
        files: \.py$
      - id: py-metz-directives
        name: py-metz directives
        entry: py-metz directives
        language: system
        files: \.py$
```

## Versioning

py-metz follows semantic versioning. A major release is anything that can make a passing lint fail,
a new rejected directive form, or a raised Python or ruff floor. A minor release reports less or
adds an option that keeps today's behaviour. A patch release fixes a false positive or a crash, or
changes documentation. A new minor version of ruff is a py-metz release of its own, with the
formatting corpus re-verified.

## Licence

MIT. See [LICENSE](https://github.com/dacrowlah/py-metz/blob/main/LICENSE).
