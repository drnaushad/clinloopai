"""Compute predeclared paired ratios. Show all controls and adverse cells."""

from pathlib import Path
import json
from statistics import median

root = Path(__file__).parent


def report():
    cells = [
        json.loads(line)
        for line in (root / "benchmarks.jsonl").read_text().splitlines()
    ]
    if [c["id"] for c in cells] != [
        "1010001",
        "1010002",
        "1010003",
        "dense6144",
        "diverse",
        "dense8192",
        "dense10240",
    ]:
        raise ValueError("incomplete")
    counts = json.loads((root / "checks.json").read_text())["totals"]
    result = dict(
        histories={
            k: sum(c[k] for c in counts.values())
            for k in ["histories", "targets", "full", "prefixes", "masks"]
        },
        benchmark_updates=sum(c["checks"]["prefixes"] for c in cells),
        clinical_use=False,
    )
    ok = True
    for label, group in [
        ("mixed", cells[:3]),
        ("dense", [c for c in cells if c["id"].startswith("dense")]),
        ("diverse", [cells[4]]),
    ]:
        outputs = result[label] = {}
        for metric in ("peak", "stream", "final", "first_ms", "ms", "peak_with_export"):

            def values(c):
                if metric == "peak":
                    return c["peak"]
                if metric in ("stream", "final"):
                    return c[metric]["ms"]
                return {k: v[metric] for k, v in c["proofs"].items()}

            points = list(map(values, group))
            ratios = {
                arm: [v["FactoredGraph"] / v[arm] for v in points]
                for arm in points[0]
                if arm != "FactoredGraph"
            }
            outputs[metric] = dict(
                medians={k: median(v[k] for v in points) for k in points[0]},
                ratios=ratios,
                paired={k: median(v) for k, v in ratios.items()},
            )
        if label != "diverse":
            ok &= (
                max(outputs["peak"]["ratios"]["PartitionTables"]) <= 1
                and outputs["stream"]["paired"]["PartitionTables"] < 1
                and outputs["ms"]["paired"]["WitnessGraph"] <= 1.2
            )
    result["primary_pass"] = ok
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=1))
