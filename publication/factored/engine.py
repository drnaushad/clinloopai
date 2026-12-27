"""Fictional single-writer graph. Each row is owned by one validated partition."""

from bisect import bisect_left, insort
from publication.nature.graph import FIELDS, validate as reference_validate
from publication.compact.engine import CompactGraph, _link
from publication.frontier.engine import OrderedTables

# The last element is always knowledge time. For a six-slot record,
# occurrence and knowledge times are the same integer.
V, KIND, TARGET, CHAIN, PARENT, DAY = range(6)
KNOWN = -1


def validate(c, r):
    """Same schema and ordering as nature.graph with direct scalar tests."""
    if type(r) is not dict:
        return reference_validate(c, r)
    if set(r) != FIELDS or type(r["site"]) is not int or type(r["valid"]) is not bool:
        raise ValueError("invalid event")
    for k in ("patient", "episode", "action", "chain", "key", "kind"):
        value = r[k]
        if type(value) is not str or not value.strip():
            raise ValueError(k)
    if r["target"] is not None and type(r["target"]) is not str:
        raise ValueError("target")
    v = r["v"]
    if v is not None and (type(v) is not int or v < 1):
        raise ValueError("version")
    day, known = r["day"], r["known"]
    if type(known) is not int or type(day) is not int or known < day:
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
    return (
        r["site"] == c["site"] and r["patient"] == c["patient"] and known <= c["cutoff"]
    )


class _Partition:
    def _eligible(self, r):
        return (
            r
            and len(r) <= 7
            and r[TARGET] in self._targets
            and r[DAY] >= self._c["start"]
        )

    def history(self):
        def restore(k, r):
            parent = r[PARENT]
            valid, episode, action = (
                r[6:9]
                if len(r) == 10
                else (True, self._c["episode"], self._c["action"])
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
                known=r[KNOWN],
                valid=valid,
                episode=episode,
                action=action,
                parent=list(parent) if parent else None,
            )

        return [restore(k, r) for k, r in self._single.items()] + [
            restore(k, r)
            for k, group in self._versions.items()
            for variants in ((group,) if type(group) is tuple else group.values())
            for r in variants
        ]

    def add(self, row):
        if not validate(self._c, row):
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
            if single == r:
                return
            # Two distinct revisions need only two immutable row references.
            # Preserve arrival order, including same-version collisions.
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


class FactoredTables(_Partition, OrderedTables):
    """Layout-matched conventional control."""

    def _change(self, key, old, new):
        dirty = set()
        if self._eligible(old):
            del self._tables[old[TARGET]][key]
            dirty.add(old[TARGET])
        if self._eligible(new):
            self._tables[new[TARGET]][key] = new
            dirty.add(new[TARGET])
        for t in dirty:
            self._hit(t, self._exists(self._tables[t]))

    @staticmethod
    def _exists(table):
        for d in table.values():
            if d[KIND] != "reviewed" or not d[PARENT]:
                continue
            k, v = d[PARENT]
            b = table.get(k)
            if (
                not b
                or b[V] != v
                or b[KIND] != "reported"
                or b[KNOWN] > d[DAY]
                or b[CHAIN] != d[CHAIN]
                or not b[PARENT]
            ):
                continue
            k, v = b[PARENT]
            a = table.get(k)
            if (
                a
                and a[V] == v
                and a[KIND] == "performed"
                and a[KNOWN] <= b[DAY]
                and a[CHAIN] == b[CHAIN]
                and a[PARENT] is None
            ):
                return True
        return False


class FactoredGraph(_Partition, CompactGraph):

    def _live(self, key):
        r = self._single.get(key)
        if r is None:
            if key not in self._high or key in self._blocked:
                return None
            group = self._versions[key]
            high = self._high[key]
            if type(group) is tuple:
                r = group[0] if group[0][V] == high else group[1]
            else:
                r = group[high][0]
        elif r[V] is None:
            return None
        return r if self._eligible(r) else None

    def _attach(self, ref, key):
        # A single child already owns its parent revision. Index by version
        # only on fan-out, including links waiting for an unseen parent.
        parent, version = ref
        current = self._children.get(parent)
        if current is None:
            self._children[parent] = key
            return
        if type(current) is str:
            prior = self._live(current)
            current = {prior[PARENT][1]: current}
            self._children[parent] = current
        _link(current, version, key)

    def _change(self, key, old, new):
        # History has committed the replacement before this callback.
        # Recheck against that state even while detaching the old links.
        if old is not None and self._eligible(old):
            if old[PARENT]:
                self._detach(old[PARENT], key)
            if old[KIND] == "reviewed":
                if old[PARENT]:
                    report = self._live(old[PARENT][0])
                    if report and report[V] == old[PARENT][1]:
                        self._drop(old, key, report)
            else:
                self._notify(old, key, True)
        if new is None or new[TARGET] not in self._targets:
            return
        self._leaves.setdefault(new[TARGET], None)
        if not self._eligible(new):
            return
        if new[PARENT]:
            self._attach(new[PARENT], key)
        if new[KIND] == "reviewed":
            if new[PARENT]:
                self._verify(new, key)
        else:
            self._notify(new, key)

    def _notify(self, r, parent, removing=False):
        children = self._children.get(parent)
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
            or report[KNOWN] > review[DAY]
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
            or action[KNOWN] > report[DAY]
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
