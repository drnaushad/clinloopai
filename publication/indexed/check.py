"""Differential verification. Generate only fictional histories."""

from collections import Counter
import json, hashlib
from .engine import IndexedGraph, FastTables
from publication.validation.cases import generate
from publication.validation.compare import sql, Tables
from publication.nature.graph import EvidenceGraph
from publication.nature.reference import stream


def dense(n=512):
    s = next(stream())
    c = s["context"]
    original = {r["key"]: r for r in s["events"]}
    c["targets"] = ["A"]
    rows = []
    for i in range(n):
        path = f"path{i}"
        for j in range(3):
            key = path + str(j)
            rows.append(
                dict(
                    original["A" + str(j)],
                    chain=path,
                    key=key,
                    parent=[path + str(j - 1), 1] if j else None,
                )
            )
    # Revoke one report in each even path.
    rows.extend([dict(r, valid=False, v=2) for r in rows[1::6]])
    return c, rows, ["A"]


def streams():
    for tag, start in (("historical", 0), ("fresh", 92000)):
        for i in range(start, start + 4096):
            yield tag, i, generate(i)[:3]
    for i, s in enumerate(stream()):
        yield "n_series", i, (s["context"], s["events"], s["gold"])
    yield "dense", 0, dense(64)


def run():
    counter = {}
    digest = hashlib.sha256()
    for tag, seed, (c, rows, gold) in streams():
        totals = counter.setdefault(tag, Counter())
        ref = EvidenceGraph(c)
        g = IndexedGraph(c)
        regular = Tables(c)
        fast = FastTables(c)
        for i, r in enumerate(rows):
            for engine in (ref, g, regular, fast):
                engine.add(r)
            snap = ref.snapshot()
            if (
                snap != g.snapshot()
                or ref.paths != g.paths
                or not snap["supported"] == regular.result() == fast.result()
            ):
                raise ValueError(("prefix", tag, seed, i))
            totals["prefixes"] += 1
        if g.result() != gold or sql(c, rows) != gold:
            raise ValueError(("truth", tag, seed))
        replay = IndexedGraph(c)
        for r in reversed(rows):
            replay.add(r)
            replay.add(r)
        if (
            replay.snapshot() != snap
            or replay.paths != g.paths
            or len(g.history()) != len(replay.history())
        ):
            raise ValueError(("replay", tag, seed))
        for fact in {(r["key"], r["v"]) for r in rows}:
            if g.snapshot({fact}) != ref.snapshot({fact}):
                raise ValueError(("mask", tag, seed, fact))
            totals["masks"] += 1
        digest.update(json.dumps([tag, seed, snap, g.paths], sort_keys=True).encode())
        totals["histories"] += 1
        totals["targets"] += len(c["targets"])
        totals["full"] += int(gold == sorted(c["targets"]))
        totals["leaf_evaluations"] += g.rechecked
    return dict(counts=counter, sha256=digest.hexdigest(), clinical_use=False)


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
