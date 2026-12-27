"""Frozen paired workloads. Exclude profiling overhead from latency runs."""

import gc, hashlib, json, platform, statistics, time, tracemalloc
from publication.frontier.dev import measure, generate, FrontierGraph, OrderedTables
from publication.indexed.bench import memory
from publication.indexed.check import dense
from .engine import CompactGraph

arms = [OrderedTables, FrontierGraph, CompactGraph]


def workloads():
    for base in (600000, 700000, 800000):
        for n in (1024, 4096, 6144):
            yield str(base + n), generate(base + n, n)[:3]
    yield "alternatives", dense(2048)
    c, rows, _ = dense(2048)
    for r in rows:
        if r["kind"] == "reviewed":
            r["chain"] = "unrelated"
    yield "discordant", (c, rows, [])


def compare(c, rows, gold):
    tab, old, new = [cls(c) for cls in arms]
    for i, r in enumerate(rows):
        for obj in (tab, old, new):
            obj.add(r)
        if not tab.result() == new.result() == old.result():
            raise ValueError(i)
        if i % 2048 == 0 and new.paths != old.paths:
            raise ValueError(("paths", i))
    if (
        new.result() != gold
        or old.paths != new.paths
        or old.snapshot() != new.snapshot()
        or new.history() != old.history()
    ):
        raise ValueError("final")
    refs = [(r["key"], r["v"]) for r in rows]
    for mask in [set(refs[offset::11]) for offset in range(11)]:
        if old.snapshot(mask) != new.snapshot(mask):
            raise ValueError("counterfactual")
    if any(old.minimum_mask(t) != new.minimum_mask(t) for t in c["targets"]):
        raise ValueError("min mask")
    return dict(
        prefixes=len(rows),
        supported=len(gold),
        proofs=sum(map(len, new.paths.values())),
        old_checks=old.rechecked,
        new_checks=new.rechecked,
    )


def proof_cost(cls, c, rows):
    gc.collect()
    tracemalloc.start()
    try:
        obj = cls(c)
        for r in rows:
            obj.add(r)
        answer = obj.paths
        peak = tracemalloc.get_traced_memory()[1]
        del answer
    finally:
        tracemalloc.stop()
    times = []
    for i in range(11):
        gc.collect()
        start = time.perf_counter_ns()
        answer = obj.paths
        times.append((time.perf_counter_ns() - start) / 1e6)
        del answer
    return dict(
        peak_with_export=peak, raw_ms=times[2:], ms=statistics.median(times[2:])
    )


if __name__ == "__main__":
    for key, (c, rows, gold) in workloads():
        digest = hashlib.sha256(
            json.dumps([c, rows, gold], sort_keys=True).encode()
        ).hexdigest()
        print(
            json.dumps(
                dict(
                    id=key,
                    python=platform.python_version(),
                    host=platform.machine(),
                    targets=len(c["targets"]),
                    sha256=digest,
                    checks=compare(c, rows, gold),
                    peak={cls.__name__: memory(cls, c, rows) for cls in arms},
                    stream=measure(c, rows, gold, arms, True, 9),
                    final=measure(c, rows, gold, arms, False, 9),
                    proofs={cls.__name__: proof_cost(cls, c, rows) for cls in arms[1:]},
                )
            ),
            flush=True,
        )
