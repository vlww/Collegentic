"""Researches a list of colleges ahead of time and saves them into
data/colleges.json, so students adding popular schools get instant results.

    python scripts/prewarm.py "MIT" "Stanford University" ...
    python scripts/prewarm.py --file colleges.txt   # one name per line
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import research  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--file")
    parser.add_argument("--refresh", action="store_true", help="re-research colleges already saved")
    args = parser.parse_args()
    names = list(args.names)
    if args.file:
        names += [n.strip() for n in Path(args.file).read_text().splitlines() if n.strip()]
    for name in names:
        try:
            result = research.research_college(name, use_cache=not args.refresh)
            print(f"ok   {name}: {len(result['requirements'])} requirements, {len(result['sources'])} sources")
            research.save_dataset()
        except Exception as exc:  # keep going through the list
            print(f"FAIL {name}: {exc}")


if __name__ == "__main__":
    main()
