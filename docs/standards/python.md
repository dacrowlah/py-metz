# Python standard

Binding for every line in `src/`, `tests/` and `tools/`.

## Layers

`domain` then `application` then `infrastructure` and `presentation`, with `composition_root` on top.
Dependencies point inward; import-linter enforces the order.

- `domain` and `application` import only the standard-library allowlist set out by the architecture
  checker.
- Each `infrastructure` folder owns one I/O module: `filesystem` reads files, `ruff` spawns the
  formatter, `pyproject` reads configuration.
- `presentation` parses arguments and prints; it holds no rule logic.

## Naming

No vendor or implementation word above `infrastructure`. `Formatter` is a port; `RuffFormatter` is an
adapter. A name states the knowledge the module holds; no `utils.py` or `helpers.py`.

## Typing

- Frozen, slotted dataclasses for values: `@dataclass(frozen=True, slots=True)`.
- `X | None`, never `Optional[X]`.
- PEP 695 `type` aliases.
- Protocols for ports.
- No `Any`, no `cast`, no ignore comments; basedpyright runs in strict mode with ignore comments
  disabled.

## Law of Demeter

Call behaviour only on direct collaborators: no `a.b.c.method()`. The Law of Demeter: a method may
call methods on itself (`super()` counts as itself), on its parameters, on objects it creates and on
its direct collaborators, and never on an object it reached through another call. The architecture
test enforces this over `src`, `tests` and `tools`. Reading immutable data is allowed.

## Counted lines

A counted line is a physical line of `ruff format` output holding at least one countable token. A
token is countable when it is not COMMENT, NL, NEWLINE, INDENT, DEDENT, ENDMARKER or ENCODING, and is
not an OP token in the closer set `)` `]` `}` `;` `,`. The colon is not a closer, so a `):` line
counts. A multi-line string token counts each of its non-blank lines. Docstring lines and import
statements never count.

- The file count includes every counted line, `def` headers and decorators among them.
- The function count covers the body only, from the tokens after the header colon to the end of the
  function. A nested `def`'s header and decorators count toward the enclosing function. Compound
  statement headers count.

## Rules and their fixes

- `max-counted-lines`: split the module by knowledge, or extract a named helper.
- `max-params`: pass a frozen dataclass that names the group, or split the function.
- Waivers: `# metz: disable-next-line <rule> -- WAIVER: <reason>` with at least 20 letters or digits,
  and only with a maintainer's approval.

## Processes

Child processes start through `tools.process.run_tool`, which resolves the executable with
`shutil.which`, so ruff `S607` never fires. The ruff formatter adapter is the one module in `src/`
that spawns a process; it receives the absolute path of the ruff binary from the composition root.
ruff `S603` is ignored only in those two modules.
