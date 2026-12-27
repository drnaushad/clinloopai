import json
from publication.witness.bench import (
    workloads,
    measure,
    memory,
    proof_cost,
    PartitionTables,
    WitnessGraph,
)
from .engine import FactoredGraph, FactoredTables

if __name__ == "__main__":
    out = {}
    classes = [PartitionTables, WitnessGraph, FactoredTables, FactoredGraph]
    for name, (c, rows, gold) in workloads():
        if name not in ("960001", "dense5120", "dense3072", "dense4096"):
            continue
        old, new = WitnessGraph(c), FactoredGraph(c)
        for row in rows:
            old.add(row)
            new.add(row)
        assert old.paths == new.paths and old.history() == new.history()
        out[name] = dict(
            peak={k.__name__: memory(k, c, rows) for k in classes},
            export={
                k.__name__: proof_cost(k, c, rows)["ms"]
                for k in (WitnessGraph, FactoredGraph)
            },
            stream=(
                measure(c, rows, gold, classes, True, 4)
                if name in ("dense5120", "960001")
                else None
            ),
        )
    print(json.dumps(out, indent=1))
