"""Import a helper from the shared workshop package."""

from agent_workshop.shared import greet


def main() -> None:
    print(greet("workshop"))


if __name__ == "__main__":
    main()
