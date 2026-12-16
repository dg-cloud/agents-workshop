# Template

Copy this folder to add an example. Names that start with `_` are skipped by the runner.

```bash
cp -r examples/_template examples/04_my_example
uv run workshop run 04
```

Give the folder a numeric prefix so `workshop run --all` plays the examples in order. The first line of the `main.py` docstring is the description in `workshop list`.
