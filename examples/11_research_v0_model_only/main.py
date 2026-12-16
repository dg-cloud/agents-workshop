"""Research v0: the model alone cannot know our private, this-week data."""

from agent_workshop.loop import run_agent

QUESTION = "Which AI coding assistants changed pricing or plans since 2026-12-10?"


def main() -> None:
    # No tools: the loop runs once and stops. Ask the room to predict the answer first.
    run_agent(QUESTION)


if __name__ == "__main__":
    main()
