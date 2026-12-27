"""Supplementary shared-key stress. Work counts only, outside primary estimand."""

import json
from publication.nature.reference import build
from .bench import arms


def stress():
    s = build(0, "intact", 0)
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    tab, old, new = engines = [cls(s["context"]) for cls in arms]
    rows = [a] + [
        dict(d, key=f"leaf{i}", parent=["A1", 1 + i % 64]) for i in range(512)
    ]
    rows += [dict(b, v=i) for i in range(1, 65)]
    rows += [dict(b, v=64, valid=False), dict(b, v=65), dict(b, v=None), dict(b, v=66)]
    for i, row in enumerate(rows):
        for obj in engines:
            obj.add(row)
        if not (
            old.paths == new.paths
            and old.snapshot() == new.snapshot()
            and tab.result() == new.result()
        ):
            raise ValueError(i)
        if 513 <= i < 577 and len(new.paths["A"]) != 8:
            raise ValueError(("revision", i))
        if i >= 577 and new.result():
            raise ValueError(("stale", i))
    return dict(
        events=len(rows),
        leaves=512,
        versions=64,
        old_checks=old.rechecked,
        compact_checks=new.rechecked,
        errors=0,
    )


if __name__ == "__main__":
    print(json.dumps(stress(), indent=1))
