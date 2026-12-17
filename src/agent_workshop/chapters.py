"""Find examples by their short id and load one example's code from another.

Every example folder starts with a number, and the numbers along the path make its id:

    examples/1_ask/2_one_tool_call   -> 1.2
    examples/2_documents             -> 2
    homework/1_fraud_alert           -> h1

An example builds on an earlier one by loading it and cloning its agent:

    agent = load("1.6").agent.clone(tools=[...])

Folder names start with a digit, so Python cannot import them by name; `load` imports the file by path.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]
NUMBERED = re.compile(r"^(\d+)_")


@dataclass(frozen=True)
class Example:
    id: str
    path: Path

    @property
    def main(self) -> Path:
        return self.path / "main.py"

    @property
    def summary(self) -> str:
        """The first line of main.py's docstring, which is the example's what-if question."""
        import ast

        doc = ast.get_docstring(ast.parse(self.main.read_text(encoding="utf-8"))) or ""
        return doc.strip().splitlines()[0] if doc.strip() else ""


def _numbered(folder: Path) -> list[Path]:
    children = [p for p in folder.iterdir() if p.is_dir() and NUMBERED.match(p.name)]
    return sorted(children, key=lambda p: int(NUMBERED.match(p.name).group(1)))


def _walk(folder: Path, prefix: str) -> list[Example]:
    found = []
    for child in _numbered(folder):
        number = NUMBERED.match(child.name).group(1)
        child_id = f"{prefix}{number}" if prefix in ("", "h") else f"{prefix}.{number}"
        if (child / "main.py").is_file():
            found.append(Example(child_id, child))
        found.extend(_walk(child, child_id))
    return found


def discover(root: Path = ROOT) -> list[Example]:
    """Every example in run order: the deck's stops first, then the homework."""
    found = []
    if (root / "examples").is_dir():
        found += _walk(root / "examples", "")
    if (root / "homework").is_dir():
        found += _walk(root / "homework", "h")
    return found


def find(example_id: str, root: Path = ROOT) -> Example:
    for example in discover(root):
        if example.id == example_id:
            return example
    known = ", ".join(e.id for e in discover(root))
    raise SystemExit(f"No example {example_id!r}. Known: {known}")


# Every id passed to load(), in order. `workshop explain` reads the first one to learn which example
# another example builds on, so no example has to declare it twice.
loaded: list[str] = []


def load(example_id: str, file: str = "main.py") -> ModuleType:
    """Import one file from an example folder. Each main.py keeps its run behind __name__ == "__main__",
    so loading it only defines the agent and its tools."""
    loaded.append(example_id)
    folder = find(example_id).path
    path = folder / file
    name = f"example_{example_id.replace('.', '_')}_{path.stem}"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    # The example's own folder goes on the path so its files can import each other (agent.py, backend/).
    sys.path.insert(0, str(folder))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(folder))
    return module
