"""Profiler calls include nested work. Cumulative times overlap."""

import cProfile, json, pstats
from publication.validation.run import cost, Tables
from publication.validation.cases import generate
from publication.validation.extension import Cached, EvidenceGraph


def profile():
    c, rows, *_ = generate(61384, 384)
    output = {}
    for engine in (EvidenceGraph, Cached, Tables):
        pr = cProfile.Profile()
        pr.runcall(cost, c, rows, engine, True)
        stats = pstats.Stats(pr)
        rows_by_time = sorted(stats.stats.items(), key=lambda kv: -kv[1][3])
        output[engine.__name__] = dict(
            seconds=stats.total_tt,
            functions=[
                dict(
                    name=f.split("/")[-1] + ":" + str(n) + ":" + name,
                    calls=calls,
                    own=own,
                    cumulative=total,
                )
                for (f, n, name), (_, calls, own, total, _) in rows_by_time[:30]
            ],
        )
    return output


if __name__ == "__main__":
    print(json.dumps(profile(), indent=1))
