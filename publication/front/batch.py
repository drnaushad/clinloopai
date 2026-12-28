"""Eight deterministic, contiguous shards per cohort. Merge in input order."""

from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from collections import Counter, defaultdict
from pathlib import Path
import json, sys, tempfile, shutil
from .run import cases, history, run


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
        for name, stream, n in (
            ("historical", history, 15552),
            ("fresh", cases, 23040),
        ):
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
            assert merged["arms"]["prior"]["cases"] == n
    a = summary["fresh"]["arms"]
    for m in ("withheld", "missed_targets"):
        assert a["candidate"][m] < a["prior"][m]
    (root / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    batch(Path(sys.argv[1]))
