"""Discover example folders and run them one at a time."""

from __future__ import annotations

import argparse
import ast
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Example:
    name: str
    path: Path
    summary: str


def project_root() -> Path:
    """Find the workshop root from this file or the current directory."""
    starts = [Path(__file__).resolve(), Path.cwd().resolve()]
    seen: set[Path] = set()
    for start in starts:
        for candidate in (start, *start.parents):
            if candidate in seen:
                continue
            seen.add(candidate)
            if (candidate / "pyproject.toml").is_file() and (candidate / "examples").is_dir():
                return candidate
    raise SystemExit(
        "Could not find the workshop root (pyproject.toml and examples/). "
        "Run this from the project directory."
    )


def discover(root: Path | None = None) -> list[Example]:
    examples_dir = (root or project_root()) / "examples"
    if not examples_dir.is_dir():
        return []

    found: list[Example] = []
    for folder in sorted(path for path in examples_dir.iterdir() if path.is_dir()):
        if folder.name.startswith((".", "_")):
            continue
        main = folder / "main.py"
        if not main.is_file():
            continue
        found.append(Example(folder.name, folder, _summary(main)))
    return found


def _summary(main: Path) -> str:
    try:
        doc = ast.get_docstring(ast.parse(main.read_text(encoding="utf-8")))
    except (OSError, SyntaxError):
        return ""
    if not doc:
        return ""
    return doc.strip().splitlines()[0]


def select(examples: list[Example], query: str) -> Example:
    matches = [example for example in examples if _matches(example.name, query)]
    if len(matches) == 1:
        return matches[0]
    names = ", ".join(example.name for example in examples) or "(none)"
    if not matches:
        raise SystemExit(f"No example matches {query!r}. Available: {names}")
    found = ", ".join(example.name for example in matches)
    raise SystemExit(f"{query!r} matches more than one example: {found}")


def _matches(name: str, query: str) -> bool:
    if name == query:
        return True
    prefix = name.split("_", 1)[0]
    return bool(query.isdigit() and prefix.isdigit() and int(query) == int(prefix))


def run_example(example: Example) -> int:
    print(f"=== {example.name} ===", flush=True)
    if example.summary:
        print(example.summary, flush=True)
    completed = subprocess.run(
        [sys.executable, str(example.path / "main.py")],
        cwd=example.path,
        check=False,
    )
    print(flush=True)
    return completed.returncode


def _list(examples: list[Example]) -> None:
    if not examples:
        print("No examples found in examples/.")
        return
    width = max(len(example.name) for example in examples)
    for example in examples:
        if example.summary:
            print(f"{example.name:<{width}}  {example.summary}")
        else:
            print(example.name)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="workshop",
        description="Run workshop examples one folder at a time.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List examples in run order")

    run_parser = sub.add_parser("run", help="Run one example, or every example in order")
    run_parser.add_argument(
        "example",
        nargs="?",
        help="Folder name or number, for example 01 or 01_hello",
    )
    run_parser.add_argument(
        "--all",
        action="store_true",
        help="Run every example in folder-name order",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    examples = discover()

    if args.command == "list":
        _list(examples)
        return

    if args.all and args.example:
        parser.error("pass an example or --all, not both")
    if args.all:
        if not examples:
            raise SystemExit("No examples found in examples/.")
        for example in examples:
            code = run_example(example)
            if code != 0:
                raise SystemExit(code)
        return
    if not args.example:
        parser.error("give an example name or number, or pass --all")

    code = run_example(select(examples, args.example))
    if code != 0:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
