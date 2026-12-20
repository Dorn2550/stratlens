"""Stream a single authorized series. Print only coverage counts."""
from argparse import ArgumentParser
from collections import Counter

from backend.app.etl.grid_adapter import casts, records


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("feed")
    parser.add_argument("--supplement")
    args = parser.parse_args()
    supplement = records(args.supplement) if args.supplement else ()
    counts = Counter(casts=0, timed=0, complete_origins=0)
    for cast in casts(records(args.feed), supplement):
        counts["casts"] += 1
        counts["timed"] += cast["t_round_ms"] is not None
        counts["complete_origins"] += None not in cast["cast_origin"]
    print(dict(counts))


if __name__ == "__main__":
    main()
