"""Fictional single-writer graph. Each row is owned by one validated partition."""

from bisect import bisect_left, insort
from publication.nature.graph import FIELDS, validate as reference_validate
from publication.compact.engine import CompactGraph, _link
from publication.frontier.engine import OrderedTables

# The last element is always knowledge time. For a seven-slot record,
# occurrence and knowledge times are the same integer.
V, KIND, TARGET, CHAIN, PARENT, PV, DAY = range(7)
KNOWN = -1


def validate(c, r):
    # Every field is accessed below. Fall back to canonical error ordering
    # for any mismatch, including a substituted field of the same length.
    if type(r) is not dict or len(r) != len(FIELDS):
        return reference_validate(c, r)
    try:
        patient, episode, action, chain, key, kind = (
            r["patient"],
            r["episode"],
            r["action"],
            r["chain"],
            r["key"],
            r["kind"],
        )
        site, target, v, p = r["site"], r["target"], r["v"], r["parent"]
        day, known, valid = r["day"], r["known"], r["valid"]
    except KeyError:
        return reference_validate(c, r)
    if not (
        type(site) is int
        and type(valid) is bool
        and type(patient) is str
        and patient.strip()
        and type(episode) is str
        and episode.strip()
        and type(action) is str
        and action.strip()
        and type(chain) is str
        and chain.strip()
        and type(key) is str
        and key.strip()
        and type(kind) is str
        and kind.strip()
        and (target is None or type(target) is str)
        and (v is None or (type(v) is int and v > 0))
        and type(known) is int
        and type(day) is int
        and known >= day
        and (
            p is None
            or (
                type(p) is list
                and len(p) == 2
                and type(p[0]) is str
                and type(p[1]) is int
                and p[1] > 0
            )
        )
    ):
        return reference_validate(c, r)
    return site == c["site"] and patient == c["patient"] and known <= c["cutoff"]


