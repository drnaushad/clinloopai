"""Single-writer research projection. Exact links only."""

from bisect import bisect_left, insort
from publication.factored.engine import (
    FactoredGraph,
    FactoredTables,
    V,
    KIND,
    TARGET,
    CHAIN,
    PARENT,
    DAY,
    validate as prior_validate,
    FIELDS,
    _link,
)


class _Direct:
    # Inline children are private to the singleton store. Never compare or
    # serialize them as evidence. All public time fields have exact int type.
    def _restore(self, k, r):
        if type(r[-1]) is str:
            r = r[:-1]
        parent = r[PARENT]
        valid, episode, action = (
            r[6:9] if len(r) == 10 else (True, self._c["episode"], self._c["action"])
        )
        return dict(
            key=k,
            site=self._c["site"],
            patient=self._c["patient"],
            v=r[V],
            kind=r[KIND],
            target=r[TARGET],
            chain=r[CHAIN],
            day=r[DAY],
            known=r[-1],
            valid=valid,
            episode=episode,
            action=action,
            parent=list(parent) if parent else None,
        )

    def history(self):
        return [self._restore(k, r) for k, r in self._single.items()] + [
            self._restore(k, r)
            for k, group in self._versions.items()
            for variants in ((group,) if type(group) is tuple else group.values())
            for r in variants
        ]

    def add(self, row):
        if not prior_validate(self._c, row):
            return
        # No interning across sources. All retained fields are immutable.
        key, v = row["key"], row["v"]
        day, known = row["day"], row["known"]
        p = row["parent"]
        r = (v, row["kind"], row["target"], row["chain"], tuple(p) if p else None, day)
        if (
            not row["valid"]
            or row["episode"] != self._c["episode"]
            or row["action"] != self._c["action"]
        ):
            r += (row["valid"], row["episode"], row["action"], known)
        elif day != known:
            r += (known,)
        # Keep the indexed._State transition sequence exactly.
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
            if type(single[-1]) is str:
                single = single[:-1]
            if single == r:
                return
            # Two distinct revisions need only two immutable row references.
            # Preserve arrival order, including same-version collisions.
            if type(self._single[key][-1]) is str:
                if v is not None and v < single[V]:
                    self._children[key] = self._single[key][-1]
                else:
                    self._retiring = (key, self._single[key][-1])
            high = single[V]
            self._versions[key] = (single, r)
            self._high[key] = high
            del self._single[key]
            old = single if high is not None else None
        else:
            if type(group) is tuple:
                if r in group:
                    return
                buckets = {}
                for prior in group:
                    buckets.setdefault(prior[V], []).append(prior)
                self._versions[key] = group = buckets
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


class DirectTables(_Direct, FactoredTables):
    """Same record ingestion without maintaining graph edges."""


class DirectGraph(_Direct, FactoredGraph):
    def _live(self, key):
        r = self._single.get(key)
        if r is None:
            return super()._live(key)
        if type(r[-1]) is str:
            r = r[:-1]
        if r[V] is not None and self._eligible(r):
            return r

    def _attach(self, ref, key):
        parent, version = ref
        r = self._single.get(parent)
        if r is not None and r[V] == version and parent not in self._children:
            if type(r[-1]) is not str:
                self._single[parent] = r + (key,)
                return
        if r is not None and type(r[-1]) is str:
            self._children[parent] = r[-1]
            self._single[parent] = r[:-1]
        super()._attach(ref, key)

    def _detach(self, ref, key):
        parent, v = ref
        if parent in self._versions:
            high = self._high[parent]
            if high is None or high > v or (high == v and parent in self._blocked):
                # Prior links may still be in an overflow group.
                current = self._children.get(parent)
                if type(current) is dict:
                    values = current.get(v)
                    if values == key or (type(values) is set and key in values):
                        super()._detach(ref, key)
                elif current == key:
                    super()._detach(ref, key)
                return
        r = self._single.get(parent)
        if r is not None and type(r[-1]) is str:
            if key != r[-1]:
                raise RuntimeError("inconsistent reverse edge")
            self._single[parent] = r[:-1]
        else:
            super()._detach(ref, key)

    _retiring = None

    def _change(self, key, old, new):
        try:
            super()._change(key, old, new)
        finally:
            self._retiring = None

    def _notify(self, r, parent, removing=False):
        children = self._children.get(parent)
        if removing and children is None:
            if self._retiring and self._retiring[0] == parent:
                children = self._retiring[1]
            else:
                row = self._single.get(parent)
                if row is not None and type(row[-1]) is str:
                    children = row[-1]
        elif not removing and children is None:
            row = self._single.get(parent)
            if row is not None and type(row[-1]) is str:
                children = row[-1]
        if type(children) is dict:
            children = children.get(r[V])
        if children is None:
            return
        for key in ((children,) if type(children) is str else children):
            child = self._live(key)
            if not child or child[PARENT][1] != r[V]:
                continue
            if r[KIND] == "performed" and child[KIND] == "reported":
                self._notify(child, key, removing)
            elif r[KIND] == "reported" and child[KIND] == "reviewed":
                if removing:
                    self._drop(child, key, r)
                else:
                    self._verify(child, key)

    def _drop(self, review, key, report):
        # Exact immutable references let us find the old proof by binary search.
        # Key-only removal is unsafe when multiple targets or versions exist.
        t = review[TARGET]
        paths = self._leaves[t]
        if paths is None or not report[PARENT]:
            return
        proof = (report[PARENT], review[PARENT], (key, review[V]))
        if type(paths) is list:
            i = bisect_left(paths, proof)
            if i < len(paths) and paths[i] == proof:
                paths.pop(i)
                if len(paths) == 1:
                    self._leaves[t] = paths[0]
        elif paths == proof:
            self._leaves[t] = None
            self._hit(t, False)

    def _verify(self, review, leaf):
        self.rechecked += 1
        if not review[PARENT]:
            return
        key, v = review[PARENT]
        report = self._live(key)
        if (
            not report
            or report[KIND] != "reported"
            or report[V] != v
            or not report[PARENT]
            or report[TARGET] != review[TARGET]
            or report[CHAIN] != review[CHAIN]
            or report[-1] > review[DAY]
        ):
            return
        root, rv = report[PARENT]
        action = self._live(root)
        if (
            not action
            or action[KIND] != "performed"
            or action[V] != rv
            or action[PARENT] is not None
            or action[TARGET] != report[TARGET]
            or action[CHAIN] != report[CHAIN]
            or action[-1] > report[DAY]
        ):
            return
        t = review[TARGET]
        proof = (report[PARENT], review[PARENT], (leaf, review[V]))
        entry = self._leaves[t]
        if entry is None:
            self._leaves[t] = proof
            self._hit(t, True)
        elif type(entry) is tuple:
            self._leaves[t] = sorted((entry, proof))
        else:
            insort(entry, proof)

    def _proofs(self, t):
        entry = self._leaves.get(t)
        if entry is None:
            return ()
        return (entry,) if type(entry) is tuple else entry

    @property
    def paths(self):
        return {
            t: [] if v is None else [v] if type(v) is tuple else v.copy()
            for t, v in self._leaves.items()
        }
