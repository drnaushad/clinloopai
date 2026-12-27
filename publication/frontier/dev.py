"""Prior seed only. Retain paired observations for each iteration."""

from .engine import FrontierGraph, OrderedTables, FastTables, IndexedGraph
from publication.validation.cases import generate
import gc, json, statistics, time


def measure(c, rows, gold, classes, stream, reps=8):
    samples = {k.__name__: [] for k in classes}
    for i in range(reps + 4):
        j = i % len(classes)
        for cls in classes[j:] + classes[:j]:
            gc.collect()
            start = time.perf_counter_ns()
            g = cls(c)
            if stream:
                for r in rows:
                    g.add(r)
                    g.result()
            else:
                for r in rows:
                    g.add(r)
            answer = g.result()
            elapsed = (time.perf_counter_ns() - start) / 1e6
            if answer != gold:
                raise ValueError("final support")
            if i >= 4:
                samples[cls.__name__].append(elapsed)
    return dict(raw=samples, ms={k: statistics.median(v) for k, v in samples.items()})


if __name__ == "__main__":
    c, rows, gold, _ = generate(154384, 384)
    print(
        json.dumps(
            {
                mode: measure(
                    c,
                    rows,
                    gold,
                    [IndexedGraph, FastTables, OrderedTables, FrontierGraph],
                    mode == "stream",
                    16,
                )
                for mode in ("stream", "final")
            },
            indent=1,
        )
    )
