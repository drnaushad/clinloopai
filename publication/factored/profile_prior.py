"""Historical attribution only. Never include tracing in latency measurements."""

import gc, json, tracemalloc
from publication.witness.bench import workloads, PartitionTables, WitnessGraph


def run():
    results = {}
    for name, (c, rows, gold) in workloads():
        if not name.startswith("dense"):
            continue
        cell = results[name] = {}
        for cls in (PartitionTables, WitnessGraph):
            gc.collect()
            tracemalloc.start()
            try:
                g = cls(c)
                for r in rows:
                    g.add(r)
                if g.result() != gold:
                    raise ValueError(name)
                peak = tracemalloc.get_traced_memory()[1]
                stats = tracemalloc.take_snapshot().statistics("lineno")
                cell[cls.__name__] = dict(
                    peak=peak,
                    retained_by_line={
                        str(x.traceback[0]).split("publication/")[-1]: x.size
                        for x in stats
                        if "publication/" in str(x.traceback[0])
                    },
                )
            finally:
                tracemalloc.stop()
                del g, stats
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
