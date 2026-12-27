"""Compare complete scientific outputs, independently of speed tests."""

import json, hashlib
from collections import Counter
from .engine import FactoredGraph, FactoredTables
from publication.frontier.engine import FrontierGraph, OrderedTables
from publication.witness.check import cases as historical
from publication.validation.cases import generate
from publication.validation.compare import sql


def cases():
    yield from historical()
    for i in range(1030000, 1040240):
        yield "factored", i, generate(i)[:3]


def check():
    digest = hashlib.sha256()
    totals = {}
    for name, i, (c, rows, gold) in cases():
        counts = totals.setdefault(name, Counter())
        old = FrontierGraph(c)
        new = FactoredGraph(c)
        tab = OrderedTables(c)
        packed = FactoredTables(c)
        for j, row in enumerate(rows):
            old.add(row)
            new.add(row)
            tab.add(row)
            packed.add(row)
            if (
                old.snapshot() != new.snapshot()
                or old.paths != new.paths
                or old.result() != new.result()
                or new.result() != tab.result()
                or packed.result() != tab.result()
            ):
                raise ValueError((name, i, "prefix", j))
            counts["prefixes"] += 1
        if (
            new.result() != gold
            or new.history() != old.history()
            or sql(c, rows) != gold
        ):
            raise ValueError((name, i, "final"))
        rev = FactoredGraph(c)
        for row in reversed(rows):
            rev.add(row)
            rev.add(row)
        if new.snapshot() != rev.snapshot() or new.paths != rev.paths:
            raise ValueError((name, i, "order"))
        for t in c["targets"]:
            if old.minimum_mask(t) != new.minimum_mask(t):
                raise ValueError((name, i, "minimum"))
        for ref in {(r["key"], r["v"]) for r in rows}:
            if new.snapshot({ref}) != old.snapshot({ref}):
                raise ValueError((name, i, "mask", ref))
            counts["masks"] += 1
        digest.update(
            json.dumps([name, i, c, rows, gold, new.paths], sort_keys=True).encode()
        )
        counts.update(
            histories=1,
            targets=len(c["targets"]),
            full=int(sorted(c["targets"]) == gold),
            old_refreshes=old.rechecked,
            new_refreshes=new.rechecked,
        )
    return dict(totals=totals, digest=digest.hexdigest(), clinical_use=False)


if __name__ == "__main__":
    print(json.dumps(check(), indent=1))
