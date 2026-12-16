"""Read a data file that sits next to this example."""

from pathlib import Path


def main() -> None:
    data = Path(__file__).resolve().parent / "data.txt"
    print(data.read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    main()
