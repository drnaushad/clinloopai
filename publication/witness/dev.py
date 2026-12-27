from publication.compact.bench import *
from .engine import PartitionTables, WitnessGraph

if __name__ == "__main__":
    out = []
    for c, rows, truth in [dense(2304), generate(323072, 3072)[:3]]:
        classes = arms + [PartitionTables, WitnessGraph]
        old = CompactGraph(c)
        new = WitnessGraph(c)
        for row in rows:
            old.add(row)
            new.add(row)
        assert old.paths == new.paths and old.history() == new.history()
        out.append(
            dict(
                peak={k.__name__: memory(k, c, rows) for k in classes},
                export={
                    k.__name__: proof_cost(k, c, rows)["ms"]
                    for k in [FrontierGraph, CompactGraph, WitnessGraph]
                },
                stream=measure(c, rows, truth, classes, True, 5),
            )
        )
    print(json.dumps(out, indent=1))
