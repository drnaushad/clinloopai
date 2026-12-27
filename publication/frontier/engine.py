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
    """Index one child directly. Promote to a set only for fan-out."""

    def _change(self, key, old, new):
        if old is not None:
            if self._eligible(old):
                del self._active[key]
                if old["parent"]:
                    ref = tuple(old["parent"])
                    children = self._children[ref]
                    if type(children) is str:
                        del self._children[ref]
                    else:
                        children.remove(key)
                        if len(children) == 1:
                            self._children[ref] = next(iter(children))
                # Revoke old support before recomputing under the new version.
                self._notify(old)
        if new is None or new["target"] not in self._targets:
            return
        # Keep empty buckets for unresolved or invalidated targets.
        self._paths[new["target"]]
        if not self._eligible(new):
            return
        self._active[key] = new
        if new["parent"]:
            ref = tuple(new["parent"])
            current = self._children.get(ref)
            if current is None:
                self._children[ref] = key
            elif type(current) is str:
                self._children[ref] = {current, key}
            else:
                current.add(key)
        if new["kind"] == "reviewed":
            if new["parent"] and new["parent"][0] in self._active:
                self._refresh(key)
        else:
            self._notify(new)

    def _notify(self, r):
        # Descend at most two typed levels. Every leaf checks both parent versions.
        k = r["key"]
        if r["kind"] == "reviewed":
            self._refresh(k)
            return
        children = self._children.get((k, r["v"]))
        if children is None:
            return
        if r["kind"] == "reported":
            if type(children) is str:
                self._refresh(children)
            else:
                for leaf in children:
                    self._refresh(leaf)
        elif r["kind"] == "performed":
            for child in ((children,) if type(children) is str else children):
                report = self._active[child]
                if report["kind"] == "reported":
                    self._notify(report)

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
