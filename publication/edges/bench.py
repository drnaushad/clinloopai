"""Frozen paired workloads. Exclude profiling overhead from latency runs."""

import hashlib, json, platform
from publication.witness.bench import (
    generate,
    measure,
    dense,
    memory,
    proof_cost,
)
from publication.factored.engine import FactoredGraph, FactoredTables
from .engine import DirectGraph, DirectTables
import random

arms = [FactoredTables, FactoredGraph, DirectTables, DirectGraph]
graphs = [FactoredGraph, DirectGraph]


def workloads():
    for seed in (1100001, 1100002, 1100003):
        yield str(seed), generate(seed, 12288)[:3]
    for n in (12288, 16384, 20480):
        rng = random.Random(1110000 + n)
        c, rows, gold = dense(n)
        order = list(range(n))
        rng.shuffle(order)
        late = rows[n * 3 :]
        rng.shuffle(late)
        rows = [r for i in order for r in rows[i * 3 : i * 3 + 3]] + late
        for r in rows:
            prefix = f"e{n}-"
            r["key"] = prefix + r["key"]
            r["chain"] = prefix + r["chain"]
            if r["parent"]:
                r["parent"][0] = prefix + r["parent"][0]
        yield f"dense{n}", (c, rows, gold)
        if n == 12288:
            # Unique shift per chain. Preserve every interval and version.
            offsets = {x["chain"]: i * 8 for i, x in enumerate(rows[: 3 * n : 3])}
            c = dict(c, cutoff=c["cutoff"] + n * 8)
            varied = [
                dict(
                    x,
                    day=x["day"] + offsets[x["chain"]],
                    known=x["known"] + offsets[x["chain"]],
                )
                for x in rows
            ]
            yield "diverse", (c, varied, gold)


def compare(c, rows, gold):
    tab, old, packed, new = objects = [cls(c) for cls in arms]
    for i, r in enumerate(rows):
        for obj in objects:
            obj.add(r)
        if not tab.result() == new.result() == old.result() == packed.result():
            raise ValueError(i)
        if i % 2048 == 0 and new.paths != old.paths:
            raise ValueError(("paths", i))
    if (
        new.result() != gold
        or new.paths != old.paths
        or old.snapshot() != new.snapshot()
        or not new.history() == old.history() == tab.history() == packed.history()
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
