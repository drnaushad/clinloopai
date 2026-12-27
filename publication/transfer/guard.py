"""Fictional, read-only transport experiment. Never authorizes workflow changes."""

from copy import deepcopy
from hashlib import sha256
import json
from publication.nature.graph import EvidenceGraph, validate
from publication.edges.engine import DirectGraph


def digest(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def inventory(context, rows):
    EvidenceGraph(context)
    facts = {}
    for row in rows:
        if not validate(context, row):
            raise ValueError("outside packet scope")
        facts.setdefault(row["key"], set()).add(digest(row))
    return {
        "schema": "fictional-v1",
        "context": digest(context),
        "keys": {k: sorted(v) for k, v in sorted(facts.items())},
    }


def reconcile(context, rows, manifest, pinned):
    """pinned must come from independent custody. A local hash cannot prove truth."""
    hold = dict(
        state="hold", clinical_use=False, supported=[], paths={}, flagged=True, keys=[]
    )
    try:
        c, packet, ref = deepcopy((context, rows, manifest))
        if (
            type(ref) is not dict
            or digest(ref) != pinned
            or ref.get("schema") != "fictional-v1"
            or ref.get("context") != digest(c)
        ):
            return hold
        expected = ref["keys"]
        if type(expected) is not dict or not expected or type(packet) is not list:
            return hold
        for key, values in expected.items():
            if (
                type(key) is not str
                or not key.strip()
                or type(values) is not list
                or not values
                or any(
                    type(v) is not str
                    or len(v) != 64
                    or any(x not in "0123456789abcdef" for x in v)
                    for v in values
                )
                or values != sorted(set(values))
            ):
                return hold
        observed = inventory(c, packet)["keys"]
        bad = {
            k
            for k in expected.keys() | observed.keys()
            if expected.get(k) != observed.get(k)
        }
        graph = DirectGraph(c)
        for row in packet:
            if row["key"] not in bad:
                graph.add(row)
        return dict(
            state="reconcile" if bad else "inventory_matched",
            flagged=bool(bad),
            keys=sorted(bad),
            paths=graph.paths,
            supported=graph.result(),
            clinical_use=False,
        )
    except (KeyError, ValueError, TypeError, OverflowError, RecursionError):
        return hold
