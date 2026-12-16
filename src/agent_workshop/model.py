"""One model configuration for every example, so behaviour changes come from the code around it."""

from __future__ import annotations

import os

import anthropic

MODEL = os.environ.get("WORKSHOP_MODEL", "claude-opus-5-5")
# Low effort keeps each demo step to a few seconds on stage; raise it to compare answers.
EFFORT = os.environ.get("WORKSHOP_EFFORT", "low")

_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def ask(messages: list, tools: list | None = None, system: str | None = None):
    """Send the conversation so far and return the model's next message."""
    kwargs: dict = {
        "model": MODEL,
        "max_tokens": 16000,
        "messages": messages,
        "output_config": {"effort": EFFORT},
        # If a safety classifier declines, the API retries on another model inside the same call.
        "betas": ["server-side-fallback-2026-07-01"],
        "fallbacks": "default",
    }
    if tools:
        kwargs["tools"] = tools
    if system:
        kwargs["system"] = system
    return client().beta.messages.create(**kwargs)
