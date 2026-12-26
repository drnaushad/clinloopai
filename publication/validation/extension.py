"""Secondary research-only optimization and counterfactual audit."""

from itertools import combinations
from collections import Counter
import json, statistics
from .cases import generate
from .run import cost
from .compare import Tables
from publication.nature.graph import EvidenceGraph


class Cached(EvidenceGraph):
    def __init__(self, c):
        super().__init__(c)
        self._supported = set()

    def _paths(self, target):
        paths = super()._paths(target)
        if paths:
            self._supported.add(target)
        else:
            self._supported.discard(target)
        return paths

    def result(self):
        return sorted(self._supported)

    def minimum_mask(self, target):
        """Only for fixed length single-parent paths in this profile."""
        if target not in self.c["targets"]:
            raise ValueError("unknown target")
        return frozenset(p[0] for p in self.paths.get(target, ()))


def exhaustive(paths):
    ids = set().union(*paths)
    for size in range(len(ids) + 1):
        if any(
            all(set(x).intersection(p) for p in paths) for x in combinations(ids, size)
        ):
            return size
    raise ValueError("no mask")


def verify(n=1024):
    counts = Counter()
    for seed in range(50000, 50000 + n):
        c, rows, gold, _ = generate(seed)
        # Add parallel reports or parallel reviews to the same action. No new root.
        g = Cached(c)
        base = EvidenceGraph(c)
        table = Tables(c)
        for r in rows:
            g.add(r)
            base.add(r)
            table.add(r)
            if g.result() != table.result():
                raise ValueError("cached prefix")
            counts["prefixes"] += 1
        if g.result() != gold or g.snapshot() != base.snapshot():
            raise ValueError("final")
        counts["histories"] += 1
        for target in list(g.result()):
            p = g.paths[target][0]
            review = g.index[target][p[2][0]]
            extra = dict(review, key="alternate-review-" + target)
            if seed % 2:
                report = dict(
                    g.index[target][p[1][0]], key="alternate-report-" + target
                )
                for engine in (g, base, table):
                    engine.add(report)
                extra["parent"] = [report["key"], report["v"]]
            for engine in (g, base, table):
                engine.add(extra)
            if g.result() != gold or g.result() != table.result():
                raise ValueError("augmentation")
            paths = g.paths[target]
            mask = g.minimum_mask(target)
            if (
                len(mask) != exhaustive(paths)
                or g.snapshot(mask) != base.snapshot(mask)
                or target in g.snapshot(mask)["supported"]
            ):
                raise ValueError("mask")
            if target not in g.snapshot({p[-1]})["supported"]:
                raise ValueError("redundancy")
            counts["shared_root_checks"] += 1
            counts["roots_" + str(len(mask))] += 1
    return counts


def benchmark():
    out = []
    engines = (EvidenceGraph, Cached, Tables)
    for n in (12, 96, 384):
        c, rows, gold, _ = generate(61000 + n, n)
        for stream in (True, False):
            samples = {k.__name__: [] for k in engines}
            for rep in range(8):
                expected = None
                for cls in engines[rep % 3 :] + engines[: rep % 3]:
                    ms, projected = cost(c, rows, cls, stream)
                    if projected[-1] != gold or (
                        expected is not None and expected != projected
                    ):
                        raise ValueError("different answers")
                    expected = projected
                    if rep >= 2:
                        samples[cls.__name__].append(ms)
            out.append(
                dict(
                    targets=n,
                    stream=stream,
                    events=len(rows),
                    samples_ms=samples,
                    median_ms={k: statistics.median(v) for k, v in samples.items()},
                )
            )
    return out


if __name__ == "__main__":
    print(json.dumps(dict(verification=verify(), timings=benchmark()), indent=1))
