"""Fixed fresh workloads. Compare paired outputs before timing. Single Python process."""

import gc, json, platform, statistics, time
from .dev import measure
from .engine import IndexedGraph, FastTables, OrderedTables, FrontierGraph
from publication.indexed.check import dense
from publication.indexed.bench import memory
from publication.validation.cases import generate

ARMS = [IndexedGraph, FastTables, OrderedTables, FrontierGraph]


def workloads():
    for base in (320000, 420000, 520000):
        for n in (768, 1536, 3072):
            yield str(base + n), generate(base + n, n)[:3]
    yield "alternatives", dense(1024)
    c, rows, _ = dense(1024)
    for r in rows:
        if r["kind"] == "reviewed":
            r["chain"] = "unrelated"
    yield "discordant", (c, rows, [])


def compare(c, rows, truth):
    a, b, d, g = [cls(c) for cls in ARMS]
    for i, r in enumerate(rows):
        for obj in (a, b, d, g):
            obj.add(r)
        if not a.result() == b.result() == d.result() == g.result():
            raise ValueError(("prefix", i))
        if i % 128 == 0 and (a.snapshot() != g.snapshot() or a.paths != g.paths):
            raise ValueError(("evidence", i))
    if (
        a.result() != truth
        or g.paths != a.paths
        or a.snapshot() != g.snapshot()
        or g.history() != a.history()
    ):
        raise ValueError("final")
    for r in rows[:: max(1, len(rows) // 32)]:
        mask = {(r["key"], r["v"])}
        if g.snapshot(mask) != a.snapshot(mask):
            raise ValueError("mask")
    return dict(refresh_before=a.rechecked, refresh_after=g.rechecked)


def snapshots(c, rows, truth):
    # 32 common query points including the end. Mask-free complete output.
    indices = {len(rows) * i // 32 - 1 for i in range(1, 33)}
    samples = {cls.__name__: [] for cls in (IndexedGraph, FrontierGraph)}
    for run in range(10):
        for cls in (IndexedGraph, FrontierGraph)[:: 1 if run % 2 else -1]:
            gc.collect()
            start = time.perf_counter_ns()
            g = cls(c)
            for i, r in enumerate(rows):
                g.add(r)
                if i in indices:
                    result = g.snapshot()
            ms = (time.perf_counter_ns() - start) / 1e6
            if result["supported"] != truth:
                raise ValueError("snapshot")
            if run >= 2:
                samples[cls.__name__].append(ms)
    return dict(raw=samples, ms={k: statistics.median(v) for k, v in samples.items()})


def run():
    cells = []
    for key, (c, rows, truth) in workloads():
        checks = compare(c, rows, truth)
        cell = dict(
            id=key,
            targets=len(c["targets"]),
            events=len(rows),
            checks=checks,
            stream=measure(c, rows, truth, ARMS, True),
            final=measure(c, rows, truth, ARMS, False),
            snapshots=snapshots(c, rows, truth),
            peak_bytes={k.__name__: memory(k, c, rows) for k in ARMS},
        )
        cells.append(cell)
    return dict(cells=cells, python=platform.python_version(), host=platform.machine())


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
