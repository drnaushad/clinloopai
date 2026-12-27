"""Summarize fixed paired medians without dropping adverse observations."""

import json
from pathlib import Path
from statistics import median
from .bench import arms

root = Path(__file__).parent
names = [k.__name__ for k in arms]


def report(suffix):
    data = [
        json.loads(line)
        for line in (root / f"benchmarks{suffix}.jsonl").read_text().splitlines()
    ]
    expected = [
        str(b + n) for b in (600000, 700000, 800000) for n in (1024, 4096, 6144)
    ] + ["alternatives", "discordant"]
    if suffix:
        expected = ["900001", "900002", "900003", "alternatives", "discordant"]
    if [r["id"] for r in data] != expected:
        raise ValueError("incomplete benchmark")
    totals = json.loads((root / f"verification{suffix}.json").read_text())["totals"]
    faults = json.loads((root / f"mutations{suffix}.json").read_text())
    if len(faults) != 12 or not all(f["detected"] for f in faults.values()):
        raise ValueError("mutation")
    out = dict(
        histories={
            key: sum(x[key] for x in totals.values())
            for key in ("histories", "targets", "prefixes", "full", "masks")
        },
        mutants=len(faults),
        benchmark_prefixes=sum(d["checks"]["prefixes"] for d in data),
        cells={},
        clinical_use=False,
    )
    sizes = (7168,) if suffix else (1024, 4096, 6144)
    for n in (*sizes, "alternatives", "discordant"):
        cells = [d for d in data if n in (d["targets"], d["id"])]
        group = out["cells"][n] = {}
        for metric in ("peak", "stream", "final", "export_ms", "export_peak"):

            def values(d):
                if metric == "peak":
                    return d["peak"]
                if metric in ("stream", "final"):
                    return d[metric]["ms"]
                return {
                    k: r["ms" if metric == "export_ms" else "peak_with_export"]
                    for k, r in d["proofs"].items()
                }

            obs = list(map(values, cells))
            control = next(k for k in names if k in obs[0])
            ratios = [x[names[-1]] / x[control] for x in obs]
            group[metric] = dict(
                medians={k: median(r[k] for r in obs) for k in obs[0]},
                control=control,
                ratios=ratios,
                median_ratio=median(ratios),
            )
    primary = out["cells"][sizes[-1]]
    out["primary_pass"] = (
        primary["peak"]["median_ratio"] <= 1 and primary["stream"]["median_ratio"] < 1
    )
    return out


if __name__ == "__main__":
    print(json.dumps(dict(initial=report(""), adaptive=report("2")), indent=1))
