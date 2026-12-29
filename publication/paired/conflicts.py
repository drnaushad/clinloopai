"""Enumerate decision tradeoffs by layout and exact receipts supplied."""

import json, sys, csv
from publication.mixed.recount import paths, targets


def contrasts(raw):
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "history",
            "layout",
            "fifo_responses",
            "graph_responses",
            "fifo_targets",
            "graph_targets",
            "fifo_paths",
            "graph_paths",
        ]
    )
    for line in raw:
        row = json.loads(line)
        a, b = (row["results"][key] for key in ("fifo2", "graph2"))
        p, q = paths(a["paths"]), paths(b["paths"])
        if p == q:
            continue
        counts = [sum(bool(r["response"]) for r in arm["requests"]) for arm in (a, b)]
        out.writerow(
            [
                row["id"][0],
                row["id"][2],
                *counts,
                "".join(sorted(targets(p))),
                "".join(sorted(targets(q))),
                len(p),
                len(q),
            ]
        )


if __name__ == "__main__":
    with open(sys.argv[1]) as stream:
        contrasts(stream)
