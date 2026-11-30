import sys
from pathlib import Path


def main(paths: list[str]) -> None:
    for name in paths:
        rows = Path(name).read_text().splitlines()[1:]
        levels = [float(row.split(",")[1]) for row in rows]
        print(name, "max", max(levels), "min", min(levels))


if __name__ == "__main__":
    main(sys.argv[1:])
