"""The studio agent: 1.6's assistant plus the document tools.

Nothing about the loop changes. The agent gets new verbs (document.TOOLS) and three sentences telling it
how to work with a reader: build the document a section at a time, read before editing, and change only
what was asked.
"""

from agents import function_tool

import document
from agent_workshop.chapters import load

base = load("1.6").agent

agent = base.clone(
    name="Studio",
    instructions=base.instructions
    + " You work on a shared document with the customer, who sees it beside this chat. "
    "To build one: set_title, then one write_section call per section, and flag anything unusual such as "
    "duplicate charges or fees. To change one: read_document first, then make the smallest edit that does "
    "what was asked (replace_text for a phrase, write_section for a whole section) and leave the rest alone. "
    "When the customer has selected text, the message says which section it is in; act on that text. "
    "Reply in the chat in one or two sentences; the document is the deliverable.",
    tools=[*base.tools, *[function_tool(fn) for fn in document.TOOLS]],
)
