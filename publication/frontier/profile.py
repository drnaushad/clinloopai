"""Local diagnosis of the historical gap."""

import cProfile, pstats, time, gc, json, statistics
from publication.indexed.engine import IndexedGraph, FastTables
from publication.validation.cases import generate


def run():
    c, rows, gold, _ = generate(154384, 384)
    out = {}
    for cls in (IndexedGraph, FastTables):
        p = cProfile.Profile()
        g = cls(c)
        p.enable()
        for row in rows:
            g.add(row)
            g.result()
        p.disable()
        st = pstats.Stats(p)
        out[cls.__name__] = dict(
            profile=[
                dict(
                    function=k[2],
                    line=k[1],
                    calls=v[1],
                    own_ms=v[2] * 1000,
                    total_ms=v[3] * 1000,
                )
                for k, v in sorted(st.stats.items(), key=lambda x: -x[1][3])[:25]
            ],
            stream=[],
            ingest=[],
        )
    for mode in ("stream", "ingest"):
        for i in range(22):
            for cls in (IndexedGraph, FastTables)[:: (-1 if i % 2 else 1)]:
                gc.collect()
                t = time.perf_counter_ns()
                g = cls(c)
                for row in rows:
                    g.add(row)
                    if mode == "stream":
                        g.result()
                result = g.result()
                ms = (time.perf_counter_ns() - t) / 1e6
                if result != gold:
                    raise ValueError("incorrect")
                if i >= 2:
                    out[cls.__name__][mode].append(ms)
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
