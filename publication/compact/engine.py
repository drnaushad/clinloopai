"""Single-writer fictional projection. Reuse validated history and ordered reads."""

from publication.frontier.engine import _Ordered
from publication.indexed.engine import _State


def _link(index, parent, child):
    current = index.get(parent)
    if current is None:
        index[parent] = child
    elif type(current) is str:
        if current != child:
            index[parent] = {current, child}
    else:
        current.add(child)


def _unlink(index, parent, child):
    current = index.get(parent)
    if type(current) is set:
        current.discard(child)
        if len(current) == 1:
            index[parent] = next(iter(current))
    elif current == child:
        del index[parent]


class CompactGraph(_Ordered, _State):
    def __init__(self, c):
        super().__init__(c)
        self._children = {}
        self._leaves = {}
        self.rechecked = 0

    def _live(self, key):
        r = self._single.get(key)
        if r is None:
            if key not in self._high or key in self._blocked:
                return None
            r = self._versions[key][self._high[key]][0]
        elif r["v"] is None:
            return None
        return r if self._eligible(r) else None

    def _change(self, key, old, new):
        # History has committed the replacement before this callback.
        # Recheck against that state even while detaching the old links.
        if old is not None and self._eligible(old):
            if old["parent"]:
                _unlink(self._children, old["parent"][0], key)
            if old["kind"] == "reviewed":
                self._drop(old["target"], key)
            else:
                self._notify(old)
        if new is None or new["target"] not in self._targets:
            return
        self._leaves.setdefault(new["target"], None)
        if not self._eligible(new):
            return
        if new["parent"]:
            _link(self._children, new["parent"][0], key)
        if new["kind"] == "reviewed":
            if new["parent"]:
                self._verify(new, key)
        else:
            self._notify(new)

    def _notify(self, r):
        # Key-only fanout over-invalidates. Never use it as proof of a version.
        children = self._children.get(r["key"])
        if children is None:
            return
        for key in ((children,) if type(children) is str else children):
            child = self._live(key)
            if not child:
                continue
            if r["kind"] == "performed" and child["kind"] == "reported":
                self._notify(child)
            elif r["kind"] == "reported" and child["kind"] == "reviewed":
                self._drop(child["target"], key)
                self._verify(child, key)

    def _drop(self, t, key):
        _unlink(self._leaves, t, key)
        if t not in self._leaves:
            self._leaves[t] = None
            self._hit(t, False)

    def _verify(self, review, leaf):
        self.rechecked += 1
        if not review["parent"]:
            return
        key, v = review["parent"]
        report = self._live(key)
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
        action = self._live(root)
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
        _link(self._leaves, t, leaf)
        self._hit(t, True)

    def _proofs(self, t):
        leaves = self._leaves.get(t)
        if leaves is None:
            return
        for leaf in ((leaves,) if type(leaves) is str else leaves):
            review = self._live(leaf)
            report = self._live(review["parent"][0])
            yield tuple(report["parent"]), tuple(review["parent"]), (leaf, review["v"])

    @property
    def paths(self):
        return {t: sorted(self._proofs(t)) for t in self._leaves}

    def snapshot(self, remove=frozenset()):
        if not remove:
            supported = self.result()
        else:
            supported = sorted(
                t
                for t in self._hits
                if any(remove.isdisjoint(p) for p in self._proofs(t))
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
        return frozenset(p[0] for p in self._proofs(target))
