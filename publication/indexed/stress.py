"""Targeted in-memory development faults and independent edge-change challenges."""

import json
from pathlib import Path
from publication.nature.reference import build
from .engine import IndexedGraph

CHECKS = {
    "revision": ('or p["v"] != v', "or False"),
    "chain": ('or p["chain"] != r["chain"]', "or False"),
    "time": ('or p["known"] > r["day"]', "or False"),
    "target": ('or p["target"] != t', "or False"),
    "episode": ('and r["episode"] == self._c["episode"]', "and True"),
    "action": ('and r["action"] == self._c["action"]', "and True"),
    "validity": ('and r["valid"]', "and True"),
    "ancestor": ("self._affected(old, pending)", "pass"),
    "collision": ("if v == high:", "if v == high: return\n        if v == high:"),
    "unknown": (
        "self._high[key] = v",
        "if v is None: return\n        self._high[key] = v",
    ),
    "projection": ("self._ordered = None", "pass"),
    "mask": ("if any(remove.isdisjoint(p)", "if all(remove.isdisjoint(p)"),
}


def probe(cls, fault, ordered):
    s = build(0, "intact", 0)
    lookup = {r["key"]: r for r in s["events"]}
    a, b, d = [lookup["B" + str(i)] for i in range(3)]
    if fault == "revision":
        d["parent"][1] = 2
    if fault == "chain":
        b["chain"] = "elsewhere"
    if fault == "time":
        b["known"] = d["day"] + 1
    if fault == "target":
        b["target"] = "A"
    if fault == "episode":
        d["episode"] = "other"
    if fault == "action":
        a["action"] = "other"
    if fault == "validity":
        d["valid"] = False
    g = cls(s["context"])
    events = list(lookup.values())
    # Arrival of a later parent triggers an independent exact-version lookup.
    # Put the child last to isolate validation when the parent is already present.
    if ordered and fault == "revision":
        events.sort(key=lambda r: r["key"])
    for r in events:
        g.add(r)
    g.result()
    if fault == "ancestor":
        g.add(dict(a, v=2, valid=False))
    if fault == "collision":
        g.add(dict(a, valid=False))
    if fault == "unknown":
        g.add(dict(a, v=None))
    if fault == "mask":
        g.add(dict(d, key="extra"))
    return g.snapshot({("extra", 1)} if fault == "mask" else frozenset())["supported"]


def run(ordered=True):
    src = Path(__file__).with_name("engine.py").read_text()
    out = {}
    for name, (a, b) in CHECKS.items():
        if src.count(a) != 1:
            raise ValueError(name)
        ns = {}
        exec(compile(src.replace(a, b), "fictional-mutation", "exec"), ns)
        expected = ["A", "B"] if name in ("mask", "projection") else ["A"]
        original = probe(IndexedGraph, name, ordered)
        altered = probe(ns["IndexedGraph"], name, ordered)
        out[name] = dict(
            expected=expected,
            original=original,
            altered=altered,
            detected=expected == original and altered != expected,
        )
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
