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

    def _refresh(self, leaf):
        """Materialize a triple only after its two links are proven."""
        self.rechecked += 1
        previous = self._owners.pop(leaf, None)
        if previous is not None:
            paths = self._paths[previous]
            del paths[leaf]
            if not paths:
                self._hit(previous, False)
        review = self._active.get(leaf)
        if not review or review["kind"] != "reviewed" or not review["parent"]:
            return
        key, v = review["parent"]
        report = self._active.get(key)
        if (
            not report
            or report["kind"] != "reported"
            or report["v"] != v
            or not report["parent"]
            or report["target"] != review["target"]
            or report["chain"] != review["chain"]
            or report["known"] > review["day"]
        ):
            return
        root, rv = report["parent"]
        action = self._active.get(root)
        if (
            not action
            or action["kind"] != "performed"
            or action["v"] != rv
            or action["parent"] is not None
            or action["target"] != report["target"]
            or action["chain"] != report["chain"]
            or action["known"] > report["day"]
        ):
            return
        t = review["target"]
        self._paths[t][leaf] = ((root, rv), (key, v), (leaf, review["v"]))
        self._owners[leaf] = t
        self._hit(t, True)
