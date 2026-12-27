"""Single-writer synthetic research engines. No authorization or clinical use."""

from collections import defaultdict
from copy import deepcopy
from publication.nature.graph import EvidenceGraph, validate
from publication.validation.compare import complete


class _State:
    """Shared input checks, version handling and ordered target projection."""

    def __init__(self, context):
        self._c = EvidenceGraph(context).c
        self._targets = frozenset(self._c["targets"])
        self._single = {}
        self._versions = {}
        self._high = {}
        self._blocked = set()
        self._hits = set()
        self._ordered = ()

    def history(self):
        return deepcopy(
            list(self._single.values())
            + [
                row
                for group in self._versions.values()
                for variants in group.values()
                for row in variants
            ]
        )

    def _hit(self, t, supported):
        if supported != (t in self._hits):
            if supported:
                self._hits.add(t)
            else:
                self._hits.discard(t)
            self._ordered = None

    def result(self):
        if self._ordered is None:
            self._ordered = tuple(sorted(self._hits))
        return list(self._ordered)

    def _eligible(self, r):
        return (
            r
            and r["valid"]
            and r["target"] in self._targets
            and r["day"] >= self._c["start"]
            and r["episode"] == self._c["episode"]
            and r["action"] == self._c["action"]
        )

    def add(self, row):
        if not validate(self._c, row):
            return
        # validate restricts all values to immutable scalars except the parent list.
        r = dict(row)
        if r["parent"] is not None:
            r["parent"] = r["parent"].copy()
        key, v = r["key"], r["v"]
        group = self._versions.get(key)
        if group is None:
            single = self._single.get(key)
            if single is None:
                self._single[key] = r
                if v is None:
                    self._blocked.add(key)
                else:
                    self._change(key, None, r)
                return
            if single == r:
                return
            # Allocate revision structures only when a second distinct row arrives.
            high = single["v"]
            group = {high: [single]}
            self._versions[key] = group
            self._high[key] = high
            del self._single[key]
        high = self._high[key]
        old = group[high][0] if key not in self._blocked else None
        bucket = group.setdefault(v, [])
        if r in bucket:
            return
        bucket.append(r)
        if high is None or (v is not None and v < high):
            return
        if v == high:
            self._blocked.add(key)
            if old is not None:
                self._change(key, old, None)
            return
        self._high[key] = v
        if v is None:
            self._blocked.add(key)
            if old is not None:
                self._change(key, old, None)
        else:
            self._blocked.discard(key)
            self._change(key, old, r)


class FastTables(_State):
    """Same storage optimizations with an ordinary per-target existence join."""

    def __init__(self, c):
        super().__init__(c)
        self._tables = defaultdict(dict)

    def _change(self, key, old, new):
        dirty = set()
        if self._eligible(old):
            t = old["target"]
            del self._tables[t][key]
            dirty.add(t)
        if self._eligible(new):
            t = new["target"]
            self._tables[t][key] = new
            dirty.add(t)
        for t in dirty:
            self._hit(t, any(complete(self._tables[t])))


class IndexedGraph(_State):
    """Revalidate only review leaves reachable through exact parent-version links."""

    def __init__(self, c):
        super().__init__(c)
        self._active = {}
        self._children = defaultdict(set)
        self._paths = defaultdict(dict)
        self._owners = {}
        self.rechecked = 0

    @property
    def paths(self):
        return {t: sorted(paths.values()) for t, paths in self._paths.items()}

    def _affected(self, r, pending):
        k = r["key"]
        if r["kind"] == "reviewed":
            pending.add(k)
        elif r["kind"] == "reported":
            pending.update(self._children.get((k, r["v"]), ()))
        elif r["kind"] == "performed":
            for child in self._children.get((k, r["v"]), ()):
                b = self._active[child]
                if b["kind"] == "reported":
                    pending.update(self._children.get((child, b["v"]), ()))

    def _change(self, key, old, new):
        pending = set()
        for row in (old, new):
            if row and row["target"] in self._targets:
                # Retain empty buckets for invalidated targets.
                self._paths[row["target"]]
        if self._eligible(old):
            self._affected(old, pending)
            del self._active[key]
            if old["parent"]:
                ref = tuple(old["parent"])
                self._children[ref].remove(key)
                if not self._children[ref]:
                    del self._children[ref]
        if self._eligible(new):
            self._active[key] = new
            if new["parent"]:
                self._children[tuple(new["parent"])].add(key)
            self._affected(new, pending)
        for leaf in pending:
            self._refresh(leaf)

    def _refresh(self, leaf):
        self.rechecked += 1
        previous = self._owners.pop(leaf, None)
        if previous is not None:
            del self._paths[previous][leaf]
            self._hit(previous, bool(self._paths[previous]))
        r = self._active.get(leaf)
        if not r or r["kind"] != "reviewed":
            return
        t = r["target"]
        path = [(leaf, r["v"])]
        for kind in ("reported", "performed"):
            if not r["parent"]:
                return
            k, v = r["parent"]
            p = self._active.get(k)
            if (
                not p
                or p["v"] != v
                or p["kind"] != kind
                or p["target"] != t
                or p["chain"] != r["chain"]
                or p["known"] > r["day"]
            ):
                return
            path.append((k, v))
            r = p
        if r["parent"] is not None:
            return
        self._paths[t][leaf] = tuple(reversed(path))
        self._owners[leaf] = t
        self._hit(t, True)

    def snapshot(self, remove=frozenset()):
        if not remove:
            supported = self.result()
        else:
            supported = sorted(
                t
                for t in self._hits
                if any(remove.isdisjoint(p) for p in self._paths[t].values())
            )
        return dict(
            supported=supported,
            missing=sorted(self._targets.difference(supported)),
            unresolved_keys=sorted(self._blocked),
            clinical_use=False,
        )

    def minimum_mask(self, target):
        if target not in self._targets:
            raise ValueError("unknown target")
        return frozenset(p[0] for p in self._paths.get(target, {}).values())
