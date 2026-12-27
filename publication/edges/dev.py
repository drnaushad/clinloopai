from publication.factored.bench import (
    workloads,
    measure,
    memory,
    proof_cost,
    FactoredTables,
    FactoredGraph,
)
from .engine import DirectGraph, DirectTables
import json

if __name__ == "__main__":
    for name, (c, rows, gold) in workloads():
        if not name.startswith("dense"):
            continue
        classes = [FactoredTables, FactoredGraph, DirectTables, DirectGraph]
        old, new = FactoredGraph(c), DirectGraph(c)
        for r in rows:
            old.add(r)
            new.add(r)
        assert old.paths == new.paths and old.history() == new.history()
        print(
            json.dumps(
                dict(
                    name=name,
                    peak=[memory(cls, c, rows) for cls in classes],
                    stream=measure(c, rows, gold, classes, True, 4),
                )
            ),
            flush=True,
        )
