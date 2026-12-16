# AGENTS.md

Guidance for AI coding agents (and humans) working in this repository. This file
follows the [agents.md](https://agents.md) convention. `CLAUDE.md` is a symlink
to this file, so Claude-compatible tooling reads the same guidance.

## What this project is

python-aquagem-modbus is an asynchronous Python client for Aquagem inverter
pool pumps over Modbus. It decodes Aquagem's proprietary register blocks
(inverter) into typed values, and can write the control registers. It is pure
Python built on [`modbus-connection`][modbus-connection], which owns the 
transport and the field decoding; this library declares the register layout 
and detects the device.

The consumer owns the connection: it hands the library a `ModbusUnit`
(`connection.for_unit(id)`), and one `Aquagem` instance maps to one unit.

## Project layout

| Path                  | Purpose                                            |
|-----------------------|----------------------------------------------------|
| `src/aquagem_modbus/` | The package                                        |
| `  aquagem.py`        | The `Aquagem` client: probe, update, detection     |
| `  const.py`          | Default unit ID, capacity limits, enums            |
| `  exceptions.py`     | `AquagemError` and its subclasses                  |
| `  status.py`         | Status and fault flags component (2001..2002)     |
| `  readings.py`       | Telemetry readings component (2003..2004)        |
| `  diagnostics.py`    | Optional Modbus V1.5 diagnostics (2007..2009)      |
| `  settings.py`       | Writable command register (3001)                   |
| `tests/`              | pytest suite; each test has a one-line docstring   |

## Commands

This is a [uv][uv] project.

During iteration, running a single tool directly is fine and faster:
`uv run pytest -k ...`, `uv run ruff check .`, `uv run ty check src`.
The fuzz tests run more examples under `HYPOTHESIS_PROFILE=ci`.

## Conventions

- The library never leaks a raw exception: reads and writes surface as
  `AquagemConnectionError` (transport) or `AquagemError` (bad value or
  undecodable data). Keep that contract when adding code.
- A point the device does not implement decodes to `None`. Do not turn a genuine
  reading into `None`, and do not let a read failure masquerade as one.
- Coverage is enforced at 100% on the package. New code needs tests.
- Every test carries a one-line docstring describing what it verifies.
- Comments explain the why, not the what. Clarity over cleverness, clear names,
  and blank lines between logical steps.

## Writing and voice

English for all public artifacts (commits, PRs, issues). Held to a high bar:
clear, honest, no filler. Avoid:

- AI cheerleading and marketing speak (leverage, synergize, delight).
- Em-dashes and en-dashes anywhere. Use a period, colon, comma, or parentheses;
  hyphen only for compound words. Restructure a sentence rather than reach for one.
- "e.g.", "i.e.", "etc."; write "like", "for example", "such as".
- CAPS for emphasis (use italics); "click" as a verb (use "select").
- "HA"/"HASS"; write "Home Assistant" in full, and never frame it as fragile.
- "master/slave"; use "client/server", "leader/follower", "main/replica".

See [AI_POLICY.md](AI_POLICY.md) for the contribution policy around AI tooling.

## Gotchas

- Word order differs by block. The SunSpec inverter and meter blocks are
  big-endian. Sentinels are per type (`0x8000` int16,
  `0xFFFF` uint16, `0xFFFFFFFF` uint32, IEEE-754 NaN, +/-FLT_MAX "no limit").
- Writable control fields carry validators, and a successful write caches the
  value the device would report back (`decode(encode(value))`), not the raw input.
- `test_sunspec_conformance.py` checks the register map against the vendored
  SunSpec model definitions. If you move an address or scale reference, it will
  tell you whether it still matches the spec.

## Where to read next

- `README.md`: install, usage, and the development setup.
- `tests/test_aquagem.py`: how the register map is exercised against the
  in-memory mock, including the optional V1.5 block and error translation.

[modbus-connection]: https://github.com/home-assistant-libs/modbus-connection
[uv]: https://docs.astral.sh/uv/
