"""Research projection only. Same input contract and version store as indexed."""

from bisect import bisect_left, insort
from publication.indexed.engine import IndexedGraph, FastTables


class _Ordered:
    """Maintain lexical order on changes and return a detached list per read."""

    def __init__(self, c):
        super().__init__(c)
        self._ordered = []

    def _hit(self, t, supported):
        if supported:
            if t not in self._hits:
                self._hits.add(t)
                insort(self._ordered, t)
        elif t in self._hits:
            self._hits.remove(t)
            self._ordered.pop(bisect_left(self._ordered, t))

    def result(self):
        return self._ordered.copy()


class OrderedTables(_Ordered, FastTables):
    """Matched control for the ordered projection alone."""


class FrontierGraph(_Ordered, IndexedGraph):
    """Avoid a pending set on insert. Keep original correction/conflict handling."""

    def _change(self, key, old, new):
        if old is not None:
            super()._change(key, old, new)
            return
        if new["target"] not in self._targets:
            return
        # Preserve empty path buckets for snapshots, including voided rows.
        self._paths[new["target"]]
        if not self._eligible(new):
            return
        self._active[key] = new
        parent = new["parent"]
        if parent:
            # A later parent must be able to wake its waiting children.
            self._children[tuple(parent)].add(key)
        kind = new["kind"]
        if kind == "reviewed":
            if parent and parent[0] in self._active:
                self._refresh(key)
            return
        children = self._children.get((key, new["v"]))
        if not children:
            return
        if kind == "reported":
            for leaf in children:
                self._refresh(leaf)
        elif kind == "performed":
            for child in children:
                report = self._active[child]
                if report["kind"] == "reported":
                    for leaf in self._children.get((child, report["v"]), ()):
                        self._refresh(leaf)
