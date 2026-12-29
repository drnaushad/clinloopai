"""Separate swaps of identities from changes in total evidence per history."""

from collections import Counter
from publication.mixed.recount import paths, targets
import json, sys


def compare(lines):
    counts = Counter()
    for line in lines:
        arms = json.loads(line)["results"]
        a, b, c = (paths(arms[key]["paths"]) for key in ("first", "prior", "candidate"))
        assert a <= b and a <= c
        for label, left, right in (("path", b, c), ("target", targets(b), targets(c))):
            counts[label + "_fewer"] += int(len(left) > len(right))
            counts[label + "_more"] += int(len(left) < len(right))
            counts[label + "_equal_swap"] += int(
                left != right and len(left) == len(right)
            )
            counts[label + "_only_fifo"] += len(left - right)
            counts[label + "_only_graph"] += len(right - left)
    return counts


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    with open(sys.argv[1]) as stream:
        print(json.dumps(compare(stream), sort_keys=True))
