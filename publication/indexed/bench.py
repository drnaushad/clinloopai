"""Single-process timings, prebuilt synthetic inputs, separately traced Python heap."""

from .engine import IndexedGraph, FastTables
from .check import dense
from publication.validation.extension import Cached
from publication.validation.compare import Tables
from publication.validation.cases import generate
import gc, json, statistics, time, platform, tracemalloc


def execute(cls, c, rows, mode):
    # No output elision. All timed calls return the same shape.
    start = time.perf_counter_ns()
    obj = cls(c)
    out = []
    for row in rows:
        obj.add(row)
        if mode == "stream":
            out.append(obj.result())
        if mode == "snapshot":
            out.append(obj.snapshot())
    if mode == "final":
        out.append(obj.result())
    return (time.perf_counter_ns() - start) / 1e6, out


def memory(cls, c, rows):
    gc.collect()
    tracemalloc.start()
    try:
        obj = cls(c)
        for row in rows:
            obj.add(row)
        obj.result()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def run():
    arms = (Cached, Tables, FastTables, IndexedGraph)
    cells = []
    for base in (154000, None, "no_match"):
        for size in ((12, 96, 384) if type(base) is int else (1,)):
            c, rows, truth = (
                generate(base + size, size)[:3] if type(base) is int else dense()
            )
            if base == "no_match":
                for r in rows:
                    if r["kind"] == "reviewed":
                        r["chain"] = "unlinked"
                truth = []
            cell = dict(
                seed=base + size if type(base) is int else (base or "dense"),
                targets=size,
                events=len(rows),
                times={},
            )
            for mode in ("final", "stream", "snapshot"):
                pool = arms if mode != "snapshot" else (Cached, IndexedGraph)
                samples = {k.__name__: [] for k in pool}
                expected = None
                for i in range(10):
                    j = i % len(pool)
                    for cls in pool[j:] + pool[:j]:
                        gc.collect()
                        ms, answer = execute(cls, c, rows, mode)
                        if expected is None:
                            expected = answer
                        if (
                            answer != expected
                            or (
                                answer[-1]["supported"]
                                if mode == "snapshot"
                                else answer[-1]
                            )
                            != truth
                        ):
                            raise ValueError((base, size, mode, cls.__name__))
                        if i >= 2:
                            samples[cls.__name__].append(ms)
                cell["times"][mode] = dict(
                    samples_ms=samples,
                    median={k: statistics.median(v) for k, v in samples.items()},
                )
            cell["peak_python_bytes"] = {k.__name__: memory(k, c, rows) for k in arms}
            cells.append(cell)
    return dict(
        python=platform.python_version(), platform=platform.machine(), cells=cells
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
