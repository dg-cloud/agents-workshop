"""Load an earlier example's module so a chapter can start from that chapter's agent and add one thing.

    agent = previous("11").agent.clone(tools=[...])

Example folders start with a number, so they cannot be imported by name; this loads them by path.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def previous(number: str) -> ModuleType:
    folder = next(p for p in sorted(EXAMPLES.iterdir()) if p.name.startswith(f"{number}_"))
    spec = importlib.util.spec_from_file_location(f"chapter_{folder.name}", folder / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # each main.py guards its run behind __name__ == "__main__"
    return module
