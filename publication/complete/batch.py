"""Eight deterministic, contiguous shards per cohort. Merge in input order."""

from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from collections import Counter, defaultdict
from pathlib import Path
import json, sys, tempfile, shutil
from .run import cases, run


def part(job):
    stream, start, end, path = job
    with path.open("x") as out:
        return run(islice(stream(), start, end), out)


def batch(root):
    root.mkdir()
    summary = {}
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(
        max_workers=8
    ) as workers:
        for name, stream, n in (("fresh", cases, 40960),):
            jobs = [
                (stream, i, i + n // 8, Path(tmp) / f"{name}-{i}")
                for i in range(0, n, n // 8)
            ]
            merged = dict(
                arms=defaultdict(Counter),
                families=defaultdict(Counter),
                language_differences=0,
            )
            with (root / (name + ".jsonl")).open("xb") as output:
                for job, counts in zip(jobs, workers.map(part, jobs), strict=True):
                    for k in ("arms", "families"):
                        for label, values in counts[k].items():
                            merged[k][label].update(values)
                    with job[-1].open("rb") as f:
                        shutil.copyfileobj(f, output)
            summary[name] = merged
            assert merged["arms"]["fifo2"]["cases"] == n
    a = summary["fresh"]["arms"]
    (root / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )

    for m in ("withheld", "missed_targets"):
        assert a["graph3"][m] == a["fifo3"][m] < a["graph2"][m]
    assert a["graph3"]["requests"] < a["fifo3"]["requests"]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    batch(Path(sys.argv[1]))
