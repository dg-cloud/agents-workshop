# Agent workshop

Python examples, one folder each, run in order with [uv](https://docs.astral.sh/uv/).

```
examples/
  01_hello/          first example
  02_shared/         imports the shared package
  03_local_file/     reads a file next to main.py
  _template/         copy this to add an example (skipped by the runner)
src/agent_workshop/  shared code
```

Folders under `examples/` that contain `main.py` are examples. Names starting with `_` or `.` are ignored. `workshop run --all` runs the rest in folder-name order and stops at the first failure.

## Setup

```bash
uv sync
```

## Run

```bash
uv run workshop list
uv run workshop run 01
uv run workshop run 02_shared
uv run workshop run --all
```

A single file also runs on its own:

```bash
uv run python examples/01_hello/main.py
```

## Add an example

```bash
cp -r examples/_template examples/04_my_example
```

Put the code in `main.py`. Shared helpers go in `src/agent_workshop/` and are imported as `agent_workshop`.
