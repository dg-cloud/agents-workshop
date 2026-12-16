"""Turn a plain Python function into a tool the model can call."""

from __future__ import annotations

import inspect
import typing
from dataclasses import dataclass
from typing import Any, Callable

_JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: Callable[..., Any]

    def spec(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.input_schema}

    def call(self, args: dict) -> Any:
        return self.fn(**args)


def tool(fn: Callable[..., Any]) -> Tool:
    """The function name, docstring and type hints become the tool the model sees."""
    hints = typing.get_type_hints(fn)
    params = inspect.signature(fn).parameters
    properties = {name: {"type": _JSON_TYPES.get(hints.get(name, str), "string")} for name in params}
    required = [name for name, p in params.items() if p.default is inspect.Parameter.empty]
    schema = {"type": "object", "properties": properties, "required": required}
    return Tool(fn.__name__, inspect.getdoc(fn) or "", schema, fn)
