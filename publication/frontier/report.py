"""Aggregate without treating timing repeats as independent clinical observations."""

import json, statistics
from pathlib import Path

ROOT = Path(__file__).parent


def summarize():
    cells = json.loads((ROOT / "benchmarks.json").read_text())["cells"]
    out = []
    for n in [768, 1536, 3072, "alternatives", "discordant"]:
        group = [c for c in cells if c["id"] == n or c["targets"] == n]
        row = dict(label=n, inputs=len(group), events=[x["events"] for x in group])
        for mode in ["stream", "final", "snapshots"]:
            k = list(group[0][mode]["ms"])
            med = {
                name: statistics.median(c[mode]["ms"][name] for c in group)
                for name in k
            }
            ratios = [
                c[mode]["ms"]["FrontierGraph"]
                / min(v for key, v in c[mode]["ms"].items() if key != "FrontierGraph")
                for c in group
            ]
            row[mode] = dict(ms=med, ratio_to_best_other=ratios)
        row["median_heap_kib"] = {
            k: statistics.median(c["peak_bytes"][k] for c in group) / 1024
            for k in group[0]["peak_bytes"]
        }
        out.append(row)
    return out


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=1))
