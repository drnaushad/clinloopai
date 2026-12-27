"""Frozen paired workloads. Exclude profiling overhead from latency runs."""

import gc, hashlib, json, platform, statistics, time, tracemalloc
from publication.frontier.dev import measure, generate, FrontierGraph, OrderedTables
from publication.indexed.bench import memory
from publication.indexed.check import dense
from publication.compact.engine import CompactGraph
from .engine import PartitionTables, WitnessGraph
import random

arms = [OrderedTables, FrontierGraph, CompactGraph, PartitionTables, WitnessGraph]
graphs = [FrontierGraph, CompactGraph, WitnessGraph]


def workloads():
    for seed in (960001, 960002, 960003):
        yield str(seed), generate(seed, 8192)[:3]
    for n in (3072, 4096, 5120):
        rng = random.Random(961000 + n)
        c, rows, gold = dense(n)
        order = list(range(n))
        rng.shuffle(order)
        late = rows[n * 3 :]
        rng.shuffle(late)
        rows = [r for i in order for r in rows[i * 3 : i * 3 + 3]] + late
        for r in rows:
            prefix = f"w{n}-"
            r["key"] = prefix + r["key"]
            r["chain"] = prefix + r["chain"]
            if r["parent"]:
                r["parent"][0] = prefix + r["parent"][0]
        yield f"dense{n}", (c, rows, gold)
        if n == 3072:
            for r in rows:
                if r["kind"] == "reviewed":
                    r["chain"] = "unrelated"
            yield "discordant", (c, rows, [])


def compare(c, rows, gold):
    tab, old, compact, packed, new = objects = [cls(c) for cls in arms]
    for i, r in enumerate(rows):
        for obj in objects:
            obj.add(r)
        if (
            not tab.result()
            == new.result()
            == old.result()
            == packed.result()
            == compact.result()
        ):
            raise ValueError(i)
        if i % 2048 == 0 and new.paths != old.paths:
            raise ValueError(("paths", i))
    if (
        new.result() != gold
        or not old.paths == new.paths == compact.paths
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
    obj = cls(c)
    for r in rows:
        obj.add(r)
    times = []
    for i in range(11):
        gc.collect()
        start = time.perf_counter_ns()
        answer = obj.paths
        times.append((time.perf_counter_ns() - start) / 1e6)
        del answer
    return dict(
        peak_with_export=peak,
        first_ms=times[0],
        raw_ms=times[2:],
        ms=statistics.median(times[2:]),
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
                    stream=measure(c, rows, gold, arms, True, 8),
                    final=measure(c, rows, gold, arms, False, 8),
                    proofs={cls.__name__: proof_cost(cls, c, rows) for cls in graphs},
                )
            ),
            flush=True,
        )
