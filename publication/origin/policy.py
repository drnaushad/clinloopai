"""Offline synthetic origin log. The checkpoint must come from separate custody."""

from copy import deepcopy
from publication.upstream.policy import review
from publication.transfer.guard import digest, inventory
from publication.edges.engine import DirectGraph

ROLE = "pre-export-event-log/v1"


def capture(c, rows, epoch):
    """Simulation at write time, before downstream filtering. No labels."""
    inventory(c, rows)
    scope = digest(c)
    head = digest([ROLE, scope, epoch])
    entries = []
    for i, row in enumerate(rows, 1):
        item = [i, row["key"], digest(row)]
        head = digest([head, item])
        entries.append(item)
    return entries, dict(
        role=ROLE, scope=scope, epoch=epoch, count=len(entries), head=head
    )


def checked(c, epoch, entries, checkpoint):
    if (
        type(checkpoint) is not dict
        or type(entries) is not list
        or not entries
        or set(checkpoint) != {"role", "scope", "epoch", "count", "head"}
        or checkpoint["role"] != ROLE
        or checkpoint["scope"] != digest(c)
        or type(epoch) is not int
        or epoch < 1
        or type(checkpoint["epoch"]) is not int
        or checkpoint["epoch"] != epoch
        or type(checkpoint["count"]) is not int
        or len(entries) != checkpoint["count"]
    ):
        raise ValueError("capture unavailable")
    head = digest([ROLE, digest(c), epoch])
    versions = {}
    for i, item in enumerate(entries, 1):
        if type(item) is not list or len(item) != 3:
            raise ValueError("entry")
        seq, key, h = item
        if (
            type(seq) is not int
            or seq != i
            or type(key) is not str
            or not key.strip()
            or type(h) is not str
            or len(h) != 64
            or any(x not in "0123456789abcdef" for x in h)
        ):
            raise ValueError("entry")
        head = digest([head, item])
        versions.setdefault(key, set()).add(h)
    if head != checkpoint["head"]:
        raise ValueError("head")
    return {k: sorted(v) for k, v in versions.items()}


def assess(inputs, entries, *, trusted_checkpoint):
    """Additional veto only. No support is created from receipts."""
    hold = dict(state="hold", flagged=True, excluded=[], paths=[], clinical_use=False)
    try:
        packet, log, pin = deepcopy((inputs, entries, trusted_checkpoint))
        prior = review(**packet)
        if prior["state"] == "hold":
            return hold
        c = packet["c"]
        expected = checked(c, packet["epoch"], log, pin)
        observed = inventory(c, packet["rows"])["keys"]
        blocked = set(prior["excluded"])
        blocked.update(
            k
            for k in expected.keys() | observed.keys()
            if expected.get(k) != observed.get(k)
        )
        # Drop whole keys before selecting revisions. Keep every original row.
        g = DirectGraph(c)
        for r in packet["rows"]:
            if r["key"] not in blocked:
                g.add(r)
        paths = sorted(
            [t, [list(v) for v in p]] for t, group in g.paths.items() for p in group
        )
        if any(p not in prior["paths"] for p in paths):
            return hold
        return dict(
            state="reconcile" if blocked else "observations_agree",
            flagged=bool(blocked),
            excluded=sorted(blocked),
            paths=paths,
            clinical_use=False,
        )
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return hold