class _Partition:
    def _eligible(self, r):
        return (
            r
            and len(r) <= 8
            and r[TARGET] in self._targets
            and r[DAY] >= self._c["start"]
        )

    def history(self):
        def restore(k, r):
            parent = r[PARENT]
            valid, episode, action = (
                r[7:10]
                if len(r) == 11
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
                parent=[parent, r[PV]] if parent is not None else None,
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
        r = (
            v,
            row["kind"],
            row["target"],
            row["chain"],
            p[0] if p else None,
            p[1] if p else None,
            day,
        )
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
            del self._single[key]
            old = single if high is not None else None
        else:
            if type(group) is tuple:
                if r in group:
                    return
                prior_pair = group
                buckets = {}
                for prior in group:
                    buckets.setdefault(prior[V], []).append(prior)
                self._versions[key] = group = buckets
                a, b = prior_pair
                self._high[key] = (
                    None if a[V] is None or b[V] is None else max(a[V], b[V])
                )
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
        if group is not None:
            self._high[key] = v
        if v is None:
            self._blocked.add(key)
            if old is not None:
                self._change(key, old, None)
        else:
            self._blocked.discard(key)
            self._change(key, old, r)


class DirectTables(_Partition, OrderedTables):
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
            if d[KIND] != "reviewed" or d[PARENT] is None:
                continue
            k, v = d[PARENT], d[PV]
            b = table.get(k)
            if (
                not b
                or b[V] != v
                or b[KIND] != "reported"
                or b[KNOWN] > d[DAY]
                or b[CHAIN] != d[CHAIN]
                or b[PARENT] is None
            ):
                continue
            k, v = b[PARENT], b[PV]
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


class _Blocks:
    """Upper fences select one small sorted run. Reads concatenate runs."""

    __slots__ = ("runs", "ends")

    def __init__(self, paths):
        self.runs = [paths]
        self.ends = [paths[-1]]

    def add(self, path):
        pos = bisect_left(self.ends, path)
        if pos == len(self.ends):
            pos -= 1
            self.ends[pos] = path
            run = self.runs[pos]
            run.append(path)
        else:
            run = self.runs[pos]
            insort(run, path)
        if len(run) > 512:
            left = run[:256]
            del run[:256]
            self.runs.insert(pos, left)
            self.ends.insert(pos, left[-1])

    def discard(self, path):
        pos = bisect_left(self.ends, path)
        if pos == len(self.ends):
            return
        run = self.runs[pos]
        i = bisect_left(run, path)
        if i < len(run) and run[i] == path:
            run.pop(i)
            if not run:
                self.runs.pop(pos)
                self.ends.pop(pos)
            else:
                self.ends[pos] = run[-1]

    def copy(self):
        out = []
        for run in self.runs:
            out.extend(run)
        return out

    def __iter__(self):
        for run in self.runs:
            yield from run


class DirectGraph(_Partition, CompactGraph):

    def _live(self, key):
        r = self._single.get(key)
        if r is None:
            if key not in self._versions or key in self._blocked:
                return None
            group = self._versions[key]
            if type(group) is tuple:
                r = group[0] if group[0][V] > group[1][V] else group[1]
            else:
                r = group[self._high[key]][0]
        elif r[V] is None:
            return None
        return r if self._eligible(r) else None

    def _attach(self, parent, version, key):
        # A single child already owns its parent revision. Index by version
        # only on fan-out, including links waiting for an unseen parent.
        current = self._children.get(parent)
        if current is None:
            self._children[parent] = key
            return
        if type(current) is str:
            prior = self._live(current)
            current = {prior[PV]: current}
            self._children[parent] = current
        _link(current, version, key)

    def _change(self, key, old, new):
        # History has committed the replacement before this callback.
        # Recheck against that state even while detaching the old links.
        if old is not None and self._eligible(old):
            if old[PARENT] is not None:
                self._detach((old[PARENT], old[PV]), key)
            if old[KIND] == "reviewed":
                if old[PARENT] is not None:
                    report = self._live(old[PARENT])
                    if report and report[V] == old[PV]:
                        self._drop(old, key, report)
            else:
                self._notify(old, key, True)
        if new is None or new[TARGET] not in self._targets:
            return
        if new[TARGET] not in self._leaves:
            self._leaves[new[TARGET]] = None
        if not self._eligible(new):
            return
        if new[PARENT] is not None:
            self._attach(new[PARENT], new[PV], key)
        if new[KIND] == "reviewed":
            if new[PARENT] is not None:
                self._verify(new, key)
        elif key in self._children:
            self._notify(new, key)

    def _notify(self, r, parent, removing=False):
        children = self._children.get(parent)
        if type(children) is dict:
            children = children.get(r[V])
        if children is None:
            return
        for key in ((children,) if type(children) is str else children):
            child = self._live(key)
            if not child or child[PV] != r[V]:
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
        if paths is None or report[PARENT] is None:
            return
        proof = (
            (report[PARENT], report[PV]),
            (review[PARENT], review[PV]),
            (key, review[V]),
        )
        if type(paths) is list:
            i = bisect_left(paths, proof)
            if i < len(paths) and paths[i] == proof:
                paths.pop(i)
                if len(paths) == 1:
                    self._leaves[t] = paths[0]
        elif type(paths) is _Blocks:
            paths.discard(proof)
            if len(paths.runs) == 1 and len(paths.runs[0]) <= 256:
                remaining = paths.runs[0]
                self._leaves[t] = remaining[0] if len(remaining) == 1 else remaining
        elif paths == proof:
            self._leaves[t] = None
            self._hit(t, False)

    def _verify(self, review, leaf):
        self.rechecked += 1
        if review[PARENT] is None:
            return
        key, v = review[PARENT], review[PV]
        report = self._live(key)
        if (
            not report
            or report[KIND] != "reported"
            or report[V] != v
            or report[PARENT] is None
            or report[TARGET] != review[TARGET]
            or report[CHAIN] != review[CHAIN]
            or report[KNOWN] > review[DAY]
        ):
            return
        root, rv = report[PARENT], report[PV]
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
        proof = (
            (report[PARENT], report[PV]),
            (review[PARENT], review[PV]),
            (leaf, review[V]),
        )
        entry = self._leaves[t]
        if entry is None:
            self._leaves[t] = proof
            self._hit(t, True)
        elif type(entry) is tuple:
            self._leaves[t] = sorted((entry, proof))
        elif type(entry) is list:
            insort(entry, proof)
            if len(entry) == 512:
                self._leaves[t] = _Blocks(entry)
        else:
            entry.add(proof)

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
