"""Research-only finite event algebra for synthetic data. No API or EHR writes."""

from collections import defaultdict
from copy import deepcopy
from itertools import product
import json

STAGES = ("performed", "reported", "reviewed")
PARTITION = ("site", "patient")
LINK = ("episode", "action")
FIELDS = set(
    PARTITION
    + LINK
    + ("target", "chain", "kind", "key", "v", "day", "known", "valid", "parent")
)


def validate(c, r):
    if set(r) != FIELDS or type(r["site"]) is not int or type(r["valid"]) is not bool:
        raise ValueError("invalid event")
    for k in ("patient", "episode", "action", "chain", "key", "kind"):
        if type(r[k]) is not str or not r[k].strip():
            raise ValueError(k)
    if r["target"] is not None and type(r["target"]) is not str:
        raise ValueError("target")
    if r["v"] is not None and (type(r["v"]) is not int or r["v"] < 1):
        raise ValueError("version")
    if any(type(r[k]) is not int for k in ("known", "day")) or r["known"] < r["day"]:
        raise ValueError("time")
    p = r["parent"]
    if p is not None and not (
        type(p) is list
        and len(p) == 2
        and type(p[0]) is str
        and type(p[1]) is int
        and p[1] > 0
    ):
        raise ValueError("parent")
    return all(r[k] == c[k] for k in PARTITION) and r["known"] <= c["cutoff"]


def latest(rows):
    if any(r["v"] is None for r in rows):
        return None
    v = max(r["v"] for r in rows)
    top = [r for r in rows if r["v"] == v]
    return top[0] if all(r == top[0] for r in top) else None


def relational(c, events):
    """Independent enumeration of joins and anti-joins for the full snapshot."""
    visible = [r for r in events if validate(c, r)]
    winners = []
    for r in visible:
        if r["v"] is None or not r["valid"] or r["day"] < c["start"]:
            continue
        if any(r[k] != c[k] for k in LINK) or r["target"] not in c["targets"]:
            continue
        if any(
            q["key"] == r["key"]
            and (q["v"] is None or q["v"] > r["v"] or (q["v"] == r["v"] and q != r))
            for q in visible
        ):
            continue
        winners.append(r)
    supported = set()
    for a, b, d in product(
        *([r for r in winners if r["kind"] == stage] for stage in STAGES)
    ):
        if a["parent"] is not None or len({x["chain"] for x in (a, b, d)}) != 1:
            continue
        if a["target"] == b["target"] == d["target"] and all(
            y["parent"] == [x["key"], x["v"]] and x["known"] <= y["day"]
            for x, y in ((a, b), (b, d))
        ):
            supported.add(a["target"])
    return sorted(supported)


class EvidenceGraph:
    """One isolated synthetic context. Updates recompute only affected target buckets."""

    def __init__(self, c):
        if (
            type(c.get("site")) is not int
            or any(
                type(c.get(k)) is not str or not c[k].strip()
                for k in ("patient", "episode", "action")
            )
            or any(type(c.get(k)) is not int for k in ("start", "cutoff"))
            or c["start"] > c["cutoff"]
            or type(c.get("targets")) is not list
            or not c["targets"]
            or any(type(k) is not str or not k.strip() for k in c["targets"])
            or len(set(c["targets"])) != len(c["targets"])
        ):
            raise ValueError("invalid context")
        self.c = deepcopy(c)
        self.rows = defaultdict(dict)
        self.index = defaultdict(dict)
        self.paths = {}
        self.blocked = set()
        self.recomputed = 0

    def add(self, row):
        if not validate(self.c, row):
            return
        key = row["key"]
        token = json.dumps(row, sort_keys=True)
        group = self.rows[key]
        if token in group:
            return
        old = latest(list(group.values())) if group else None
        group[token] = deepcopy(row)
        new = latest(list(group.values()))
        if new is None:
            self.blocked.add(key)
        else:
            self.blocked.discard(key)
        if old == new:
            return
        dirty = set()
        for record in (old, new):
            if record and record["target"] in self.c["targets"]:
                dirty.add(record["target"])
        if old:
            self.index[old["target"]].pop(key, None)
        if (
            new
            and new["valid"]
            and new["day"] >= self.c["start"]
            and all(new[k] == self.c[k] for k in LINK)
        ):
            self.index[new["target"]][key] = new
        for target in dirty:
            self.paths[target] = self._paths(target)
            self.recomputed += 1

    def _paths(self, target):
        # Each tuple is an AND edge. Alternative chains form an OR set.
        bucket = self.index[target]
        paths = []
        for r in bucket.values():
            if r["kind"] != STAGES[-1]:
                continue
            path = []
            for stage in reversed(STAGES):
                if r["kind"] != stage:
                    break
                path.append((r["key"], r["v"]))
                if stage == STAGES[0]:
                    if r["parent"] is None:
                        paths.append(tuple(reversed(path)))
                    break
                if not r["parent"]:
                    break
                k, v = r["parent"]
                parent = bucket.get(k)
                if (
                    not parent
                    or parent["v"] != v
                    or parent["chain"] != r["chain"]
                    or parent["known"] > r["day"]
                ):
                    break
                r = parent
        return sorted(paths)

    def snapshot(self, remove=frozenset()):
        # A disabled fact cannot resurrect an earlier revision.
        supported = sorted(
            t
            for t, paths in self.paths.items()
            if any(remove.isdisjoint(p) for p in paths)
        )
        return dict(
            supported=supported,
            missing=sorted(set(self.c["targets"]) - set(supported)),
            unresolved_keys=sorted(self.blocked),
            clinical_use=False,
        )


def controls(c, events):
    eligible = [
        r for r in events if validate(c, r) and r["valid"] and r["day"] >= c["start"]
    ]
    any_event = any(r["kind"] == "performed" for r in eligible)
    union = sorted(
        {
            r["target"]
            for r in eligible
            if r["kind"] == "performed"
            and r["target"] in c["targets"]
            and all(r[k] == c[k] for k in LINK)
        }
    )
    groups = defaultdict(list)
    for r in events:
        if validate(c, r):
            groups[r["key"]].append(r)
    current = sorted(
        {
            r["target"]
            for group in groups.values()
            if (r := latest(group))
            and r in eligible
            and r["kind"] == "performed"
            and r["target"] in c["targets"]
            and all(r[k] == c[k] for k in LINK)
        }
    )
    return dict(
        window=c["targets"] if any_event else [],
        history=union,
        current_performance=current,
        join=relational(c, events),
    )
