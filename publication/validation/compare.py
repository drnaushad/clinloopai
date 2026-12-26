"""Conventional indexed comparator and separate SQLite comparator. Synthetic use only."""

from collections import defaultdict
from copy import deepcopy
import sqlite3
from publication.nature.graph import validate


def select(group):
    if any(r["v"] is None for r in group):
        return None
    top = max(group, key=lambda r: r["v"])
    if any(r != top and r["v"] == top["v"] for r in group):
        return None
    return top


def eligible(c, r):
    return (
        r
        and r["action"] == c["action"]
        and r["episode"] == c["episode"]
        and r["valid"]
        and r["day"] >= c["start"]
        and r["target"] in c["targets"]
    )


def complete(table):
    def prior(r, kind):
        if not r or not r["parent"]:
            return None
        key, v = r["parent"]
        p = table.get(key)
        if (
            p
            and p["kind"] == kind
            and p["v"] == v
            and p["known"] <= r["day"]
            and p["chain"] == r["chain"]
            and p["target"] == r["target"]
        ):
            return p

    for d in table.values():
        if d["kind"] == "reviewed":
            first = prior(prior(d, "reported"), "performed")
            if first and first["parent"] is None:
                yield d["target"]


class Tables:
    def __init__(self, c):
        self.c = deepcopy(c)
        self.groups = defaultdict(list)
        self.buckets = defaultdict(dict)
        self.hits = set()

    def add(self, row):
        if not validate(self.c, row):
            return
        k = row["key"]
        group = self.groups[k]
        if row in group:
            return
        previous = select(group) if group else None
        group.append(deepcopy(row))
        winner = select(group)
        dirty = set()
        if eligible(self.c, previous):
            t = previous["target"]
            self.buckets[t].pop(k)
            dirty.add(t)
        if eligible(self.c, winner):
            t = winner["target"]
            self.buckets[t][k] = winner
            dirty.add(t)
        for t in dirty:
            if any(complete(self.buckets[t])):
                self.hits.add(t)
            else:
                self.hits.discard(t)

    def result(self):
        return sorted(self.hits)


def rebuild(c, rows):
    groups = defaultdict(list)
    for r in rows:
        if validate(c, r):
            groups[r["key"]].append(r)
    table = {k: w for k, g in groups.items() if eligible(c, w := select(g))}
    return sorted(set(complete(table)))


# Numeric revision ordering is only defined in this fictional data profile.
QUERY = """
WITH visible AS (
 SELECT DISTINCT * FROM facts WHERE site=:site AND patient=:patient AND known<=:cutoff
), ranks AS (
 SELECT *, max(v) OVER (partition by id) newest,
 sum(v is null) OVER (partition by id) missing,
 count(*) OVER (partition by id,v) copies FROM visible
), active AS (
 SELECT * FROM ranks WHERE copies=1 AND missing=0 AND v=newest AND valid=1
 AND episode=:episode AND action=:action AND day>=:start
)
SELECT DISTINCT a.target FROM active a
 JOIN active b ON a.id=b.parent AND a.v=b.pv AND a.known<=b.day AND a.chain=b.chain AND a.target=b.target
 JOIN active d ON b.id=d.parent AND b.v=d.pv AND b.known<=d.day AND b.chain=d.chain AND b.target=d.target
WHERE a.parent IS NULL AND a.kind='performed' AND b.kind='reported' AND d.kind='reviewed'
ORDER BY a.target
"""


def sql(c, rows):
    db = sqlite3.connect(":memory:")
    try:
        db.execute(
            "CREATE TABLE facts(site,patient,episode,action,target,chain,kind,id,v,day,known,valid,parent,pv)"
        )
        db.executemany(
            "INSERT INTO facts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                tuple(
                    r[k]
                    for k in (
                        "site",
                        "patient",
                        "episode",
                        "action",
                        "target",
                        "chain",
                        "kind",
                        "key",
                        "v",
                        "day",
                        "known",
                        "valid",
                    )
                )
                + tuple(r["parent"] or [None, None])
                for r in rows
            ),
        )
        return [t for t, in db.execute(QUERY, c) if t in c["targets"]]
    finally:
        db.close()
