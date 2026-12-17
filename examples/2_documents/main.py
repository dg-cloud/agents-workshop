"""What if it wrote the document with you? The agent builds a report beside the chat, then edits it on request.

The building blocks, one file each:
    document.py        the document the agent works on, and one tool per editing verb (write, replace, move)
    agent.py           1.5's agent cloned as "Studio", with those tools and a few lines on how to edit
    backend/server.py  runs the agent with the conversation so far and records each step as an event
    web/index.html     a word-processor page with the chat on the side; it polls the server for changes

In a terminal this serves the page at http://localhost:8765. Without one (as in `workshop run --all`),
it builds the report, asks for an edit, and prints the steps and the final Markdown.
"""

import os
import sys

from agent import agent  # noqa: F401  (workshop explain reads `agent` from this module)

FIRST = "Build my November spending report"
EDIT = "Move the section about unusual charges to the top and cut the summary to two sentences"


if __name__ == "__main__":
    # Imported here so that loading this file from another example defines the agent and nothing else.
    import document
    from backend import server

    # WORKSHOP_SERVE serves the page even without a terminal, for running it on a remote box.
    if sys.stdin.isatty() or os.environ.get("WORKSHOP_SERVE"):
        server.serve(agent)
    else:
        server.run_once(agent, FIRST)
        server.run_once(agent, EDIT)
        server.print_events()
        print("\n" + document.as_markdown())
