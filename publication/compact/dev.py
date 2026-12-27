import json, tracemalloc, gc
from .engine import CompactGraph
from publication.frontier.dev import measure, generate, FrontierGraph, OrderedTables
from publication.indexed.bench import memory

arms = [OrderedTables, FrontierGraph, CompactGraph]
if __name__ == "__main__":
    c, rows, gold, _ = generate(323072, 3072)
    out = {}
    for cls in arms:
        peak = memory(cls, c, rows)
        gc.collect()
        tracemalloc.start()
        g = cls(c)
        for r in rows:
            g.add(r)
        stats = tracemalloc.take_snapshot().statistics("lineno")
        out[cls.__name__] = dict(
            peak=peak,
            allocations={
                str(s.traceback[0]).split("publication/")[-1]: s.size
                for s in stats[:18]
            },
        )
        tracemalloc.stop()
    out["stream"] = measure(c, rows, gold, arms, True, 6)
    print(json.dumps(out, indent=1))
