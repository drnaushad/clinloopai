"""Fictional single-writer graph. Each row is owned by one validated partition."""

from publication.nature.graph import validate
from publication.compact.engine import CompactGraph
from publication.frontier.engine import OrderedTables


class _Partition:
    def history(self):
        def restore(k, r):
            parent = r["parent"]
            return dict(
                r,
                key=k,
                site=self._c["site"],
                patient=self._c["patient"],
                parent=list(parent) if parent else None,
            )

        return [restore(k, r) for k, r in self._single.items()] + [
            restore(k, r)
            for k, group in self._versions.items()
            for variants in group.values()
            for r in variants
        ]

    def add(self, row):
        if not validate(self._c, row):
            return
        # No interning across sources. All retained fields are immutable.
        key, v = row["key"], row["v"]
        r = {
            "v": v,
            "kind": row["kind"],
            "valid": row["valid"],
            "episode": row["episode"],
            "action": row["action"],
            "target": row["target"],
            "chain": row["chain"],
            "known": row["known"],
            "day": row["day"],
            "parent": tuple(row["parent"]) if row["parent"] else None,
        }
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


class PartitionTables(_Partition, OrderedTables):
    """Layout-matched conventional control."""


class WitnessGraph(_Partition, CompactGraph):
    def __init__(self, c):
        super().__init__(c)
        self._many = {}

    def _change(self, key, old, new):
        # History has committed the replacement before this callback.
        # Recheck against that state even while detaching the old links.
        if old is not None and self._eligible(old):
            if old["parent"]:
                self._detach(old["parent"], key)
            if old["kind"] == "reviewed":
                self._drop(old["target"], key)
            else:
                self._notify(old, key)
        if new is None or new["target"] not in self._targets:
            return
        self._leaves.setdefault(new["target"], None)
        if not self._eligible(new):
            return
        if new["parent"]:
            self._attach(new["parent"], key)
        if new["kind"] == "reviewed":
            if new["parent"]:
                self._verify(new, key)
        else:
            self._notify(new, key)

    def _notify(self, r, parent):
        children = self._children.get(parent)
        if type(children) is dict:
            children = children.get(r["v"])
        if children is None:
            return
        for key in ((children,) if type(children) is str else children):
            child = self._live(key)
            if not child or child["parent"][1] != r["v"]:
                continue
            if r["kind"] == "performed" and child["kind"] == "reported":
                self._notify(child, key)
            elif r["kind"] == "reported" and child["kind"] == "reviewed":
                self._drop(child["target"], key)
                self._verify(child, key)

    def _drop(self, t, key):
        entry = self._leaves[t]
        if type(entry) is dict:
            proof = entry.pop(key, None)
            if proof is None:
                return
            self._many.pop(t, None)
            if len(entry) == 1:
                self._leaves[t] = next(iter(entry.values()))
        elif entry and entry[2][0] == key:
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
        proof = (report["parent"], review["parent"], (leaf, review["v"]))
        entry = self._leaves[t]
        if entry is None:
            self._leaves[t] = proof
            self._hit(t, True)
        elif type(entry) is tuple:
            self._leaves[t] = {entry[2][0]: entry, leaf: proof}

        else:
            entry[leaf] = proof
            self._many.pop(t, None)

    def _proofs(self, t):
        entry = self._leaves.get(t)
        if entry is None:
            return ()
        return (entry,) if type(entry) is tuple else entry.values()

    def _export(self, t, entry):
        paths = self._many.get(t)
        if paths is None:
            paths = self._many[t] = sorted(entry.values())
        return paths.copy()

    @property
    def paths(self):
        return {
            t: [] if v is None else [v] if type(v) is tuple else self._export(t, v)
            for t, v in self._leaves.items()
        }
