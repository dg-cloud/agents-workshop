"""One model setting for every example: Azure OpenAI when its variables are set, otherwise OpenAI.

Azure:  AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT, optional AZURE_OPENAI_API_VERSION
OpenAI: OPENAI_API_KEY, optional WORKSHOP_MODEL
"""

from __future__ import annotations

import os

from agents import OpenAIChatCompletionsModel, set_tracing_disabled
from openai import AsyncAzureOpenAI, AsyncOpenAI, AzureOpenAI, OpenAI

# The SDK uploads traces to platform.openai.com by default; Azure-only keys cannot reach it.
set_tracing_disabled(True)

AZURE = bool(os.environ.get("AZURE_OPENAI_ENDPOINT"))
MODEL = os.environ.get("AZURE_OPENAI_DEPLOYMENT") if AZURE else os.environ.get("WORKSHOP_MODEL", "gpt-4.1")


def _azure_args() -> dict:
    return {
        "azure_endpoint": os.environ["AZURE_OPENAI_ENDPOINT"],
        "api_key": os.environ["AZURE_OPENAI_API_KEY"],
        "api_version": os.environ.get("AZURE_OPENAI_API_VERSION", "2025-04-01-preview"),
    }


def client() -> OpenAI:
    """A plain synchronous client, for the from-scratch example."""
    return AzureOpenAI(**_azure_args()) if AZURE else OpenAI()


def model() -> OpenAIChatCompletionsModel:
    """The model every Agent uses. Chat Completions works on every Azure OpenAI deployment."""
    async_client = AsyncAzureOpenAI(**_azure_args()) if AZURE else AsyncOpenAI()
    return OpenAIChatCompletionsModel(model=MODEL, openai_client=async_client)
